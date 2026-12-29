"""Solicitudes, reservas y consumo de piezas por orden."""
from datetime import datetime
from sqlalchemy import func, text
from models import db, Pieza, ReservaPieza, OrdenPieza
from services.inventario_service import registrar_salida, StockInsuficiente


ESTADOS_QUE_RESERVAN = ('reservada',)


def cantidad_reservada(pieza_id, excluir_reserva_id=None):
    query = db.session.query(func.coalesce(func.sum(ReservaPieza.cantidad), 0)).filter(
        ReservaPieza.pieza_id == pieza_id,
        ReservaPieza.estado.in_(ESTADOS_QUE_RESERVAN),
    )
    if excluir_reserva_id is not None:
        query = query.filter(ReservaPieza.id != excluir_reserva_id)
    return float(query.scalar() or 0)


def disponibilidad_pieza(pieza):
    fisico = float(pieza.cantidad or 0)
    reservado = cantidad_reservada(pieza.id)
    return {
        'fisico': fisico,
        'reservado': reservado,
        'disponible': max(0.0, fisico - reservado),
    }


def _bloquear_pieza(pieza_id):
    """Serializa reservas concurrentes en SQLite y usa row-lock donde exista."""
    pieza = db.session.query(Pieza).filter_by(id=pieza_id).with_for_update().one_or_none()
    if pieza is None:
        raise ValueError('La pieza seleccionada no existe.')
    # SQLite no implementa SELECT FOR UPDATE. Un UPDATE no-op obtiene el lock
    # de escritura antes de calcular el stock reservado.
    if db.engine.dialect.name == 'sqlite':
        db.session.execute(text('UPDATE piezas SET cantidad = cantidad WHERE id = :id'),
                           {'id': pieza_id})
        db.session.expire(pieza, ['cantidad'])
    return pieza


def solicitar_pieza(orden, pieza_id, cantidad, usuario_id, observacion=None):
    try:
        cantidad = float(cantidad)
    except (TypeError, ValueError):
        raise ValueError('La cantidad solicitada no es válida.')
    if cantidad <= 0 or cantidad > 100000:
        raise ValueError('La cantidad debe ser mayor que cero y razonable.')
    if orden.estado in ('Entregado', 'Cancelado'):
        raise ValueError('No se pueden solicitar piezas para una orden finalizada.')
    observacion = (observacion or '').strip()
    if len(observacion) > 500:
        raise ValueError('La observación no puede superar 500 caracteres.')

    pieza = _bloquear_pieza(pieza_id)
    disponible = disponibilidad_pieza(pieza)['disponible']
    estado = 'reservada' if cantidad <= disponible else 'solicitada'
    ahora = datetime.now()
    reserva = ReservaPieza(
        orden_id=orden.id, pieza_id=pieza.id, cantidad=cantidad,
        estado=estado, observacion=observacion or None,
        solicitado_en=ahora, solicitado_por_id=usuario_id,
        reservado_en=ahora if estado == 'reservada' else None,
    )
    db.session.add(reserva)
    return reserva, disponibilidad_pieza(pieza)


def reservar_solicitud(reserva, usuario_id):
    if reserva.estado != 'solicitada':
        raise ValueError('Esta solicitud ya fue atendida o no está pendiente.')
    if reserva.orden.estado in ('Entregado', 'Cancelado'):
        raise ValueError('No se puede reservar para una orden finalizada.')
    pieza = _bloquear_pieza(reserva.pieza_id)
    disponible = disponibilidad_pieza(pieza)['disponible']
    if reserva.cantidad > disponible:
        raise StockInsuficiente([
            f'Stock insuficiente para {pieza.nombre}: disponible {disponible:g}, '
            f'solicitado {reserva.cantidad:g}.'
        ])
    reserva.estado = 'reservada'
    reserva.reservado_en = datetime.now()
    reserva.actualizado_por_id = usuario_id
    return reserva


def consumir_reserva(reserva, usuario_id):
    if reserva.estado != 'reservada':
        raise ValueError('Solo se puede consumir una pieza que esté reservada.')
    if reserva.orden.estado in ('Entregado', 'Cancelado'):
        raise ValueError('No se pueden consumir piezas en una orden finalizada.')
    pieza = _bloquear_pieza(reserva.pieza_id)
    if float(pieza.cantidad or 0) < float(reserva.cantidad):
        raise StockInsuficiente([
            f'El stock físico de {pieza.nombre} cambió y ya no cubre la reserva.'
        ])
    precio = float(pieza.precio_venta or 0)
    registrar_salida(
        pieza, reserva.cantidad,
        f'Consumo de reserva #{reserva.id} - Orden {reserva.orden.numero_orden}',
        orden_id=reserva.orden_id,
    )
    db.session.add(OrdenPieza(
        orden_id=reserva.orden_id, pieza_id=pieza.id,
        cantidad=reserva.cantidad, precio_unitario=precio,
    ))
    reserva.estado = 'consumida'
    reserva.consumido_en = datetime.now()
    reserva.actualizado_por_id = usuario_id
    db.session.flush()
    reserva.orden.costo_total = sum(
        float(item.cantidad or 0) * float(item.precio_unitario or 0)
        for item in reserva.orden.piezas_usadas
    ) + float(reserva.orden.mano_obra_costo or 0)
    return reserva


def liberar_reserva(reserva, usuario_id, motivo=None):
    if reserva.estado not in ('solicitada', 'reservada'):
        raise ValueError('Solo se pueden liberar solicitudes pendientes o reservas activas.')
    motivo = (motivo or '').strip()
    if len(motivo) > 500:
        raise ValueError('El motivo no puede superar 500 caracteres.')
    if motivo:
        reserva.observacion = (reserva.observacion + '\n' if reserva.observacion else '') + 'Liberada: ' + motivo
    reserva.estado = 'liberada'
    reserva.liberado_en = datetime.now()
    reserva.actualizado_por_id = usuario_id
    return reserva


def liberar_reservas_orden(orden, usuario_id, motivo='Orden finalizada'):
    """Libera automáticamente reservas no consumidas al cerrar una orden."""
    liberadas = 0
    for reserva in list(orden.reservas_piezas):
        if reserva.estado in ('solicitada', 'reservada'):
            liberar_reserva(reserva, usuario_id, motivo)
            liberadas += 1
    return liberadas
