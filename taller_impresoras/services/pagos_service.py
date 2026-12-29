"""Reglas de cobros y saldo por orden sin conversiones entre monedas."""
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from models import PagoOrden, Presupuesto

CENTAVO = Decimal('0.01')
MONEDAS = ('CUP', 'USD', 'MLC')


def importe_positivo(valor):
    try:
        monto = Decimal(str(valor if valor not in (None, '') else ''))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise ValueError('Introduce un importe válido.') from exc
    if not monto.is_finite() or monto <= 0:
        raise ValueError('El importe del pago debe ser mayor que cero.')
    if monto > Decimal('9999999999.99'):
        raise ValueError('El importe supera el máximo permitido.')
    return monto.quantize(CENTAVO, rounding=ROUND_HALF_UP)


def resumen_financiero_orden(orden):
    presupuesto = Presupuesto.query.filter_by(orden_id=orden.id).order_by(
        Presupuesto.version.desc()).first()
    if presupuesto:
        moneda = presupuesto.moneda
        total = Decimal(str(presupuesto.total)).quantize(CENTAVO)
        habilitado = presupuesto.estado == 'aprobado'
        motivo = None if habilitado else (
            'El último presupuesto debe estar aprobado antes de registrar cobros.'
        )
        presupuesto_id = presupuesto.id
    else:
        # Compatibilidad de órdenes antiguas: sus importes históricos se interpretan en CUP.
        moneda = 'CUP'
        total = Decimal(str(orden.costo_total or 0)).quantize(CENTAVO)
        habilitado = True
        motivo = None
        presupuesto_id = None

    pagos = PagoOrden.query.filter_by(orden_id=orden.id).order_by(
        PagoOrden.recibido_en.desc(), PagoOrden.id.desc()).all()
    abonado = sum((Decimal(str(p.monto)) for p in pagos
                   if p.estado == 'activo' and p.moneda == moneda), Decimal('0.00'))
    saldo = max(total - abonado, Decimal('0.00'))
    excedente = max(abonado - total, Decimal('0.00'))
    otros_pagos = {}
    for pago in pagos:
        if pago.estado == 'activo' and pago.moneda != moneda:
            otros_pagos[pago.moneda] = otros_pagos.get(pago.moneda, Decimal('0.00')) + Decimal(str(pago.monto))
    if orden.estado == 'Cancelado':
        habilitado = False
        motivo = 'No se admiten cobros en órdenes canceladas.'
    if total <= 0:
        habilitado = False
        motivo = 'La orden no tiene un importe cobrable definido.'
    if saldo <= 0:
        habilitado = False
        motivo = 'La orden no tiene saldo pendiente en esta moneda.'
    return {
        'presupuesto': presupuesto, 'presupuesto_id': presupuesto_id,
        'moneda': moneda, 'total': total, 'abonado': abonado,
        'saldo': saldo, 'excedente': excedente, 'otros_pagos': otros_pagos,
        'pagos': pagos, 'habilitado': habilitado,
        'motivo': motivo,
    }
