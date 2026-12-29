"""Regresión: el formulario de edición debe usar las rutas reales de su blueprint."""


def test_formulario_edicion_usa_urls_de_api_generadas_por_flask(logged_client, base_data):
    respuesta = logged_client.get(f"/ordenes/editar/{base_data['orden_id']}")
    assert respuesta.status_code == 200
    html = respuesta.get_data(as_text=True)
    assert '/ordenes/api/dispositivos/0' in html
    assert '/ordenes/api/piezas?q=' in html
    assert '/api/clientes/' not in html
    assert "fetch('/api/piezas" not in html


def test_apis_de_dispositivos_y_piezas_responden(logged_client, base_data):
    dispositivos = logged_client.get(
        f"/ordenes/api/dispositivos/{base_data['cliente_id']}")
    piezas = logged_client.get('/ordenes/api/piezas?q=')
    assert dispositivos.status_code == 200
    assert dispositivos.get_json() == []
    assert piezas.status_code == 200
    assert isinstance(piezas.get_json(), list)
