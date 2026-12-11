"""Pruebas de accesibilidad y experiencia de usuario."""


def test_login_tiene_salto_de_contenido_y_autocompletado(client):
    html = client.get('/login').get_data(as_text=True)
    assert 'Saltar al contenido principal' in html
    assert 'id="contenido-principal"' in html
    assert 'autocomplete="username"' in html
    assert 'autocomplete="current-password"' in html
    assert 'data-toggle-password="password"' in html
    # Sin URLs `javascript:` (la CSP las bloquea y son mala práctica).
    assert 'javascript:' not in html


def test_error_404_publico_muestra_tarjeta(client):
    respuesta = client.get('/esta-ruta-no-existe')
    assert respuesta.status_code == 404
    html = respuesta.get_data(as_text=True)
    assert 'Página no encontrada' in html
    assert 'Volver Atrás' in html
    assert 'data-history-back' in html
    assert 'javascript:' not in html


def test_error_404_autenticado_no_queda_en_blanco(logged_client):
    respuesta = logged_client.get('/esta-ruta-no-existe')
    assert respuesta.status_code == 404
    html = respuesta.get_data(as_text=True)
    # Antes solo se definía content_no_auth y el usuario con sesión veía
    # una página vacía.
    assert 'Página no encontrada' in html
    assert 'Ir al Inicio' in html


def test_lista_vacia_muestra_accion(logged_client):
    respuesta = logged_client.get('/ordenes/')
    assert respuesta.status_code == 200
    html = respuesta.get_data(as_text=True)
    assert 'Sin órdenes registradas' in html
    assert 'Nueva orden' in html
