"""Pruebas de la lógica de órdenes: validación, precios y stock."""
import json


def _editar(client, orden_id, **overrides):
    datos = {
        'cliente_id': overrides.get('cliente_id'),
        'problema_reportado': 'No imprime',
        'estado': 'En reparacion',
        'mano_obra_costo': '0',
        'piezas_usadas': '[]',
    }
    datos.update(overrides)
    return client.post('/ordenes/editar/%s' % orden_id, data=datos)


def test_estado_arbitrario_rechazado(logged_client, app, base_data):
    _editar(logged_client, base_data['orden_id'],
            cliente_id=base_data['cliente_id'], estado='HACKEADO')
    from models import Orden
    from services.extensions import db
    with app.app_context():
        assert db.session.get(Orden, base_data['orden_id']).estado == 'Recibido'


def test_precio_se_toma_del_servidor(logged_client, app, base_data):
    piezas = json.dumps([{'id': base_data['pieza_id'], 'cantidad': 2, 'precio': 999}])
    _editar(logged_client, base_data['orden_id'],
            cliente_id=base_data['cliente_id'], piezas_usadas=piezas)
    from models import Orden, Pieza
    from services.extensions import db
    with app.app_context():
        orden = db.session.get(Orden, base_data['orden_id'])
        assert orden.costo_total == 20.0          # 2 * precio_venta (10), no 999
        assert db.session.get(Pieza, base_data['pieza_id']).cantidad == 8


def test_cancelar_devuelve_stock(logged_client, app, base_data):
    piezas = json.dumps([{'id': base_data['pieza_id'], 'cantidad': 2, 'precio': 10}])
    _editar(logged_client, base_data['orden_id'],
            cliente_id=base_data['cliente_id'], piezas_usadas=piezas)
    _editar(logged_client, base_data['orden_id'],
            cliente_id=base_data['cliente_id'], estado='Cancelado',
            mano_obra_costo='50', piezas_usadas=piezas)
    from models import Orden, Pieza
    from services.extensions import db
    with app.app_context():
        assert db.session.get(Pieza, base_data['pieza_id']).cantidad == 10
        orden = db.session.get(Orden, base_data['orden_id'])
        assert orden.estado == 'Cancelado'
        assert len(orden.piezas_usadas) == 0
        assert orden.costo_total == 0.0


def test_json_malformado_no_revienta(logged_client, base_data):
    respuesta = _editar(logged_client, base_data['orden_id'],
                        cliente_id=base_data['cliente_id'],
                        piezas_usadas='{bad json')
    assert respuesta.status_code == 302


def test_id_de_pieza_como_string_es_aceptado(logged_client, app, base_data):
    piezas = json.dumps([{'id': str(base_data['pieza_id']), 'cantidad': 1, 'precio': 10}])
    respuesta = _editar(logged_client, base_data['orden_id'],
                        cliente_id=base_data['cliente_id'],
                        piezas_usadas=piezas)
    assert respuesta.status_code == 302
    from models import Pieza
    from services.extensions import db
    with app.app_context():
        assert db.session.get(Pieza, base_data['pieza_id']).cantidad == 9
