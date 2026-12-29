"""Pruebas del inventario de equipos y registro múltiple del portal cliente."""

from models import db, Cliente, Dispositivo, Usuario, Orden


def _crear_cuenta_cliente(app, cliente_id, usuario='portal_mipyme'):
    with app.app_context():
        cuenta = Usuario(
            nombre='Portal Mipyme', usuario=usuario, rol='cliente',
            activo=1, cliente_id=cliente_id,
        )
        cuenta.set_password('ClaveSegura123!')
        db.session.add(cuenta)
        db.session.commit()
        return cuenta.id


def _login(client, usuario='portal_mipyme'):
    return client.post('/login', data={
        'usuario': usuario, 'password': 'ClaveSegura123!'
    }, follow_redirects=True)


def _equipo(tipo, marca, modelo='', serie='', problema='', nota=''):
    return {
        'tipo[]': tipo,
        'marca[]': marca,
        'modelo[]': modelo,
        'numero_serie[]': serie,
        'problema_frecuente[]': problema,
        'observaciones[]': nota,
    }


def test_portal_cliente_puede_registrar_varios_equipos_sin_crear_ordenes(
    app, client, base_data
):
    cliente_id = base_data['cliente_id']
    _crear_cuenta_cliente(app, cliente_id)
    _login(client)

    antes = client.get('/ordenes/mis-equipos')
    assert antes.status_code == 200
    assert 'Registrar equipos' in antes.get_data(as_text=True)

    respuesta = client.post('/ordenes/mis-equipos/registrar', data={
        'tipo[]': ['Inyección de tinta', 'Láser'],
        'marca[]': ['Epson', 'HP'],
        'modelo[]': ['L3250', 'LaserJet Pro M404'],
        'numero_serie[]': ['EPSON-MP-001', 'HP-MP-002'],
        'problema_frecuente[]': ['Atasco de papel', 'No enciende'],
        'observaciones[]': ['Contabilidad', 'Dirección'],
    }, follow_redirects=True)

    assert respuesta.status_code == 200
    assert 'Se registraron 2 equipo(s)' in respuesta.get_data(as_text=True)
    with app.app_context():
        equipos = Dispositivo.query.filter_by(cliente_id=cliente_id).order_by(
            Dispositivo.marca
        ).all()
        assert len(equipos) == 2
        assert equipos[0].marca == 'Epson'
        assert equipos[0].numero_serie == 'EPSON-MP-001'
        assert equipos[1].marca == 'HP'
        # El alta del inventario no debe crear órdenes de servicio.
        assert Orden.query.count() == 1


def test_portal_cliente_no_puede_registrar_serie_duplicada_en_lote(
    app, client, base_data
):
    _crear_cuenta_cliente(app, base_data['cliente_id'])
    _login(client)
    respuesta = client.post('/ordenes/mis-equipos/registrar', data={
        'tipo[]': ['Inyección de tinta', 'Láser'],
        'marca[]': ['Epson', 'HP'],
        'modelo[]': ['L3250', 'M404'],
        'numero_serie[]': ['SERIE-REPETIDA', 'serie-repetida'],
    })

    assert respuesta.status_code == 400
    assert 'repetido' in respuesta.get_data(as_text=True).lower()
    with app.app_context():
        assert Dispositivo.query.filter_by(
            cliente_id=base_data['cliente_id']
        ).count() == 0


def test_portal_cliente_no_puede_reutilizar_serie_existente(
    app, client, base_data
):
    with app.app_context():
        existente = Dispositivo(
            cliente_id=base_data['cliente_id'], tipo='Láser',
            marca='Brother', modelo='HL-L2350', numero_serie='SERIE-OCUPADA',
        )
        db.session.add(existente)
        db.session.commit()
    _crear_cuenta_cliente(app, base_data['cliente_id'])
    _login(client)

    respuesta = client.post('/ordenes/mis-equipos/registrar', data={
        'tipo[]': ['Láser'],
        'marca[]': ['HP'],
        'modelo[]': ['M404'],
        'numero_serie[]': ['serie-ocupada'],
    })

    assert respuesta.status_code == 400
    assert 'ya está registrado' in respuesta.get_data(as_text=True)
    with app.app_context():
        assert Dispositivo.query.filter_by(marca='HP').count() == 0


def test_portal_cliente_solo_ve_equipos_de_su_ficha(app, client, base_data):
    with app.app_context():
        otro = Cliente(nombre='Empresa ajena', tipo_cliente='Mypyme', activo=1)
        db.session.add(otro)
        db.session.flush()
        db.session.add(Dispositivo(
            cliente_id=otro.id, tipo='Láser', marca='NO MOSTRAR',
            modelo='Modelo privado', numero_serie='PRIVADO-001',
        ))
        db.session.commit()
        otro_id = otro.id
    _crear_cuenta_cliente(app, base_data['cliente_id'])
    _login(client)

    respuesta = client.get('/ordenes/mis-equipos')
    contenido = respuesta.get_data(as_text=True)
    assert respuesta.status_code == 200
    assert 'NO MOSTRAR' not in contenido
    assert 'PRIVADO-001' not in contenido
    assert client.post('/ordenes/mis-equipos/registrar', data={
        'tipo[]': ['Láser'], 'marca[]': ['Propia'],
        'numero_serie[]': ['PROPIA-001'],
        'cliente_id': str(otro_id),
    }).status_code == 302
    with app.app_context():
        assert Dispositivo.query.filter_by(
            cliente_id=otro_id, marca='Propia'
        ).count() == 0
        assert Dispositivo.query.filter_by(
            cliente_id=base_data['cliente_id'], marca='Propia'
        ).count() == 1


def test_portal_cliente_rechaza_tipo_invalido_y_lote_mayor_a_20(
    app, client, base_data
):
    _crear_cuenta_cliente(app, base_data['cliente_id'])
    _login(client)

    invalido = client.post('/ordenes/mis-equipos/registrar', data={
        'tipo[]': ['Impresora inventada'], 'marca[]': ['Marca'],
    })
    assert invalido.status_code == 400

    demasiados = client.post('/ordenes/mis-equipos/registrar', data={
        'tipo[]': ['Láser'] * 21,
        'marca[]': [f'Marca {i}' for i in range(21)],
    })
    assert demasiados.status_code == 400
    with app.app_context():
        assert Dispositivo.query.count() == 0


def test_portal_cliente_sin_ficha_vinculada_no_accede(client, app):
    with app.app_context():
        cuenta = Usuario(
            nombre='Sin ficha', usuario='portal_sin_ficha',
            rol='cliente', activo=1, cliente_id=None,
        )
        cuenta.set_password('ClaveSegura123!')
        db.session.add(cuenta)
        db.session.commit()
    _login(client, 'portal_sin_ficha')
    assert client.get('/ordenes/mis-equipos').status_code == 403
    assert client.get('/ordenes/mis-equipos/registrar').status_code == 403


def test_formulario_lote_muestra_campos_accesibles_y_limite(app, client, base_data):
    _crear_cuenta_cliente(app, base_data['cliente_id'])
    _login(client)
    respuesta = client.get('/ordenes/mis-equipos/registrar')
    html = respuesta.get_data(as_text=True)
    assert respuesta.status_code == 200
    assert 'Hasta 20 por operación' in html
    assert 'name="tipo[]"' in html
    assert 'name="marca[]"' in html
    assert 'name="numero_serie[]"' in html
    assert 'id="agregarEquipo"' in html
    assert 'aria-live="polite"' in html
    assert 'prefers-reduced-motion: reduce' in html
