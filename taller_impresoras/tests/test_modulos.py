"""Activación/desactivación segura de módulos opcionales."""


def test_modulos_aparecen_en_configuracion_admin(logged_client):
    respuesta = logged_client.get('/backup/modulos')
    assert respuesta.status_code == 200
    html = respuesta.get_data(as_text=True)
    assert 'Módulos del sistema' in html
    assert 'Presupuestos y aprobación' in html
    assert 'Pagos y saldos' in html
    assert 'Solicitudes y reservas de piezas' in html


def test_modulos_habilitados_por_defecto_para_no_romper_instalaciones_existentes(app):
    from services.modulos_service import obtener_modulos
    with app.app_context():
        assert obtener_modulos() == {
            'presupuestos': True, 'pagos': True, 'reservas_piezas': True,
        }


def test_admin_puede_desactivar_presupuestos_y_se_bloquean_rutas(
        logged_client, app, base_data):
    from models import Configuracion
    from services.extensions import db

    respuesta = logged_client.post('/backup/modulos', data={
        'modulo_pagos': '1', 'modulo_reservas_piezas': '1',
    }, follow_redirects=True)
    assert respuesta.status_code == 200
    assert 'configuración de módulos actualizada' in respuesta.get_data(as_text=True).lower()
    respuesta = logged_client.get(f"/ordenes/{base_data['orden_id']}/presupuestos/nuevo")
    assert respuesta.status_code == 302
    respuesta = logged_client.get(f"/ordenes/ver/{base_data['orden_id']}")
    html = respuesta.get_data(as_text=True)
    assert 'order-budget-card' not in html
    assert 'Pagos y saldo pendiente' in html
    with app.app_context():
        assert db.session.get(Configuracion, 'modulo_presupuestos').valor == '0'


def test_desactivar_pagos_bloquea_operaciones_y_oculta_seccion(
        logged_client, app, base_data):
    logged_client.post('/backup/modulos', data={
        'modulo_presupuestos': '1', 'modulo_reservas_piezas': '1',
    })
    respuesta = logged_client.post(f"/ordenes/{base_data['orden_id']}/pagos", data={
        'monto': '1', 'metodo': 'efectivo',
    })
    assert respuesta.status_code == 302
    detalle = logged_client.get(f"/ordenes/ver/{base_data['orden_id']}")
    assert 'Pagos y saldo pendiente' not in detalle.get_data(as_text=True)


def test_no_se_puede_desactivar_reservas_con_solicitudes_activas(
        logged_client, app, base_data):
    from models import ReservaPieza
    from services.extensions import db

    logged_client.post(f"/ordenes/{base_data['orden_id']}/piezas/solicitar", data={
        'pieza_id': str(base_data['pieza_id']), 'cantidad': '2',
    })
    with app.app_context():
        assert ReservaPieza.query.count() == 1
    respuesta = logged_client.post('/backup/modulos', data={
        'modulo_presupuestos': '1', 'modulo_pagos': '1',
    }, follow_redirects=True)
    assert 'no se puede desactivar reservas de piezas' in respuesta.get_data(as_text=True).lower()
    with app.app_context():
        assert db.session.get(ReservaPieza, 1).estado == 'reservada'


def test_modulo_configuracion_solo_admin(client, app):
    from models import Usuario
    from services.extensions import db
    with app.app_context():
        tecnico = Usuario(nombre='Técnico', usuario='tec', rol='tecnico', activo=1)
        tecnico.set_password('Clave1234')
        db.session.add(tecnico)
        db.session.commit()
    client.post('/login', data={'usuario': 'tec', 'password': 'Clave1234'})
    respuesta = client.get('/backup/modulos')
    assert respuesta.status_code == 302
    assert respuesta.headers.get('Location') == '/'


def test_desactivar_modulos_no_elimina_datos_historicos(
        logged_client, app, base_data):
    from models import Presupuesto
    from services.extensions import db
    from decimal import Decimal
    with app.app_context():
        presupuesto = Presupuesto(
            orden_id=base_data['orden_id'], version=1, estado='aprobado',
            moneda='CUP', subtotal=Decimal('100'), descuento=Decimal('0'),
            impuesto_porcentaje=Decimal('0'), impuesto_monto=Decimal('0'),
            total=Decimal('100'))
        db.session.add(presupuesto)
        db.session.commit()
        pid = presupuesto.id
    logged_client.post('/backup/modulos', data={
        'modulo_pagos': '1', 'modulo_reservas_piezas': '1',
    })
    with app.app_context():
        assert db.session.get(Presupuesto, pid) is not None


def test_orden_puede_avanzar_sin_aprobacion_si_presupuestos_esta_desactivado(
        logged_client, app, base_data):
    from models import Orden, Presupuesto
    from services.extensions import db
    from decimal import Decimal
    with app.app_context():
        orden = db.session.get(Orden, base_data['orden_id'])
        orden.estado = 'En diagnostico'
        orden.diagnostico = 'Falla identificada.'
        db.session.add(Presupuesto(
            orden_id=orden.id, version=1, estado='pendiente', moneda='CUP',
            subtotal=Decimal('100'), descuento=Decimal('0'),
            impuesto_porcentaje=Decimal('0'), impuesto_monto=Decimal('0'),
            total=Decimal('100')))
        db.session.commit()
    logged_client.post('/backup/modulos', data={
        'modulo_pagos': '1', 'modulo_reservas_piezas': '1',
    })
    respuesta = logged_client.post(
        f"/ordenes/{base_data['orden_id']}/accion",
        data={'estado': 'En reparacion'})
    assert respuesta.status_code == 302
    with app.app_context():
        assert db.session.get(Orden, base_data['orden_id']).estado == 'En reparacion'
