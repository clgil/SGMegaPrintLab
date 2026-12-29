"""Cobros parciales, saldo, monedas y anulaciones por orden."""
from datetime import datetime
from decimal import Decimal

from models import PagoOrden, Presupuesto, db


def _crear_presupuesto(orden_id, total='100.00', moneda='CUP', estado='aprobado'):
    presupuesto = Presupuesto(
        orden_id=orden_id, version=1, estado=estado, moneda=moneda,
        subtotal=Decimal(total), descuento=Decimal('0'),
        impuesto_porcentaje=Decimal('0'), impuesto_monto=Decimal('0'),
        total=Decimal(total), creado_en=datetime.now(),
    )
    db.session.add(presupuesto)
    db.session.commit()
    return presupuesto.id


def test_pago_parcial_actualiza_saldo_y_se_muestra_en_detalle(logged_client, app, base_data):
    with app.app_context():
        presupuesto_id = _crear_presupuesto(base_data['orden_id'])
    respuesta = logged_client.post(f"/ordenes/{base_data['orden_id']}/pagos", data={
        'monto': '35.50', 'metodo': 'efectivo', 'referencia': 'REC-001',
    })
    assert respuesta.status_code == 302
    detalle = logged_client.get(f"/ordenes/ver/{base_data['orden_id']}")
    html = detalle.get_data(as_text=True)
    assert 'CUP 100.00' in html
    assert 'CUP 35.50' in html
    assert 'CUP 64.50' in html
    with app.app_context():
        pago = PagoOrden.query.one()
        assert pago.presupuesto_id == presupuesto_id
        assert pago.recibido_por_id is not None
        assert pago.estado == 'activo'


def test_no_permite_pago_mayor_que_saldo(logged_client, app, base_data):
    with app.app_context():
        _crear_presupuesto(base_data['orden_id'], '100.00')
    logged_client.post(f"/ordenes/{base_data['orden_id']}/pagos", data={
        'monto': '100.01', 'metodo': 'efectivo',
    })
    with app.app_context():
        assert PagoOrden.query.count() == 0


def test_no_permite_pago_si_presupuesto_no_esta_aprobado(logged_client, app, base_data):
    with app.app_context():
        _crear_presupuesto(base_data['orden_id'], estado='pendiente')
    logged_client.post(f"/ordenes/{base_data['orden_id']}/pagos", data={
        'monto': '10', 'metodo': 'efectivo',
    })
    with app.app_context():
        assert PagoOrden.query.count() == 0


def test_pago_legacy_sin_presupuesto_usa_cup(logged_client, app, base_data):
    with app.app_context():
        from models import Orden
        orden = db.session.get(Orden, base_data['orden_id'])
        orden.costo_total = 75
        db.session.commit()
    logged_client.post(f"/ordenes/{base_data['orden_id']}/pagos", data={
        'monto': '25', 'metodo': 'transferencia',
    })
    with app.app_context():
        pago = PagoOrden.query.one()
        assert pago.moneda == 'CUP'
        assert pago.presupuesto_id is None


def test_anulacion_con_motivo_conserva_pago_y_recalcula_saldo(logged_client, app, base_data):
    with app.app_context():
        _crear_presupuesto(base_data['orden_id'])
    logged_client.post(f"/ordenes/{base_data['orden_id']}/pagos", data={
        'monto': '40', 'metodo': 'efectivo',
    })
    with app.app_context():
        pago_id = PagoOrden.query.one().id
    anulacion = logged_client.post(f'/ordenes/pagos/{pago_id}/anular', data={
        'motivo_anulacion': 'Duplicado en caja',
    })
    assert anulacion.status_code == 302
    detalle = logged_client.get(f"/ordenes/ver/{base_data['orden_id']}")
    html = detalle.get_data(as_text=True)
    assert 'CUP 0.00' in html
    assert 'Duplicado en caja' in html
    with app.app_context():
        pago = db.session.get(PagoOrden, pago_id)
        assert pago.estado == 'anulado'
        assert pago.anulado_por_id is not None
        assert pago.anulado_en is not None


def test_no_permite_anulacion_sin_motivo_y_no_elimina_registro(logged_client, app, base_data):
    with app.app_context():
        _crear_presupuesto(base_data['orden_id'])
    logged_client.post(f"/ordenes/{base_data['orden_id']}/pagos", data={
        'monto': '10', 'metodo': 'efectivo',
    })
    with app.app_context():
        pago_id = PagoOrden.query.one().id
    logged_client.post(f'/ordenes/pagos/{pago_id}/anular', data={'motivo_anulacion': 'no'})
    with app.app_context():
        pago = db.session.get(PagoOrden, pago_id)
        assert pago.estado == 'activo'
        assert PagoOrden.query.count() == 1


def test_pago_no_mezcla_moneda_de_presupuesto(logged_client, app, base_data):
    with app.app_context():
        _crear_presupuesto(base_data['orden_id'], '100.00', 'USD')
    logged_client.post(f"/ordenes/{base_data['orden_id']}/pagos", data={
        'monto': '25', 'metodo': 'transferencia',
    })
    detalle = logged_client.get(f"/ordenes/ver/{base_data['orden_id']}")
    html = detalle.get_data(as_text=True)
    assert 'USD 100.00' in html
    assert 'USD 25.00' in html
    assert 'USD 75.00' in html
    assert 'CUP 25.00' not in html


def test_tecnico_no_puede_registrar_ni_anular_pagos(client, app, base_data):
    from models import Usuario
    tecnico = Usuario(nombre='Técnico', usuario='tecnico_pago', rol='tecnico', activo=1)
    tecnico.set_password('Tecnico1234')
    with app.app_context():
        db.session.add(tecnico)
        db.session.commit()
        _crear_presupuesto(base_data['orden_id'])
    client.post('/login', data={'usuario': 'tecnico_pago', 'password': 'Tecnico1234'})
    respuesta = client.post(f"/ordenes/{base_data['orden_id']}/pagos", data={
        'monto': '10', 'metodo': 'efectivo',
    })
    assert respuesta.status_code == 302
    with app.app_context():
        assert PagoOrden.query.count() == 0


def test_pago_de_moneda_anterior_no_se_convierte_ni_se_aplica_a_nueva_version(logged_client, app, base_data):
    with app.app_context():
        presupuesto_id = _crear_presupuesto(base_data['orden_id'], '100.00', 'USD')
    logged_client.post(f"/ordenes/{base_data['orden_id']}/pagos", data={
        'monto': '20', 'metodo': 'transferencia',
    })
    with app.app_context():
        anterior = db.session.get(Presupuesto, presupuesto_id)
        anterior.estado = 'sustituido'
        nueva = Presupuesto(
            orden_id=base_data['orden_id'], version=2, estado='aprobado',
            moneda='CUP', subtotal=Decimal('90'), descuento=Decimal('0'),
            impuesto_porcentaje=Decimal('0'), impuesto_monto=Decimal('0'),
            total=Decimal('90'), creado_en=datetime.now(),
        )
        db.session.add(nueva)
        db.session.commit()
    detalle = logged_client.get(f"/ordenes/ver/{base_data['orden_id']}")
    html = detalle.get_data(as_text=True)
    assert 'CUP 90.00' in html
    assert 'CUP 0.00' in html
    assert 'USD 20.00' in html


def test_pagos_y_anulaciones_quedan_en_bitacora_auditada(logged_client, app, base_data):
    from models import AuditLog
    with app.app_context():
        _crear_presupuesto(base_data['orden_id'])
    logged_client.post(f"/ordenes/{base_data['orden_id']}/pagos", data={
        'monto': '15', 'metodo': 'efectivo',
    })
    with app.app_context():
        pago_id = PagoOrden.query.one().id
        creados = AuditLog.query.filter_by(table_name='pagos_orden', action='CREATE').count()
        assert creados == 1
    logged_client.post(f'/ordenes/pagos/{pago_id}/anular', data={
        'motivo_anulacion': 'Error en el importe',
    })
    with app.app_context():
        actualizados = AuditLog.query.filter_by(table_name='pagos_orden', action='UPDATE').count()
        assert actualizados == 1


def test_segundo_pago_no_puede_superar_saldo_restante(logged_client, app, base_data):
    with app.app_context():
        _crear_presupuesto(base_data['orden_id'], '100.00')
    logged_client.post(f"/ordenes/{base_data['orden_id']}/pagos", data={
        'monto': '80', 'metodo': 'efectivo',
    })
    logged_client.post(f"/ordenes/{base_data['orden_id']}/pagos", data={
        'monto': '20.01', 'metodo': 'efectivo',
    })
    with app.app_context():
        pagos = PagoOrden.query.filter_by(estado='activo').all()
        assert len(pagos) == 1
        assert Decimal(str(pagos[0].monto)) == Decimal('80.00')
