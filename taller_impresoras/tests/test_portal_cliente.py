"""Pruebas de registro pendiente, vinculación administrativa y aislamiento del portal."""
from datetime import date

from models import db, Cliente, Usuario, Orden


def _registrar(client, usuario='empresa_demo', nombre='Empresa Demo'):
    return client.post('/registro', data={
        'usuario': usuario,
        'password': 'ClaveSegura123!',
        'password_confirm': 'ClaveSegura123!',
        'nombre_completo': nombre,
        'telefono': '55512345',
        'direccion': 'Santa Clara',
        'tipo_cliente': 'Mypyme',
    }, follow_redirects=True)


def _crear_solicitud(app):
    with app.app_context():
        usuario = Usuario(nombre='Empresa Demo', usuario='empresa_demo', rol='cliente',
                          activo=0, cliente_id=None,
                          solicitud_nombre='Empresa Demo',
                          solicitud_telefono='55512345',
                          solicitud_direccion='Santa Clara',
                          solicitud_tipo_cliente='Mypyme')
        usuario.set_password('ClaveSegura123!')
        db.session.add(usuario)
        db.session.commit()
        return usuario.id


def test_registro_crea_solicitud_pendiente_sin_cliente(app, client):
    respuesta = _registrar(client)
    assert respuesta.status_code == 200
    assert 'solicitud recibida' in respuesta.get_data(as_text=True).lower()
    with app.app_context():
        usuario = Usuario.query.filter_by(usuario='empresa_demo').one()
        assert usuario.rol == 'cliente'
        assert usuario.activo == 0
        assert usuario.cliente_id is None
        assert usuario.solicitud_nombre == 'Empresa Demo'
        assert Cliente.query.filter_by(nombre='Empresa Demo').count() == 0
        assert client.post('/login', data={
            'usuario': 'empresa_demo', 'password': 'ClaveSegura123!'
        }).status_code == 200


def test_admin_puede_vincular_solicitud_a_cliente_existente(app, logged_client):
    _crear_solicitud(app)
    with app.app_context():
        cliente = Cliente(nombre='Empresa ya registrada', tipo_cliente='Mypyme', activo=1)
        db.session.add(cliente)
        db.session.commit()
        cliente_id = cliente.id
        usuario = Usuario.query.filter_by(usuario='empresa_demo').one()
        usuario_id = usuario.id
    respuesta = logged_client.post(f'/usuarios/solicitudes/{usuario_id}/aprobar',
                                   data={'cliente_id': str(cliente_id)}, follow_redirects=True)
    assert respuesta.status_code == 200
    with app.app_context():
        usuario = db.session.get(Usuario, usuario_id)
        assert usuario.activo == 1
        assert usuario.cliente_id == cliente_id
        assert usuario.solicitud_nombre is None
        assert Cliente.query.count() == 1


def test_admin_puede_crear_ficha_y_aprobar(app, logged_client):
    _crear_solicitud(app)
    with app.app_context():
        usuario_id = Usuario.query.filter_by(usuario='empresa_demo').one().id
    respuesta = logged_client.post(f'/usuarios/solicitudes/{usuario_id}/aprobar',
                                   data={'crear_nuevo': '1'}, follow_redirects=True)
    assert respuesta.status_code == 200
    with app.app_context():
        usuario = db.session.get(Usuario, usuario_id)
        cliente = db.session.get(Cliente, usuario.cliente_id)
        assert usuario.activo == 1
        assert cliente.nombre == 'Empresa Demo'
        assert cliente.telefono == '55512345'
        assert cliente.tipo_cliente == 'Mypyme'


def test_portal_lista_solo_ordenes_de_cliente_vinculado(app, client, base_data):
    with app.app_context():
        cliente = db.session.get(Cliente, base_data['cliente_id'])
        usuario = Usuario(nombre='Portal Uno', usuario='portal_uno', rol='cliente',
                          activo=1, cliente_id=cliente.id)
        usuario.set_password('ClaveSegura123!')
        otro = Cliente(nombre='Otro cliente', tipo_cliente='Persona natural', activo=1)
        db.session.add_all([usuario, otro])
        db.session.flush()
        otra_orden = Orden(numero_orden='OT-26-9999', cliente_id=otro.id,
                           problema_reportado='No mostrar', estado='Recibido',
                           fecha_entrada=date.today())
        db.session.add(otra_orden)
        db.session.commit()
        otra_orden_id = otra_orden.id
    client.post('/login', data={'usuario': 'portal_uno', 'password': 'ClaveSegura123!'})
    panel = client.get('/')
    assert panel.status_code == 200
    html_panel = panel.get_data(as_text=True)
    assert 'Equipos y órdenes' in html_panel
    assert 'client-dashboard' in html_panel
    assert 'Portal de cliente' in html_panel
    assert 'Ver mis equipos' in html_panel
    assert 'OT-26-9999' not in html_panel
    respuesta = client.get('/ordenes/mis-ordenes')
    assert respuesta.status_code == 200
    contenido = respuesta.get_data(as_text=True)
    assert 'OT-26-0001' in contenido
    assert 'OT-26-9999' not in contenido
    assert client.get(f'/ordenes/mis-ordenes/{otra_orden_id}').status_code == 404


def test_portal_detalle_no_expone_notas_internas_ni_costos(app, client, base_data):
    with app.app_context():
        cliente_id = base_data['cliente_id']
        orden = db.session.get(Orden, base_data['orden_id'])
        orden.notas_internas = 'SECRETO INTERNO DEL TALLER'
        orden.diagnostico = 'DIAGNOSTICO TECNICO INTERNO'
        orden.costo_total = 99999
        orden.notas_cliente = 'Estamos revisando el equipo.'
        usuario = Usuario(nombre='Portal Uno', usuario='portal_uno', rol='cliente',
                          activo=1, cliente_id=cliente_id)
        usuario.set_password('ClaveSegura123!')
        db.session.add(usuario)
        db.session.commit()
        orden_id = orden.id
    client.post('/login', data={'usuario': 'portal_uno', 'password': 'ClaveSegura123!'})
    respuesta = client.get(f'/ordenes/mis-ordenes/{orden_id}')
    assert respuesta.status_code == 200
    contenido = respuesta.get_data(as_text=True)
    assert 'Estamos revisando el equipo.' in contenido
    assert 'SECRETO INTERNO DEL TALLER' not in contenido
    assert 'DIAGNOSTICO TECNICO INTERNO' not in contenido
    assert '99999' not in contenido


def test_solicitudes_admin_solo_visible_para_administrador(client, logged_client):
    assert logged_client.get('/usuarios/solicitudes').status_code == 200
    logged_client.post('/logout')
    assert client.get('/usuarios/solicitudes').status_code == 302


def test_fotos_del_portal_son_privadas_y_aisladas(app, client, base_data, tmp_path):
    from models import OrdenFoto
    app.config['FOTOS_UPLOAD_DIR'] = str(tmp_path)
    with app.app_context():
        cliente = db.session.get(Cliente, base_data['cliente_id'])
        usuario = Usuario(nombre='Portal Uno', usuario='portal_uno', rol='cliente',
                          activo=1, cliente_id=cliente.id)
        usuario.set_password('ClaveSegura123!')
        db.session.add(usuario)
        db.session.flush()
        ruta = tmp_path / 'ordenes' / str(base_data['orden_id']) / 'recepcion_demo.png'
        ruta.parent.mkdir(parents=True)
        ruta.write_bytes(b'contenido-foto-prueba')
        foto = OrdenFoto(orden_id=base_data['orden_id'], tipo='recepcion',
                         nombre_archivo=f'uploads/ordenes/{base_data["orden_id"]}/recepcion_demo.png')
        db.session.add(foto)
        db.session.commit()
        foto_id = foto.id
    client.post('/login', data={'usuario': 'portal_uno', 'password': 'ClaveSegura123!'})
    propia = client.get(f'/ordenes/foto/{foto_id}')
    assert propia.status_code == 200
    assert propia.data == b'contenido-foto-prueba'

    # Otra cuenta no puede abrir el mismo archivo, aunque conozca su ID.
    client.post('/logout')
    with app.app_context():
        otro = Cliente(nombre='Cliente ajeno', tipo_cliente='Mypyme', activo=1)
        db.session.add(otro)
        db.session.flush()
        usuario_ajeno = Usuario(nombre='Portal Ajeno', usuario='portal_ajeno', rol='cliente',
                                activo=1, cliente_id=otro.id)
        usuario_ajeno.set_password('ClaveSegura123!')
        db.session.add(usuario_ajeno)
        db.session.commit()
    client.post('/login', data={'usuario': 'portal_ajeno', 'password': 'ClaveSegura123!'})
    assert client.get(f'/ordenes/foto/{foto_id}').status_code == 404
