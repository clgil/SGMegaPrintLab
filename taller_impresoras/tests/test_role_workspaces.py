"""Pruebas de aislamiento y flujos cotidianos para técnico y recepción."""
from datetime import date

from models import db, Cliente, Usuario, Orden, Dispositivo


def _crear_usuario(app, *, nombre, usuario, rol, tecnico_id=None):
    with app.app_context():
        cuenta = Usuario(nombre=nombre, usuario=usuario, rol=rol, activo=1,
                         tecnico_id=tecnico_id)
        cuenta.set_password('ClaveSegura123!')
        db.session.add(cuenta)
        db.session.commit()
        return cuenta.id


def test_tecnico_solo_ve_ordenes_asignadas(app, client, base_data):
    with app.app_context():
        tecnico_id = base_data['tecnico_id']
        orden_propia = db.session.get(Orden, base_data['orden_id'])
        orden_propia.tecnico_id = tecnico_id
        cliente_ajeno = Cliente(nombre='Cliente ajeno', tipo_cliente='Persona natural', activo=1)
        db.session.add(cliente_ajeno)
        db.session.flush()
        orden_ajena = Orden(numero_orden='OT-26-9998', cliente_id=cliente_ajeno.id,
                            problema_reportado='No debe aparecer', estado='Recibido',
                            fecha_entrada=date.today())
        db.session.add(orden_ajena)
        db.session.commit()
        orden_ajena_id = orden_ajena.id
    _crear_usuario(app, nombre='Técnico Uno', usuario='tecnico_uno', rol='tecnico',
                   tecnico_id=base_data['tecnico_id'])
    client.post('/login', data={'usuario': 'tecnico_uno', 'password': 'ClaveSegura123!'})
    panel = client.get('/')
    assert panel.status_code == 200
    html_panel = panel.get_data(as_text=True)
    assert 'Mi carga de trabajo' in html_panel
    assert 'technician-dashboard' in html_panel
    assert 'technician-order-main' in html_panel
    assert 'Por diagnosticar' in html_panel
    assert 'OT-26-0001' in html_panel
    listado = client.get('/ordenes/')
    html = listado.get_data(as_text=True)
    assert 'OT-26-0001' in html
    assert 'OT-26-9998' not in html
    assert client.get(f"/ordenes/ver/{orden_ajena_id}").status_code == 404


def test_tecnico_sin_vincular_no_ve_ordenes_globales(app, client, base_data):
    _crear_usuario(app, nombre='Técnico sin ficha', usuario='tecnico_sin_ficha', rol='tecnico')
    client.post('/login', data={'usuario': 'tecnico_sin_ficha', 'password': 'ClaveSegura123!'})
    panel = client.get('/')
    assert panel.status_code == 200
    html = panel.get_data(as_text=True)
    assert 'Cuenta pendiente de vinculación' in html
    assert 'OT-26-0001' not in html


def test_recepcion_tiene_panel_simplificado_y_sin_datos_tecnicos(app, client, base_data):
    with app.app_context():
        orden = db.session.get(Orden, base_data['orden_id'])
        orden.diagnostico = 'DIAGNOSTICO PRIVADO DEL TECNICO'
        orden.notas_internas = 'NOTA INTERNA PRIVADA'
        orden.costo_total = 987654
        db.session.commit()
    _crear_usuario(app, nombre='Recepción', usuario='recepcion', rol='recepcion')
    client.post('/login', data={'usuario': 'recepcion', 'password': 'ClaveSegura123!'})
    assert client.get('/').status_code == 302
    panel = client.get('/recepcion/')
    assert panel.status_code == 200
    html = panel.get_data(as_text=True)
    assert 'Equipos del taller' in html
    assert 'Cliente Uno' in html
    assert 'reception-filter-panel' in html
    assert 'Aplicar' in html
    assert 'Limpiar filtros' not in html
    assert 'DIAGNOSTICO PRIVADO DEL TECNICO' not in html
    assert 'NOTA INTERNA PRIVADA' not in html
    assert '987654' not in html
    assert client.get(f"/ordenes/ver/{base_data['orden_id']}").status_code == 302


def test_recepcion_puede_registrar_entrada_sin_asignar_tecnico(app, client, base_data):
    _crear_usuario(app, nombre='Recepción', usuario='recepcion', rol='recepcion')
    client.post('/login', data={'usuario': 'recepcion', 'password': 'ClaveSegura123!'})
    formulario = client.get('/ordenes/nuevo')
    assert formulario.status_code == 200
    html = formulario.get_data(as_text=True)
    assert 'Fotos de recepción' in html
    assert 'Técnico Asignado' not in html
    respuesta = client.post('/ordenes/nuevo', data={
        'cliente_id': str(base_data['cliente_id']),
        'problema_reportado': 'Impresora no enciende',
        'notas_cliente': 'Se recibe con cable de corriente',
        'tecnico_id': str(base_data['tecnico_id']),  # no debe asignarse desde recepción
    })
    assert respuesta.status_code == 302
    assert respuesta.headers['Location'].endswith('/recepcion/')
    with app.app_context():
        nueva = Orden.query.filter_by(problema_reportado='Impresora no enciende').one()
        assert nueva.estado == 'Recibido'
        assert nueva.tecnico_id is None


def test_recepcion_solo_puede_registrar_entrega_de_orden_lista(app, client, base_data):
    with app.app_context():
        orden = db.session.get(Orden, base_data['orden_id'])
        orden.estado = 'Listo para entregar'
        orden.diagnostico = 'Pruebas completadas.'
        db.session.commit()
    _crear_usuario(app, nombre='Recepción', usuario='recepcion', rol='recepcion')
    client.post('/login', data={'usuario': 'recepcion', 'password': 'ClaveSegura123!'})
    respuesta = client.post(f"/ordenes/{base_data['orden_id']}/accion",
                            data={'estado': 'Entregado', 'confirmacion_entrega': 'on',
                                  'accesorios_devueltos': 'on'}, follow_redirects=True)
    assert respuesta.status_code == 200
    with app.app_context():
        orden = db.session.get(Orden, base_data['orden_id'])
        assert orden.estado == 'Entregado'
        assert orden.fecha_entrega is not None


def test_admin_puede_vincular_cuenta_tecnica_a_su_ficha(logged_client, app, base_data):
    respuesta = logged_client.post('/usuarios/nuevo', data={
        'nombre': 'Técnico Uno', 'usuario': 'tecnico_vinculado',
        'password': 'ClaveSegura123!', 'rol': 'tecnico',
        'tecnico_id': str(base_data['tecnico_id']), 'activo': 'on',
    }, follow_redirects=True)
    assert respuesta.status_code == 200
    with app.app_context():
        cuenta = Usuario.query.filter_by(usuario='tecnico_vinculado').one()
        assert cuenta.tecnico_id == base_data['tecnico_id']
        assert cuenta.rol == 'tecnico'


def test_cuenta_tecnica_muestra_nombre_de_su_ficha_en_alta_de_orden(app, client, base_data):
    _crear_usuario(app, nombre='Técnico Uno', usuario='tecnico_form', rol='tecnico',
                   tecnico_id=base_data['tecnico_id'])
    client.post('/login', data={'usuario': 'tecnico_form', 'password': 'ClaveSegura123!'})
    assert client.get('/ordenes/nuevo').status_code == 302
    assert client.get('/dispositivos/').status_code == 302


def test_recepcion_puede_crear_cliente_sin_acceso_a_edicion(app, client, base_data):
    _crear_usuario(app, nombre='Recepción', usuario='recepcion_cliente', rol='recepcion')
    client.post('/login', data={'usuario': 'recepcion_cliente', 'password': 'ClaveSegura123!'})
    formulario = client.get('/clientes/nuevo')
    assert formulario.status_code == 200
    assert 'Cancelar' in formulario.get_data(as_text=True)
    respuesta = client.post('/clientes/nuevo', data={
        'nombre': 'Nuevo cliente desde recepción',
        'telefono': '55512345',
        'direccion': 'Santa Clara',
        'tipo_cliente': 'Mypyme',
    })
    assert respuesta.status_code == 302
    assert respuesta.headers['Location'].endswith('/recepcion/')
    with app.app_context():
        assert Cliente.query.filter_by(nombre='Nuevo cliente desde recepción').count() == 1
    assert client.get('/clientes/').status_code == 302


def test_tecnico_no_puede_acceder_a_listado_global_de_dispositivos_ni_alta(app, client, base_data):
    _crear_usuario(app, nombre='Técnico Uno', usuario='tecnico_solo_trabajo', rol='tecnico',
                   tecnico_id=base_data['tecnico_id'])
    client.post('/login', data={'usuario': 'tecnico_solo_trabajo', 'password': 'ClaveSegura123!'})
    assert client.get('/dispositivos/').status_code == 302
    assert client.get('/dispositivos/nuevo').status_code == 302
    assert client.get('/ordenes/nuevo').status_code == 302


def test_recepcion_busca_por_serie_y_modelo_y_titulo_no_contiene_script(app, client, base_data):
    with app.app_context():
        dispositivo = Dispositivo(cliente_id=base_data['cliente_id'], marca='Epson',
                                  modelo='L3210 QA', numero_serie='SERIE-TEST-3210',
                                  tipo='Inyección de tinta')
        db.session.add(dispositivo)
        db.session.flush()
        orden = db.session.get(Orden, base_data['orden_id'])
        orden.dispositivo_id = dispositivo.id
        db.session.commit()
    _crear_usuario(app, nombre='Recepción', usuario='recepcion_busqueda', rol='recepcion')
    client.post('/login', data={'usuario': 'recepcion_busqueda', 'password': 'ClaveSegura123!'})
    por_serie = client.get('/recepcion/?busqueda=SERIE-TEST-3210')
    assert por_serie.status_code == 200
    assert 'OT-26-0001' in por_serie.get_data(as_text=True)
    por_modelo = client.get('/recepcion/?busqueda=L3210')
    assert por_modelo.status_code == 200
    html = por_modelo.get_data(as_text=True)
    assert 'L3210 QA' in html
    assert '<title>Recepción · MegaPrint Lab</title>' in html
    assert '<title>Recepción · MegaPrint Lab<script' not in html


def test_recepcion_puede_registrar_dispositivo_y_no_editarlo(app, client, base_data):
    _crear_usuario(app, nombre='Recepción', usuario='recepcion_dispositivo', rol='recepcion')
    client.post('/login', data={'usuario': 'recepcion_dispositivo', 'password': 'ClaveSegura123!'})
    formulario = client.get('/dispositivos/nuevo')
    assert formulario.status_code == 200
    respuesta = client.post('/dispositivos/nuevo', data={
        'cliente_id': str(base_data['cliente_id']), 'marca': 'HP', 'modelo': 'DeskJet QA',
        'numero_serie': 'RECEPCION-QA-001', 'tipo': 'Inyección de tinta',
    })
    assert respuesta.status_code == 302
    assert respuesta.headers['Location'].endswith('/recepcion/')
    with app.app_context():
        assert Dispositivo.query.filter_by(numero_serie='RECEPCION-QA-001').count() == 1
    assert client.get('/dispositivos/editar/1').status_code == 302


def test_tecnico_no_ve_alta_de_orden_ni_clientes_sin_ordenes_asignadas(app, client, base_data):
    with app.app_context():
        tecnico_id = base_data['tecnico_id']
        orden_propia = db.session.get(Orden, base_data['orden_id'])
        orden_propia.tecnico_id = tecnico_id
        cliente_ajeno = Cliente(nombre='Cliente fuera de asignación', tipo_cliente='Persona natural', activo=1)
        db.session.add(cliente_ajeno)
        db.session.flush()
        db.session.add(Orden(numero_orden='OT-26-9987', cliente_id=cliente_ajeno.id,
                             problema_reportado='Orden de otro técnico', estado='Recibido',
                             fecha_entrada=date.today()))
        db.session.commit()
    _crear_usuario(app, nombre='Técnico Uno', usuario='tecnico_ui_limitado', rol='tecnico',
                   tecnico_id=base_data['tecnico_id'])
    client.post('/login', data={'usuario': 'tecnico_ui_limitado', 'password': 'ClaveSegura123!'})
    respuesta = client.get('/ordenes/')
    html = respuesta.get_data(as_text=True)
    assert respuesta.status_code == 200
    assert 'Nueva Orden' not in html
    assert 'Cliente fuera de asignación' not in html
    assert 'Cliente Uno' in html


def test_proveedor_ve_panel_visual_de_inventario_sin_dashboard_administrativo(app, client):
    _crear_usuario(app, nombre='Proveedor Uno', usuario='proveedor_uno', rol='proveedor')
    client.post('/login', data={'usuario': 'proveedor_uno', 'password': 'ClaveSegura123!'})
    respuesta = client.get('/')
    assert respuesta.status_code == 200
    html = respuesta.get_data(as_text=True)
    assert 'provider-dashboard' in html
    assert 'Área de proveedor' in html
    assert 'Ver inventario' in html
    assert 'Panel Financiero' not in html
