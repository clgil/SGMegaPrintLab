"""Pruebas de la máquina de estados de las órdenes."""
from services.orden_estado_service import (estados_permitidos,
                                           transicion_valida)


def _editar(client, orden_id, cliente_id, estado):
    return client.post('/ordenes/editar/%s' % orden_id, data={
        'cliente_id': cliente_id,
        'problema_reportado': 'No imprime',
        'estado': estado,
        'mano_obra_costo': '0',
        'piezas_usadas': '[]',
    })


def test_transiciones_basicas():
    assert transicion_valida('Recibido', 'En diagnostico')
    assert transicion_valida('Recibido', 'En reparacion')      # salto adelante
    assert transicion_valida('En reparacion', 'Esperando piezas')
    assert transicion_valida('Listo para entregar', 'Entregado')
    assert transicion_valida('Recibido', 'Recibido')           # editar sin cambiar

    assert not transicion_valida('Recibido', 'Entregado')
    assert not transicion_valida('Recibido', 'Listo para entregar')
    assert not transicion_valida('Entregado', 'En reparacion')
    assert not transicion_valida('Cancelado', 'Recibido')
    assert not transicion_valida('Recibido', 'HACKEADO')


def test_estados_permitidos_no_incluye_saltos_invalidos():
    permitidos = estados_permitidos('Recibido')
    assert 'En diagnostico' in permitidos
    assert 'En reparacion' in permitidos
    assert 'Entregado' not in permitidos
    assert 'Recibido' in permitidos


def test_salto_invalido_rechazado_en_servidor(logged_client, app, base_data):
    _editar(logged_client, base_data['orden_id'], base_data['cliente_id'],
            'Entregado')
    from models import Orden
    from services.extensions import db
    with app.app_context():
        assert db.session.get(Orden, base_data['orden_id']).estado == 'Recibido'
