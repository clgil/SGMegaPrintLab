"""Regresiones de presentación adaptable del listado de órdenes."""


def test_listado_ordenes_incluye_vista_movil_y_tabla_escritorio(
        logged_client, base_data):
    respuesta = logged_client.get('/ordenes/')
    assert respuesta.status_code == 200
    html = respuesta.get_data(as_text=True)
    assert 'orders-mobile-list' in html
    assert 'order-mobile-card' in html
    assert 'd-none d-md-block' in html
    assert 'Órdenes de Reparación' in html
