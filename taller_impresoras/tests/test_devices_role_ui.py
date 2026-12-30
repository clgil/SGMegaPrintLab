"""Pruebas de presentación y permisos del módulo de dispositivos."""


def test_listado_dispositivos_muestra_datos_y_acciones_administrativas(logged_client, app, base_data):
    from models import Dispositivo
    from services.extensions import db
    with app.app_context():
        equipo = Dispositivo(cliente_id=base_data['cliente_id'], marca='Epson', modelo='L3210 QA UI',
                             numero_serie='QA-DEVICE-UI-001', tipo='Inyección de tinta')
        db.session.add(equipo)
        db.session.commit()
        equipo_id = equipo.id
    response = logged_client.get('/dispositivos/')
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert 'Equipos registrados' in html
    assert 'L3210 QA UI' in html
    assert 'QA-DEVICE-UI-001' in html
    assert f'/dispositivos/{equipo_id}/historial' in html
    assert f'/dispositivos/editar/{equipo_id}' in html
    assert 'devices-mobile-card' in html


def test_formulario_dispositivo_conserva_campos_y_estructura_saas(logged_client):
    response = logged_client.get('/dispositivos/nuevo')
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert 'device-form-page' in html
    for field in ('cliente_id', 'tipo', 'marca', 'modelo', 'numero_serie', 'problema_frecuente', 'observaciones'):
        assert f'name="{field}"' in html
    assert 'csrf_token' in html


def test_recepcion_solo_tiene_acceso_al_alta_y_no_al_listado_global(app, client, base_data):
    from models import Usuario
    from services.extensions import db
    with app.app_context():
        user = Usuario(nombre='Recepción QA UI', usuario='recepcion_devices_ui', rol='recepcion', activo=1)
        user.set_password('ClaveSegura123!')
        db.session.add(user)
        db.session.commit()
    client.post('/login', data={'usuario': 'recepcion_devices_ui', 'password': 'ClaveSegura123!'})
    assert client.get('/dispositivos/').status_code == 302
    response = client.get('/dispositivos/nuevo')
    assert response.status_code == 200
    assert 'device-form-page' in response.get_data(as_text=True)
    assert client.get('/dispositivos/editar/1').status_code == 302
