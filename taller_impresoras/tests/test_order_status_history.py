"""Pruebas de trazabilidad de estados de las órdenes."""


def test_historial_registra_transiciones_reales(logged_client, app, base_data):
    from models import Orden
    from services.extensions import db

    with app.app_context():
        orden = db.session.get(Orden, base_data['orden_id'])
        orden.estado = 'En diagnostico'
        db.session.commit()
        orden.estado = 'En reparacion'
        db.session.commit()

    respuesta = logged_client.get(
        f"/ordenes/api/ordenes/{base_data['orden_id']}/historial")
    assert respuesta.status_code == 200
    eventos = respuesta.get_json()
    assert [evento['estado'] for evento in eventos] == [
        'Recibido', 'En diagnostico', 'En reparacion']
    assert eventos[1]['estado_anterior'] == 'Recibido'
    assert eventos[2]['estado_anterior'] == 'En diagnostico'
    assert eventos[0]['fecha']
    assert eventos[0]['usuario']

    detalle = logged_client.get(f"/ordenes/ver/{base_data['orden_id']}")
    assert detalle.status_code == 200
    html = detalle.get_data(as_text=True)
    assert 'Seguimiento de la reparación' in html
    assert 'Diagnóstico' in html
    assert 'Reparación' in html


def test_comprobante_imprimible_incluye_trazabilidad(logged_client, app, base_data):
    from models import Orden
    from services.extensions import db

    with app.app_context():
        orden = db.session.get(Orden, base_data['orden_id'])
        orden.estado = 'En diagnostico'
        db.session.commit()

    respuesta = logged_client.get(
        f"/ordenes/imprimir/{base_data['orden_id']}")
    assert respuesta.status_code == 200
    html = respuesta.get_data(as_text=True)
    assert 'Seguimiento del servicio' in html
    assert 'Recepción' in html
    assert 'Diagnóstico' in html


def test_historial_api_requiere_autenticacion(client, base_data):
    respuesta = client.get(
        f"/ordenes/api/ordenes/{base_data['orden_id']}/historial")
    assert respuesta.status_code == 302


def test_pdf_real_se_genera_con_historial(app, base_data):
    from models import Orden
    from services.extensions import db
    from services.pdf_service import pdf_service
    from services.orden_historial_service import obtener_historial_estados

    with app.app_context():
        orden = db.session.get(Orden, base_data['orden_id'])
        orden.estado = 'En diagnostico'
        db.session.commit()
        historial = obtener_historial_estados(orden.id)
        pdf = pdf_service.generar_recibo_orden(orden, {}, historial)
        assert pdf is not None
        contenido = pdf.getvalue()
        assert contenido.startswith(b'%PDF')
        assert len(contenido) > 1000


def test_historial_es_compatible_con_bd_sin_audit_log(app, base_data):
    from models import AuditLog
    from services.extensions import db
    from services.orden_historial_service import obtener_historial_estados

    with app.app_context():
        AuditLog.__table__.drop(db.engine)
        assert obtener_historial_estados(base_data['orden_id']) == []
