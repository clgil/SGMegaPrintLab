"""La interfaz de clientes diferencia gestión administrativa y consulta técnica."""


def _login(client, username, password='Clave1234'):
    return client.post('/login', data={'usuario': username, 'password': password})


def test_tecnico_ve_clientes_sin_acciones_de_edicion_o_archivado(client, app, base_data):
    from models import Usuario
    from services.extensions import db
    with app.app_context():
        user = Usuario(nombre='Técnico clientes QA', usuario='tecnico_clientes_ui_qa',
                       rol='tecnico', activo=1)
        user.set_password('Clave1234')
        db.session.add(user)
        db.session.commit()
    assert _login(client, 'tecnico_clientes_ui_qa').status_code == 302
    response = client.get('/clientes/')
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert 'clients-page' in html
    assert 'Vista de consulta' in html or 'Consulta' in html
    assert '/clientes/editar/' not in html
    assert '/clientes/eliminar/' not in html
    assert 'Nuevo cliente' not in html


def test_administrador_ve_gestion_de_clientes(logged_client, base_data):
    response = logged_client.get('/clientes/')
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert 'clients-page' in html
    assert 'Nuevo cliente' in html
    assert 'mobile-fab-container d-none' in html
    assert '/clientes/editar/' in html
    assert '/clientes/eliminar/' in html


def test_formulario_cliente_tiene_estructura_saas_y_conserva_campos(logged_client):
    response = logged_client.get('/clientes/nuevo')
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert 'client-form-page' in html
    assert 'name="nombre"' in html
    assert 'name="telefono"' in html
    assert 'name="direccion"' in html
    assert 'name="tipo_cliente"' in html
    assert 'csrf_token' in html


def test_formulario_edicion_muestra_contexto_y_datos_del_cliente(logged_client, base_data):
    response = logged_client.get('/clientes/editar/%s' % base_data['cliente_id'])
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert 'Editar cliente' in html
    assert 'name="nombre"' in html
    assert 'name="telefono"' in html
    assert 'name="direccion"' in html
