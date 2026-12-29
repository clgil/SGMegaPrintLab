"""Regresiones de presentación móvil para inventario, clientes y técnicos."""


def test_inventario_ofrece_tarjetas_moviles_y_tabla_escritorio(
        logged_client, base_data):
    respuesta = logged_client.get('/inventario/')
    assert respuesta.status_code == 200
    html = respuesta.get_data(as_text=True)
    assert 'inventory-mobile-list' in html
    assert 'inventory-mobile-card' in html
    assert 'd-none d-md-block' in html
    assert 'Toner' in html


def test_clientes_ofrece_tarjetas_moviles_y_tabla_escritorio(
        logged_client, base_data):
    respuesta = logged_client.get('/clientes/')
    assert respuesta.status_code == 200
    html = respuesta.get_data(as_text=True)
    assert 'clients-mobile-list' in html
    assert 'clients-mobile-card' in html
    assert 'Cliente Uno' in html
    assert 'd-none d-md-block' in html


def test_tecnicos_ofrece_tarjetas_moviles_y_tabla_escritorio(
        logged_client, base_data):
    respuesta = logged_client.get('/tecnicos/')
    assert respuesta.status_code == 200
    html = respuesta.get_data(as_text=True)
    assert 'technicians-mobile-list' in html
    assert 'technicians-mobile-card' in html
    assert 'Tecnico Uno' in html
    assert 'd-none d-md-block' in html
