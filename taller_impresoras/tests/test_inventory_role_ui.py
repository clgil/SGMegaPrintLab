"""La interfaz de inventario respeta los permisos de cada rol."""


def _login(client, username, password='Clave1234'):
    return client.post('/login', data={'usuario': username, 'password': password})


def test_tecnico_solo_ve_acciones_de_consulta(client, app, base_data):
    from models import Usuario
    from services.extensions import db
    with app.app_context():
        user = Usuario(nombre='Técnico QA', usuario='tecnico_ui_qa',
                       rol='tecnico', activo=1)
        user.set_password('Clave1234')
        db.session.add(user)
        db.session.commit()
    assert _login(client, 'tecnico_ui_qa').status_code == 302

    listado = client.get('/inventario/')
    detalle = client.get('/inventario/ver/%s' % base_data['pieza_id'])
    assert listado.status_code == 200
    assert detalle.status_code == 200
    assert '/inventario/ver/%s' % base_data['pieza_id'] in listado.get_data(as_text=True)
    assert '/inventario/editar/%s' % base_data['pieza_id'] not in listado.get_data(as_text=True)
    assert 'Registrar Entrada' not in detalle.get_data(as_text=True)
    assert 'Editar' not in detalle.get_data(as_text=True)


def test_administrador_ve_acciones_de_gestion(logged_client, base_data):
    listado = logged_client.get('/inventario/')
    detalle = logged_client.get('/inventario/ver/%s' % base_data['pieza_id'])
    assert listado.status_code == 200
    assert detalle.status_code == 200
    assert '/inventario/editar/%s' % base_data['pieza_id'] in listado.get_data(as_text=True)
    assert 'Registrar Entrada' in detalle.get_data(as_text=True)
    assert 'Editar' in detalle.get_data(as_text=True)
