from datetime import date
from models import db, Usuario, Orden, OrdenNota


def _tecnico_login(app, client, tecnico_id):
    with app.app_context():
        user = Usuario(nombre='Técnico de prueba', usuario='qa_worklog_tecnico',
                       rol='tecnico', activo=1, tecnico_id=tecnico_id)
        user.set_password('ClaveSegura123!')
        db.session.add(user)
        db.session.commit()
    client.post('/login', data={'usuario': 'qa_worklog_tecnico',
                                'password': 'ClaveSegura123!'})


def test_tecnico_registra_intervencion_sin_cambiar_estado_ni_stock(app, client, base_data):
    with app.app_context():
        orden = db.session.get(Orden, base_data['orden_id'])
        orden.tecnico_id = base_data['tecnico_id']
        estado_inicial = orden.estado
        stock_inicial = db.session.get(__import__('models').Pieza, base_data['pieza_id']).cantidad
        db.session.commit()
    _tecnico_login(app, client, base_data['tecnico_id'])

    response = client.post(f"/ordenes/{base_data['orden_id']}/registro-tecnico", data={
        'diagnostico': 'Fuente con tensión inestable.',
        'trabajo_realizado': 'Medición de salida y prueba de carga; pendiente sustituir componente.'
    })
    assert response.status_code == 302
    with app.app_context():
        orden = db.session.get(Orden, base_data['orden_id'])
        pieza = db.session.get(__import__('models').Pieza, base_data['pieza_id'])
        nota = OrdenNota.query.filter_by(orden_id=orden.id).one()
        assert orden.estado == estado_inicial
        assert orden.diagnostico == 'Fuente con tensión inestable.'
        assert pieza.cantidad == stock_inicial
        assert '[Registro técnico]' in nota.texto
        assert 'Medición de salida' in nota.texto
        assert 'Fuente con tensión inestable.' in nota.texto


def test_registro_tecnico_exige_contenido(client, logged_client, base_data):
    response = logged_client.post(f"/ordenes/{base_data['orden_id']}/registro-tecnico", data={})
    assert response.status_code == 302
    with logged_client.application.app_context():
        assert OrdenNota.query.filter_by(orden_id=base_data['orden_id']).count() == 0


def test_tecnico_no_puede_registrar_intervencion_en_orden_ajena(app, client, base_data):
    _tecnico_login(app, client, base_data['tecnico_id'])
    with app.app_context():
        orden = db.session.get(Orden, base_data['orden_id'])
        orden.tecnico_id = None
        db.session.commit()
    response = client.post(f"/ordenes/{base_data['orden_id']}/registro-tecnico", data={
        'trabajo_realizado': 'Intento no autorizado'
    })
    assert response.status_code == 404


def test_no_admite_registro_en_orden_cerrada(logged_client, app, base_data):
    with app.app_context():
        orden = db.session.get(Orden, base_data['orden_id'])
        orden.estado = 'Entregado'
        db.session.commit()
    response = logged_client.post(f"/ordenes/{base_data['orden_id']}/registro-tecnico", data={
        'trabajo_realizado': 'No debe guardarse'
    })
    assert response.status_code == 302
    with app.app_context():
        assert OrdenNota.query.filter_by(orden_id=base_data['orden_id']).count() == 0


def test_detalle_incluye_bitacora_y_separa_el_cambio_de_estado(logged_client, base_data):
    response = logged_client.get(f"/ordenes/ver/{base_data['orden_id']}")
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert 'id="registro-tecnico"' in html
    assert 'name="trabajo_realizado"' in html
    assert 'Guardar registro técnico' in html
    assert 'El registro quedará asociado a tu usuario y fecha' in html
    # El formulario de cambio de estado no duplica el campo de diagnóstico.
    assert html.count('id="technician-diagnosis"') == 1
