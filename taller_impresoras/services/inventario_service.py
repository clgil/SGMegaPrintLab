"""Servicio transaccional de inventario.

Toda mutación de ``Pieza.cantidad`` debe pasar por este módulo para
garantizar tres cosas:

1. **Validación**: nunca se acepta stock negativo ni cantidades inválidas.
2. **Trazabilidad**: cada cambio genera un :class:`MovimientoInventario`
   (entrada/salida) en la misma transacción que la operación de negocio.
3. **Atomicidad**: si la operación falla y se hace rollback, el movimiento
   tampoco queda registrado.
"""
from datetime import date

from models import db, MovimientoInventario, Pieza


class StockInsuficiente(ValueError):
    """Error de negocio con la lista de piezas sin stock suficiente."""

    def __init__(self, errores):
        self.errores = list(errores)
        super().__init__('; '.join(self.errores))


def _aplicar(pieza, delta, concepto, *, orden_id=None, fecha=None,
             proveedor_id=None):
    """Aplica ``delta`` a la pieza y registra el movimiento correspondiente."""
    if pieza is None:
        raise ValueError('La pieza no existe')
    try:
        delta = float(delta)
    except (TypeError, ValueError):
        raise ValueError('Cantidad inválida')

    if delta == 0:
        return None

    actual = float(pieza.cantidad or 0)
    nuevo = actual + delta
    if nuevo < 0:
        raise StockInsuficiente([
            'Pieza "' + str(pieza.nombre) + '": stock insuficiente '
            '(disponible ' + str(actual) + ', solicitado ' + str(-delta) + ')'
        ])

    # Si la pieza es nueva y aún no tiene PK, se hace flush para que el
    # movimiento pueda referenciarla.
    if pieza.id is None:
        db.session.add(pieza)
        db.session.flush()

    pieza.cantidad = nuevo
    movimiento = MovimientoInventario(
        pieza_id=pieza.id,
        tipo='entrada' if delta > 0 else 'salida',
        cantidad=abs(delta),
        concepto=concepto,
        orden_id=orden_id,
        fecha=fecha or date.today(),
        proveedor_id=proveedor_id,
    )
    db.session.add(movimiento)
    return movimiento


def registrar_entrada(pieza, cantidad, concepto, *, orden_id=None, fecha=None,
                      proveedor_id=None):
    """Suma stock (compra, devolución, ajuste positivo)."""
    if cantidad is None or float(cantidad) <= 0:
        raise ValueError('La cantidad de entrada debe ser mayor que 0')
    return _aplicar(pieza, abs(float(cantidad)), concepto, orden_id=orden_id,
                    fecha=fecha, proveedor_id=proveedor_id)


def registrar_salida(pieza, cantidad, concepto, *, orden_id=None, fecha=None):
    """Resta stock (uso en una orden, merma, ajuste negativo)."""
    if cantidad is None or float(cantidad) <= 0:
        raise ValueError('La cantidad de salida debe ser mayor que 0')
    return _aplicar(pieza, -abs(float(cantidad)), concepto, orden_id=orden_id,
                    fecha=fecha)


def ajustar_cantidad(pieza, nueva_cantidad, concepto, *, fecha=None):
    """Fija el stock a ``nueva_cantidad`` registrando la diferencia.

    Se usa al editar una pieza desde el formulario de inventario para que el
    cambio manual de cantidad no quede sin movimiento (posible fraude).
    """
    try:
        nueva = float(nueva_cantidad)
    except (TypeError, ValueError):
        raise ValueError('Cantidad inválida')
    if nueva < 0:
        raise ValueError('La cantidad no puede ser negativa')

    actual = float(pieza.cantidad or 0)
    delta = nueva - actual
    if delta == 0:
        return None
    return _aplicar(pieza, delta, concepto, fecha=fecha)


def devolver_piezas_orden(orden, motivo):
    """Devuelve al stock todas las piezas de una orden y borra sus vínculos.

    Debe llamarse antes de reemplazar las piezas (edición) o de eliminar la
    orden. Es idempotente en el sentido de que consume ``orden.piezas_usadas``:
    después de ejecutarlo la orden queda sin piezas.
    """
    for op in list(orden.piezas_usadas):
        if op.pieza_id:
            pieza = db.session.get(Pieza, op.pieza_id)
            if pieza is not None:
                registrar_entrada(
                    pieza,
                    op.cantidad,
                    motivo + ' - Orden ' + str(orden.numero_orden),
                    orden_id=orden.id,
                )
        db.session.delete(op)
    db.session.flush()


def consumir_piezas_orden(orden, piezas_norm, concepto='Usada en orden'):
    """Descuenta stock y crea los ``OrdenPieza`` de la orden.

    ``piezas_norm`` es una lista de tuplas ``(pieza_id | None, cantidad,
    precio_unitario)``. Las piezas con ``id`` se validan y descuentan; las
    manuales (``None``) solo se registran en la orden.

    Devuelve el total de piezas (cantidad * precio).
    """
    # Agrupar por pieza para validar el stock real solicitado (una misma
    # pieza puede venir en varias líneas del formulario).
    solicitado = {}
    manuales = []
    for pid, cantidad, precio in piezas_norm:
        try:
            cantidad = float(cantidad)
            precio = float(precio)
        except (TypeError, ValueError):
            raise ValueError('Cantidad o precio de pieza inválido')
        if cantidad <= 0:
            continue
        if pid is None:
            manuales.append((cantidad, max(precio, 0.0)))
        else:
            solicitado[pid] = solicitado.get(pid, 0.0) + cantidad

    errores = []
    piezas = {}
    for pid, cantidad in solicitado.items():
        pieza = db.session.get(Pieza, pid)
        if pieza is None:
            errores.append('La pieza con id ' + str(pid) + ' no existe')
            continue
        disponible = float(pieza.cantidad or 0)
        if cantidad > disponible:
            errores.append(
                'Pieza "' + str(pieza.nombre) + '": solicitado ' +
                str(cantidad) + ' > stock ' + str(disponible)
            )
        piezas[pid] = pieza
    if errores:
        raise StockInsuficiente(errores)

    total = 0.0
    for pid, cantidad in solicitado.items():
        pieza = piezas[pid]
        # El precio SIEMPRE se toma del catálogo en el servidor.
        precio = float(pieza.precio_venta or 0)
        registrar_salida(
            pieza, cantidad,
            concepto + ' ' + str(orden.numero_orden),
            orden_id=orden.id,
        )
        db.session.add(_orden_pieza(orden, pieza, cantidad, precio))
        total += cantidad * precio

    for cantidad, precio in manuales:
        db.session.add(_orden_pieza(orden, None, cantidad, precio))
        total += cantidad * precio

    return total


def _orden_pieza(orden, pieza, cantidad, precio):
    """Importa OrdenPieza de forma diferida (evita import circular)."""
    from models import OrdenPieza
    return OrdenPieza(
        orden_id=orden.id,
        pieza_id=pieza.id if pieza is not None else None,
        cantidad=cantidad,
        precio_unitario=precio,
    )


def preparar_eliminacion_orden(orden):
    """Deja la orden lista para borrarse sin romper claves foráneas.

    - Devuelve las piezas al stock (con movimiento).
    - Conserva el historial de movimientos, desvinculándolo de la orden.
    - Elimina notas y desvincula reingresos.
    """
    devolver_piezas_orden(orden, 'Devolucion por eliminacion')

    for movimiento in MovimientoInventario.query.filter_by(orden_id=orden.id).all():
        movimiento.orden_id = None

    for nota in list(orden.notas):
        db.session.delete(nota)

    for reingreso in list(orden.reingresos):
        reingreso.orden_original_id = None

    db.session.flush()


def actualizar_piezas_orden(orden, piezas_norm, concepto='Ajuste de piezas en orden'):
    """Actualiza las piezas de una orden registrando solo diferencias de stock.

    Las líneas de la orden se reconstruyen para reflejar el formulario, pero
    el kardex registra únicamente el delta neto de cada pieza inventariable.
    Las piezas manuales nunca modifican existencias. Todo queda en la misma
    transacción SQLAlchemy que debe confirmar la ruta llamadora.
    """
    anterior = {}
    for op in list(orden.piezas_usadas):
        if op.pieza_id is not None:
            anterior[op.pieza_id] = anterior.get(op.pieza_id, 0.0) + float(op.cantidad or 0)

    solicitado = {}
    manuales = []
    for pid, cantidad, precio in piezas_norm:
        cantidad = float(cantidad)
        precio = float(precio)
        if cantidad <= 0:
            continue
        if pid is None:
            manuales.append((cantidad, max(precio, 0.0)))
        else:
            solicitado[pid] = solicitado.get(pid, 0.0) + cantidad

    piezas = {}
    errores = []
    for pid, nueva_cantidad in solicitado.items():
        pieza = db.session.get(Pieza, pid)
        if pieza is None:
            errores.append('La pieza con id ' + str(pid) + ' no existe')
            continue
        disponible_incluyendo_lo_ya_asignado = float(pieza.cantidad or 0) + anterior.get(pid, 0.0)
        # Las reservas activas de cualquier orden reducen lo que se puede
        # comprometer desde la edición manual de otra orden.
        from models import ReservaPieza
        from sqlalchemy import func
        reservado = db.session.query(func.coalesce(func.sum(ReservaPieza.cantidad), 0)).filter(
            ReservaPieza.pieza_id == pid,
            ReservaPieza.estado == 'reservada',
        ).scalar() or 0
        disponible_incluyendo_lo_ya_asignado -= float(reservado)
        if nueva_cantidad > disponible_incluyendo_lo_ya_asignado:
            errores.append(
                'Pieza "' + str(pieza.nombre) + '": solicitado ' +
                str(nueva_cantidad) + ' > disponible tras reservas ' +
                str(max(0.0, disponible_incluyendo_lo_ya_asignado)))
        piezas[pid] = pieza
    if errores:
        raise StockInsuficiente(errores)

    # Aplicar exclusivamente los deltas netos; delta cero no crea movimiento.
    for pid in set(anterior) | set(solicitado):
        delta = anterior.get(pid, 0.0) - solicitado.get(pid, 0.0)
        if abs(delta) < 1e-9:
            continue
        pieza = piezas.get(pid) or db.session.get(Pieza, pid)
        if delta > 0:
            registrar_entrada(pieza, delta, concepto + ' - Orden ' + str(orden.numero_orden), orden_id=orden.id)
        else:
            registrar_salida(pieza, -delta, concepto + ' - Orden ' + str(orden.numero_orden), orden_id=orden.id)

    # Reemplazar líneas de detalle sin tocar de nuevo el inventario.
    for op in list(orden.piezas_usadas):
        db.session.delete(op)
    db.session.flush()

    total = 0.0
    for pid, cantidad in solicitado.items():
        pieza = piezas[pid]
        precio = float(pieza.precio_venta or 0)
        db.session.add(_orden_pieza(orden, pieza, cantidad, precio))
        total += cantidad * precio
    for cantidad, precio in manuales:
        db.session.add(_orden_pieza(orden, None, cantidad, precio))
        total += cantidad * precio
    return total
