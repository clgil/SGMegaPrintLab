"""Pruebas del servicio transaccional de inventario y su integración."""
from datetime import date


def _editar_orden(client, orden_id, cliente_id, **overrides):
    datos = {
        'cliente_id': cliente_id,
        'problema_reportado': 'No imprime',
        'estado': 'Recibido',
        'mano_obra_costo': '0',
        'piezas_usadas': '[]',
    }
    datos.update(overrides)
    return client.post('/ordenes/editar/%s' % orden_id, data=datos)


def test_entrada_registra_movimiento(logged_client, app, base_data):
    pid = base_data['pieza_id']
    respuesta = logged_client.post('/inventario/entrada/%s' % pid, data={
        'cantidad': '3', 'costo_unitario': '6',
        'proveedor': 'Proveedor X', 'concepto': 'Compra',
    })
    assert respuesta.status_code == 302

    from models import MovimientoInventario, Pieza
    from services.extensions import db
    with app.app_context():
        pieza = db.session.get(Pieza, pid)
        assert pieza.cantidad == 13
        assert pieza.precio_costo == 6
        mov = (MovimientoInventario.query
               .filter_by(pieza_id=pid, tipo='entrada')
               .order_by(MovimientoInventario.id.desc()).first())
        assert mov is not None
        assert mov.cantidad == 3
        assert 'Proveedor X' in mov.concepto


def test_editar_cantidad_genera_ajuste(logged_client, app, base_data):
    pid = base_data['pieza_id']
    respuesta = logged_client.post('/inventario/editar/%s' % pid, data={
        'nombre': 'Toner', 'cantidad': '7', 'cantidad_minima': '1',
        'precio_costo': '5', 'precio_venta': '10', 'unidad': 'unidad',
    })
    assert respuesta.status_code == 302

    from models import MovimientoInventario, Pieza
    from services.extensions import db
    with app.app_context():
        assert db.session.get(Pieza, pid).cantidad == 7
        mov = (MovimientoInventario.query
               .filter_by(pieza_id=pid, tipo='salida')
               .order_by(MovimientoInventario.id.desc()).first())
        assert mov is not None
        assert mov.cantidad == 3  # 10 -> 7
        assert 'Ajuste' in mov.concepto


def test_no_permite_cantidad_negativa(logged_client, app, base_data):
    pid = base_data['pieza_id']
    logged_client.post('/inventario/editar/%s' % pid, data={
        'nombre': 'Toner', 'cantidad': '-5', 'cantidad_minima': '1',
        'precio_costo': '5', 'precio_venta': '10', 'unidad': 'unidad',
    })
    from models import Pieza
    from services.extensions import db
    with app.app_context():
        assert db.session.get(Pieza, pid).cantidad == 10


def test_pieza_nueva_registra_stock_inicial(logged_client, app):
    respuesta = logged_client.post('/inventario/nuevo', data={
        'nombre': 'Rodillo', 'cantidad': '4', 'cantidad_minima': '1',
        'precio_costo': '2', 'precio_venta': '5', 'unidad': 'unidad',
    })
    assert respuesta.status_code == 302

    from models import MovimientoInventario, Pieza
    from services.extensions import db
    with app.app_context():
        pieza = Pieza.query.filter_by(nombre='Rodillo').one()
        assert pieza.cantidad == 4
        mov = MovimientoInventario.query.filter_by(pieza_id=pieza.id).one()
        assert mov.tipo == 'entrada'
        assert mov.concepto == 'Stock inicial'


def test_eliminar_orden_con_piezas_no_rompe_fk(logged_client, app, base_data):
    cid = base_data['cliente_id']
    pid = base_data['pieza_id']

    # Crear una orden nueva (estado Recibido).
    logged_client.post('/ordenes/nuevo', data={
        'cliente_id': cid, 'problema_reportado': 'Atasco de papel',
    })
    from models import MovimientoInventario, Orden, Pieza
    from services.extensions import db
    with app.app_context():
        orden = Orden.query.filter_by(cliente_id=cid).order_by(
            Orden.id.desc()).first()
        oid = orden.id

    # Añadir piezas sin cambiar de estado.
    _editar_orden(logged_client, oid, cid,
                  piezas_usadas='[{"id": %s, "cantidad": 2, "precio": 10}]' % pid)
    with app.app_context():
        assert db.session.get(Pieza, pid).cantidad == 8

    # Eliminar: debe devolver stock, borrar la orden y conservar movimientos.
    respuesta = logged_client.post('/ordenes/eliminar/%s' % oid)
    assert respuesta.status_code == 302
    with app.app_context():
        assert db.session.get(Orden, oid) is None
        assert db.session.get(Pieza, pid).cantidad == 10
        restantes = MovimientoInventario.query.filter_by(orden_id=oid).all()
        assert restantes == []
        assert MovimientoInventario.query.filter_by(pieza_id=pid).count() >= 2
