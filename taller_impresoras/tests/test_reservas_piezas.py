"""Solicitudes y reservas: el stock solo se descuenta al confirmar consumo."""


def _post_solicitud(client, orden_id, pieza_id, cantidad='2'):
    return client.post(f'/ordenes/{orden_id}/piezas/solicitar', data={
        'pieza_id': str(pieza_id), 'cantidad': cantidad,
        'observacion': 'Prueba de reserva',
    })


def test_reservar_no_descuenta_stock_y_reduce_disponibilidad(
        logged_client, app, base_data):
    from models import Pieza, ReservaPieza, MovimientoInventario
    from services.reservas_service import disponibilidad_pieza
    from services.extensions import db

    respuesta = _post_solicitud(logged_client, base_data['orden_id'], base_data['pieza_id'], '3')
    assert respuesta.status_code == 302
    with app.app_context():
        pieza = db.session.get(Pieza, base_data['pieza_id'])
        reserva = ReservaPieza.query.one()
        stock = disponibilidad_pieza(pieza)
        assert reserva.estado == 'reservada'
        assert pieza.cantidad == 10
        assert stock == {'fisico': 10.0, 'reservado': 3.0, 'disponible': 7.0}
        assert MovimientoInventario.query.count() == 0


def test_sin_stock_suficiente_crea_solicitud_pendiente_sin_reservar(
        logged_client, app, base_data):
    from models import Pieza, ReservaPieza
    from services.reservas_service import disponibilidad_pieza
    from services.extensions import db

    _post_solicitud(logged_client, base_data['orden_id'], base_data['pieza_id'], '12')
    with app.app_context():
        pieza = db.session.get(Pieza, base_data['pieza_id'])
        reserva = ReservaPieza.query.one()
        assert reserva.estado == 'solicitada'
        assert pieza.cantidad == 10
        assert disponibilidad_pieza(pieza)['reservado'] == 0


def test_solicitud_pendiente_puede_reservarse_al_llegar_stock(
        logged_client, app, base_data):
    from models import Pieza, ReservaPieza
    from services.inventario_service import registrar_entrada
    from services.extensions import db

    _post_solicitud(logged_client, base_data['orden_id'], base_data['pieza_id'], '12')
    with app.app_context():
        pieza = db.session.get(Pieza, base_data['pieza_id'])
        registrar_entrada(pieza, 5, 'Reposición para prueba')
        db.session.commit()
        reserva_id = ReservaPieza.query.one().id
    respuesta = logged_client.post(f'/ordenes/reservas-piezas/{reserva_id}/reservar')
    assert respuesta.status_code == 302
    with app.app_context():
        assert db.session.get(ReservaPieza, reserva_id).estado == 'reservada'
        assert db.session.get(Pieza, base_data['pieza_id']).cantidad == 15


def test_consumir_reserva_descuenta_stock_y_agrega_pieza_a_orden(
        logged_client, app, base_data):
    from models import Pieza, ReservaPieza, OrdenPieza, MovimientoInventario, Orden
    from services.extensions import db

    _post_solicitud(logged_client, base_data['orden_id'], base_data['pieza_id'], '2')
    with app.app_context():
        reserva_id = ReservaPieza.query.one().id
    respuesta = logged_client.post(f'/ordenes/reservas-piezas/{reserva_id}/consumir')
    assert respuesta.status_code == 302
    with app.app_context():
        reserva = db.session.get(ReservaPieza, reserva_id)
        pieza = db.session.get(Pieza, base_data['pieza_id'])
        orden = db.session.get(Orden, base_data['orden_id'])
        linea = OrdenPieza.query.filter_by(orden_id=orden.id, pieza_id=pieza.id).one()
        movimiento = MovimientoInventario.query.filter_by(orden_id=orden.id).one()
        assert reserva.estado == 'consumida'
        assert reserva.consumido_en is not None
        assert pieza.cantidad == 8
        assert linea.cantidad == 2
        assert linea.precio_unitario == 10
        assert movimiento.tipo == 'salida'
        assert movimiento.cantidad == 2
        assert orden.costo_total == 20


def test_liberar_reserva_devuelve_disponibilidad_sin_movimiento(
        logged_client, app, base_data):
    from models import Pieza, ReservaPieza, MovimientoInventario
    from services.reservas_service import disponibilidad_pieza
    from services.extensions import db

    _post_solicitud(logged_client, base_data['orden_id'], base_data['pieza_id'], '4')
    with app.app_context():
        reserva_id = ReservaPieza.query.one().id
    logged_client.post(f'/ordenes/reservas-piezas/{reserva_id}/liberar')
    with app.app_context():
        pieza = db.session.get(Pieza, base_data['pieza_id'])
        reserva = db.session.get(ReservaPieza, reserva_id)
        assert reserva.estado == 'liberada'
        assert pieza.cantidad == 10
        assert disponibilidad_pieza(pieza)['disponible'] == 10
        assert MovimientoInventario.query.count() == 0


def test_no_se_puede_consumir_dos_veces_una_reserva(
        logged_client, app, base_data):
    from models import ReservaPieza, Pieza, MovimientoInventario
    from services.extensions import db

    _post_solicitud(logged_client, base_data['orden_id'], base_data['pieza_id'], '1')
    with app.app_context():
        reserva_id = ReservaPieza.query.one().id
    logged_client.post(f'/ordenes/reservas-piezas/{reserva_id}/consumir')
    logged_client.post(f'/ordenes/reservas-piezas/{reserva_id}/consumir')
    with app.app_context():
        assert db.session.get(ReservaPieza, reserva_id).estado == 'consumida'
        assert db.session.get(Pieza, base_data['pieza_id']).cantidad == 9
        assert MovimientoInventario.query.count() == 1


def test_api_piezas_informa_stock_fisico_reservado_y_disponible(
        logged_client, app, base_data):
    _post_solicitud(logged_client, base_data['orden_id'], base_data['pieza_id'], '3')
    respuesta = logged_client.get('/inventario/api/piezas?q=Toner')
    item = respuesta.get_json()[0]
    assert item['stock'] == 10
    assert item['reservado'] == 3
    assert item['disponible'] == 7


def test_pantalla_orden_muestra_reservas_y_stock_disponible(
        logged_client, app, base_data):
    _post_solicitud(logged_client, base_data['orden_id'], base_data['pieza_id'], '2')
    respuesta = logged_client.get(f"/ordenes/ver/{base_data['orden_id']}")
    html = respuesta.get_data(as_text=True)
    assert respuesta.status_code == 200
    assert 'Piezas solicitadas y reservadas' in html
    assert 'Confirmar uso' in html
    assert 'Disponible 8' in html


def test_cancelar_orden_libera_reservas_automaticamente(
        logged_client, app, base_data):
    from models import Orden, ReservaPieza, Pieza
    from services.reservas_service import disponibilidad_pieza
    from services.extensions import db

    _post_solicitud(logged_client, base_data['orden_id'], base_data['pieza_id'], '4')
    with app.app_context():
        orden = db.session.get(Orden, base_data['orden_id'])
        orden.estado = 'En diagnostico'
        db.session.commit()
        reserva_id = ReservaPieza.query.one().id
    respuesta = logged_client.post(f"/ordenes/editar/{base_data['orden_id']}", data={
        'cliente_id': str(base_data['cliente_id']),
        'estado': 'Cancelado', 'problema_reportado': 'No imprime',
        'diagnostico': 'Trabajo cancelado por el cliente.',
        'mano_obra_costo': '0', 'piezas_usadas': '[]',
    })
    assert respuesta.status_code == 302
    with app.app_context():
        reserva = db.session.get(ReservaPieza, reserva_id)
        pieza = db.session.get(Pieza, base_data['pieza_id'])
        assert reserva.estado == 'liberada'
        assert 'Orden cancelada' in reserva.observacion
        assert disponibilidad_pieza(pieza)['disponible'] == 10


def test_no_permite_bajar_stock_fisico_por_debajo_de_reservado(
        logged_client, app, base_data):
    from models import Pieza
    from services.extensions import db

    _post_solicitud(logged_client, base_data['orden_id'], base_data['pieza_id'], '8')
    respuesta = logged_client.post(f"/inventario/editar/{base_data['pieza_id']}", data={
        'nombre': 'Toner', 'cantidad': '5', 'cantidad_minima': '1',
        'precio_costo': '5', 'precio_venta': '10', 'unidad': 'unidad',
    }, follow_redirects=True)
    assert 'no puedes fijar el stock físico' in respuesta.get_data(as_text=True).lower()
    with app.app_context():
        assert db.session.get(Pieza, base_data['pieza_id']).cantidad == 10
