"""Panel central de solicitudes y reservas de piezas del inventario."""


def _crear_solicitud(client, base_data, cantidad='12'):
    return client.post(
        f"/ordenes/{base_data['orden_id']}/piezas/solicitar",
        data={
            'pieza_id': str(base_data['pieza_id']),
            'cantidad': cantidad,
            'observacion': 'Necesaria para terminar la reparación',
        },
    )


def test_panel_muestra_solicitudes_y_stock_disponible(
        logged_client, app, base_data):
    from models import ReservaPieza
    from services.extensions import db

    _crear_solicitud(logged_client, base_data)
    respuesta = logged_client.get('/inventario/solicitudes')
    html = respuesta.get_data(as_text=True)

    assert respuesta.status_code == 200
    assert 'Solicitudes de piezas' in html
    assert 'OT-26-0001' in html
    assert 'Cliente Uno' in html
    assert 'Necesaria para terminar la reparación' in html
    assert 'Reservar ahora' in html
    with app.app_context():
        assert db.session.query(ReservaPieza).one().estado == 'solicitada'


def test_panel_reserva_solicitud_sin_descontar_stock(
        logged_client, app, base_data):
    from models import Pieza, ReservaPieza, MovimientoInventario
    from services.extensions import db

    _crear_solicitud(logged_client, base_data)
    with app.app_context():
        from services.inventario_service import registrar_entrada
        pieza = db.session.get(Pieza, base_data['pieza_id'])
        registrar_entrada(pieza, 5, 'Reposición para reservar desde el panel')
        db.session.commit()
        reserva_id = db.session.query(ReservaPieza).one().id

    respuesta = logged_client.post(
        f'/inventario/solicitudes/{reserva_id}/reservar',
        follow_redirects=True,
    )
    assert respuesta.status_code == 200

    with app.app_context():
        reserva = db.session.get(ReservaPieza, reserva_id)
        pieza = db.session.get(Pieza, base_data['pieza_id'])
        assert reserva.estado == 'reservada'
        assert pieza.cantidad == 15
        assert MovimientoInventario.query.filter_by(tipo='salida').count() == 0


def test_panel_no_reserva_si_no_hay_stock_suficiente(
        logged_client, app, base_data):
    from models import ReservaPieza, Pieza
    from services.extensions import db

    _crear_solicitud(logged_client, base_data, '12')
    with app.app_context():
        reserva_id = db.session.query(ReservaPieza).one().id

    respuesta = logged_client.post(
        f'/inventario/solicitudes/{reserva_id}/reservar',
        follow_redirects=True,
    )
    assert respuesta.status_code == 200
    assert 'stock insuficiente' in respuesta.get_data(as_text=True).lower()

    with app.app_context():
        assert db.session.get(ReservaPieza, reserva_id).estado == 'solicitada'
        assert db.session.get(Pieza, base_data['pieza_id']).cantidad == 10


def test_panel_se_puede_filtrar_por_estado(
        logged_client, app, base_data):
    from models import ReservaPieza
    from services.extensions import db

    _crear_solicitud(logged_client, base_data)
    with app.app_context():
        reserva = db.session.query(ReservaPieza).one()
        reserva.estado = 'reservada'
        db.session.commit()

    pendientes = logged_client.get('/inventario/solicitudes?estado=solicitada')
    reservadas = logged_client.get('/inventario/solicitudes?estado=reservada')
    assert 'OT-26-0001' not in pendientes.get_data(as_text=True)
    assert 'OT-26-0001' in reservadas.get_data(as_text=True)


def test_panel_no_esta_disponible_si_modulo_reservas_esta_desactivado(
        logged_client, app):
    from models import Configuracion
    from services.extensions import db

    with app.app_context():
        db.session.add(Configuracion(clave='modulo_reservas_piezas', valor='0'))
        db.session.commit()

    assert logged_client.get('/inventario/solicitudes').status_code == 404
    assert logged_client.post('/inventario/solicitudes/1/reservar').status_code == 404


def test_tecnico_no_puede_abrir_panel_global(app, client):
    from models import Usuario
    from services.extensions import db

    with app.app_context():
        tecnico = Usuario(nombre='Técnico', usuario='tecnico_panel',
                          rol='tecnico', activo=1)
        tecnico.set_password('Tecnico1234')
        db.session.add(tecnico)
        db.session.commit()

    client.post('/login', data={
        'usuario': 'tecnico_panel', 'password': 'Tecnico1234',
    })
    respuesta = client.get('/inventario/solicitudes')
    assert respuesta.status_code == 302
    assert respuesta.status_code == 302
