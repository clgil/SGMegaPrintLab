"""Pruebas del flujo guiado de acciones rápidas en el detalle de órdenes."""


def test_detalle_muestra_accion_contextual(logged_client, base_data):
    response = logged_client.get(f"/ordenes/ver/{base_data['orden_id']}")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert 'Continuar reparación' in html
    assert 'Iniciar diagnóstico' in html
    assert 'name="estado" value="En diagnostico"' in html


def test_accion_rapida_inicia_diagnostico_y_registra_observacion(
        logged_client, app, base_data):
    from models import Orden, OrdenNota
    from services.extensions import db

    response = logged_client.post(
        f"/ordenes/{base_data['orden_id']}/accion",
        data={'estado': 'En diagnostico',
              'observacion': 'Se realiza inspección visual inicial.'})
    assert response.status_code == 302
    with app.app_context():
        orden = db.session.get(Orden, base_data['orden_id'])
        nota = OrdenNota.query.filter_by(orden_id=orden.id).one()
        assert orden.estado == 'En diagnostico'
        assert 'Recibido → En diagnostico' in nota.texto
        assert 'inspección visual' in nota.texto
        assert nota.usuario_id is not None


def test_no_inicia_reparacion_sin_diagnostico(logged_client, app, base_data):
    from models import Orden
    from services.extensions import db

    response = logged_client.post(
        f"/ordenes/{base_data['orden_id']}/accion",
        data={'estado': 'En reparacion'})
    assert response.status_code == 302
    with app.app_context():
        orden = db.session.get(Orden, base_data['orden_id'])
        assert orden.estado == 'Recibido'
        assert orden.fecha_inicio_reparacion is None


def test_inicia_reparacion_con_diagnostico(logged_client, app, base_data):
    from models import Orden
    from services.extensions import db

    with app.app_context():
        orden = db.session.get(Orden, base_data['orden_id'])
        orden.estado = 'En diagnostico'
        orden.diagnostico = 'Cabezal obstruido; requiere limpieza.'
        db.session.commit()

    response = logged_client.post(
        f"/ordenes/{base_data['orden_id']}/accion",
        data={'estado': 'En reparacion', 'observacion': 'Comienza limpieza.'})
    assert response.status_code == 302
    with app.app_context():
        orden = db.session.get(Orden, base_data['orden_id'])
        assert orden.estado == 'En reparacion'
        assert orden.fecha_inicio_reparacion is not None


def test_accion_bloquea_presupuesto_pendiente(logged_client, app, base_data):
    from models import Orden, Presupuesto
    from services.extensions import db

    with app.app_context():
        orden = db.session.get(Orden, base_data['orden_id'])
        orden.estado = 'En diagnostico'
        orden.diagnostico = 'Falla identificada.'
        presupuesto = Presupuesto(
            orden_id=orden.id, version=1, estado='pendiente', moneda='CUP',
            subtotal=100, descuento=0, impuesto_porcentaje=0,
            impuesto_monto=0, total=100,
            creado_por_id=1)
        db.session.add(presupuesto)
        db.session.commit()

    response = logged_client.post(
        f"/ordenes/{base_data['orden_id']}/accion",
        data={'estado': 'En reparacion'})
    assert response.status_code == 302
    with app.app_context():
        assert db.session.get(Orden, base_data['orden_id']).estado == 'En diagnostico'


def test_accion_rapida_rechaza_saltos_y_doble_envio(logged_client, app, base_data):
    from models import Orden
    from services.extensions import db

    url = f"/ordenes/{base_data['orden_id']}/accion"
    response = logged_client.post(url, data={'estado': 'Entregado'})
    assert response.status_code == 302
    with app.app_context():
        assert db.session.get(Orden, base_data['orden_id']).estado == 'Recibido'

    logged_client.post(url, data={'estado': 'En diagnostico'})
    logged_client.post(url, data={'estado': 'En diagnostico'})
    with app.app_context():
        assert db.session.get(Orden, base_data['orden_id']).estado == 'En diagnostico'


def test_entrega_activa_garantia_desde_fecha_real(logged_client, app, base_data):
    from datetime import date
    from models import Orden
    from services.extensions import db

    with app.app_context():
        orden = db.session.get(Orden, base_data['orden_id'])
        orden.estado = 'Listo para entregar'
        orden.diagnostico = 'Limpieza y prueba completadas.'
        orden.garantia_meses = 3
        db.session.commit()

    response = logged_client.post(
        f"/ordenes/{base_data['orden_id']}/accion",
        data={'estado': 'Entregado', 'observacion': 'Cliente recibe equipo probado.'})
    assert response.status_code == 302
    with app.app_context():
        orden = db.session.get(Orden, base_data['orden_id'])
        assert orden.estado == 'Entregado'
        assert orden.fecha_entrega == date.today()
        assert orden.fecha_fin_garantia is not None
        assert not _garantia_anterior_a_entrega(orden)


def _garantia_anterior_a_entrega(orden):
    return orden.fecha_fin_garantia < orden.fecha_entrega


def test_accion_rapida_guarda_diagnostico_desde_el_detalle(
        logged_client, app, base_data):
    from models import Orden
    from services.extensions import db

    with app.app_context():
        orden = db.session.get(Orden, base_data['orden_id'])
        orden.estado = 'En diagnostico'
        db.session.commit()

    response = logged_client.post(
        f"/ordenes/{base_data['orden_id']}/accion",
        data={'estado': 'Esperando piezas',
              'diagnostico': 'Cabezal con circuito abierto; requiere repuesto.',
              'observacion': 'Se solicita cotización del cabezal.'})
    assert response.status_code == 302
    with app.app_context():
        orden = db.session.get(Orden, base_data['orden_id'])
        assert orden.estado == 'Esperando piezas'
        assert orden.diagnostico == 'Cabezal con circuito abierto; requiere repuesto.'


def test_detalle_ofrece_diagnostico_inline_y_confirmacion_de_cierre(
        logged_client, app, base_data):
    from models import Orden
    from services.extensions import db

    with app.app_context():
        orden = db.session.get(Orden, base_data['orden_id'])
        orden.estado = 'En reparacion'
        orden.diagnostico = 'Falla identificada.'
        db.session.commit()

    response = logged_client.get(f"/ordenes/ver/{base_data['orden_id']}")
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert 'Marcar listo para entregar' in html
    assert 'data-confirm="¿Marcar la orden como lista para entregar?' in html


def test_detalle_muestra_campo_diagnostico_si_aun_no_existe(
        logged_client, app, base_data):
    from models import Orden
    from services.extensions import db

    with app.app_context():
        orden = db.session.get(Orden, base_data['orden_id'])
        orden.estado = 'En diagnostico'
        db.session.commit()

    response = logged_client.get(f"/ordenes/ver/{base_data['orden_id']}")
    html = response.get_data(as_text=True)
    assert 'name="diagnostico"' in html
    assert 'Diagnóstico técnico' in html
    assert 'Iniciar reparación' in html


def test_guardar_diagnostico_sin_cambiar_de_etapa(
        logged_client, app, base_data):
    from models import Orden, Presupuesto
    from services.extensions import db

    with app.app_context():
        orden = db.session.get(Orden, base_data['orden_id'])
        orden.estado = 'En diagnostico'
        db.session.add(Presupuesto(
            orden_id=orden.id, version=1, estado='pendiente', moneda='CUP',
            subtotal=100, descuento=0, impuesto_porcentaje=0,
            impuesto_monto=0, total=100, creado_por_id=1))
        db.session.commit()

    response = logged_client.post(
        f"/ordenes/{base_data['orden_id']}/accion",
        data={'estado': 'En diagnostico',
              'diagnostico': 'Fuente estable; fusible principal abierto.'})
    assert response.status_code == 302
    with app.app_context():
        orden = db.session.get(Orden, base_data['orden_id'])
        assert orden.estado == 'En diagnostico'
        assert orden.diagnostico == 'Fuente estable; fusible principal abierto.'


def test_no_permite_esperar_piezas_sin_diagnostico(
        logged_client, app, base_data):
    from models import Orden
    from services.extensions import db

    with app.app_context():
        orden = db.session.get(Orden, base_data['orden_id'])
        orden.estado = 'En diagnostico'
        db.session.commit()

    response = logged_client.post(
        f"/ordenes/{base_data['orden_id']}/accion",
        data={'estado': 'Esperando piezas'})
    assert response.status_code == 302
    with app.app_context():
        assert db.session.get(Orden, base_data['orden_id']).estado == 'En diagnostico'
