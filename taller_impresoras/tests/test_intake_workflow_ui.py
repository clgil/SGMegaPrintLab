"""Regresiones de presentación y permisos del flujo de recepción."""


def test_formulario_nueva_orden_presenta_flujo_de_entrada(logged_client):
    response = logged_client.get('/ordenes/nuevo')
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert 'intake-form-page' in html
    assert 'intake-section__number' in html
    assert 'Datos del cliente' in html
    assert 'Fotos de recepción · evidencia de entrada' in html
    assert 'fotos_recepcion' in html
    assert 'name="csrf_token"' in html
    assert 'MEGAPRINT LAB · RECEPCIÓN DE EQUIPOS' in html


def test_recepcion_puede_abrir_alta_y_volver_a_su_panel(app, client):
    from models import Usuario
    from services.extensions import db
    with app.app_context():
        user = Usuario(nombre='Recepción QA', usuario='recepcion_intake_ui',
                       rol='recepcion', activo=1)
        user.set_password('ClaveSegura123!')
        db.session.add(user)
        db.session.commit()
    client.post('/login', data={'usuario': 'recepcion_intake_ui',
                                'password': 'ClaveSegura123!'})
    response = client.get('/ordenes/nuevo')
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert 'Datos de recepción' in html
    assert 'name="fotos_recepcion"' in html
    assert 'href="/recepcion/"' in html
    assert 'tecnico_id' not in html
    assert client.get('/ordenes/').status_code == 302


def test_panel_recepcion_conserva_busqueda_y_acciones_de_entrega(app, client, base_data):
    from models import Usuario
    from services.extensions import db
    with app.app_context():
        user = Usuario(nombre='Recepción QA', usuario='recepcion_panel_ui',
                       rol='recepcion', activo=1)
        user.set_password('ClaveSegura123!')
        db.session.add(user)
        db.session.commit()
    client.post('/login', data={'usuario': 'recepcion_panel_ui',
                                'password': 'ClaveSegura123!'})
    response = client.get('/recepcion/')
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert 'intake-dashboard' in html
    assert 'Buscar orden o cliente' in html
    assert 'Recibir equipo' in html
    assert 'Estado de la orden' in html
