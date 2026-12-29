"""Reglas monetarias y creación de presupuestos versionados."""
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from datetime import datetime

from models import Presupuesto, PresupuestoItem, db

CENTAVO = Decimal('0.01')


def dinero(valor, campo='importe'):
    try:
        numero = Decimal(str(valor if valor not in (None, '') else '0'))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise ValueError(f'El campo {campo} no contiene un importe válido.') from exc
    if not numero.is_finite() or numero < 0:
        raise ValueError(f'El campo {campo} debe ser un importe positivo o cero.')
    return numero.quantize(CENTAVO, rounding=ROUND_HALF_UP)


def calcular_totales(items, descuento, impuesto_porcentaje):
    subtotal = sum((dinero(item['importe'], 'importe') for item in items), Decimal('0'))
    descuento = dinero(descuento, 'descuento')
    try:
        tasa = Decimal(str(impuesto_porcentaje or '0'))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise ValueError('El porcentaje de impuesto no es válido.') from exc
    if not tasa.is_finite() or tasa < 0 or tasa > 100:
        raise ValueError('El impuesto debe estar entre 0 y 100 %.')
    if descuento > subtotal:
        raise ValueError('El descuento no puede superar el subtotal.')
    base = subtotal - descuento
    impuesto = (base * tasa / Decimal('100')).quantize(CENTAVO, rounding=ROUND_HALF_UP)
    total = base + impuesto
    return subtotal, descuento, tasa, impuesto, total


def items_desde_orden(orden):
    items = []
    for linea in orden.piezas_usadas:
        cantidad = Decimal(str(linea.cantidad or 0))
        precio = dinero(linea.precio_unitario)
        importe = (cantidad * precio).quantize(CENTAVO, rounding=ROUND_HALF_UP)
        items.append({
            'tipo': 'pieza',
            'descripcion': linea.pieza_rel.nombre if linea.pieza_rel else 'Pieza / material',
            'cantidad': cantidad,
            'precio_unitario': precio,
            'importe': importe,
        })
    mano_obra = dinero(orden.mano_obra_costo or 0)
    if mano_obra > 0:
        items.append({
            'tipo': 'mano_obra',
            'descripcion': orden.mano_obra_desc or 'Mano de obra',
            'cantidad': Decimal('1'),
            'precio_unitario': mano_obra,
            'importe': mano_obra,
        })
    return items


def crear_presupuesto(orden, usuario_id, moneda, descuento, impuesto_porcentaje,
                      validez_hasta, observaciones):
    items = items_desde_orden(orden)
    subtotal, descuento, tasa, impuesto, total = calcular_totales(
        items, descuento, impuesto_porcentaje)
    version = max((p.version for p in orden.presupuestos), default=0) + 1
    for anterior in orden.presupuestos:
        if anterior.estado == 'pendiente':
            anterior.estado = 'sustituido'
    presupuesto = Presupuesto(
        orden_id=orden.id, version=version, estado='pendiente',
        moneda=moneda, subtotal=subtotal, descuento=descuento,
        impuesto_porcentaje=tasa, impuesto_monto=impuesto, total=total,
        validez_hasta=validez_hasta, observaciones=observaciones,
        creado_por_id=usuario_id, creado_en=datetime.now(),
    )
    presupuesto.items = [PresupuestoItem(**item) for item in items]
    return presupuesto


def lineas_coinciden_con_orden(orden, piezas_propuestas, mano_obra_desc, mano_obra_costo):
    """Comprueba si los conceptos actuales de la orden coinciden con una propuesta.

    Se comparan instantáneas de descripción, cantidad y precio, no solo el
    total: un cambio de pieza por otra del mismo importe también invalida la
    aprobación anterior.
    """
    from models import Pieza

    actuales = items_desde_orden(orden)
    propuestas = []
    for pieza_id, cantidad, precio in piezas_propuestas:
        pieza = db.session.get(Pieza, pieza_id) if pieza_id is not None else None
        cantidad_decimal = Decimal(str(cantidad)).quantize(Decimal('0.001'))
        precio_decimal = dinero(precio, 'precio de pieza')
        importe = (cantidad_decimal * precio_decimal).quantize(
            CENTAVO, rounding=ROUND_HALF_UP)
        propuestas.append({
            'tipo': 'pieza',
            'descripcion': pieza.nombre if pieza else 'Pieza / material',
            'cantidad': cantidad_decimal,
            'precio_unitario': precio_decimal,
            'importe': importe,
        })
    costo_mano_obra = dinero(mano_obra_costo, 'mano de obra')
    if costo_mano_obra > 0:
        propuestas.append({
            'tipo': 'mano_obra',
            'descripcion': (mano_obra_desc or 'Mano de obra').strip(),
            'cantidad': Decimal('1.000'),
            'precio_unitario': costo_mano_obra,
            'importe': costo_mano_obra,
        })

    def clave(item):
        return (
            item['tipo'], item['descripcion'],
            Decimal(str(item['cantidad'])).quantize(Decimal('0.001')),
            dinero(item['precio_unitario']), dinero(item['importe']),
        )

    return sorted(map(clave, actuales)) == sorted(map(clave, propuestas))
