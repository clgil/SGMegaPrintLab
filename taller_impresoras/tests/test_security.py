"""Pruebas de cabeceras de seguridad, caché y validación de subidas."""
import io

from utils.uploads import validar_imagen


def test_csp_y_no_store_en_html(logged_client):
    respuesta = logged_client.get('/')
    assert respuesta.status_code == 200
    csp = respuesta.headers.get('Content-Security-Policy', '')
    assert "default-src 'self'" in csp
    assert "object-src 'none'" in csp
    assert "frame-ancestors 'none'" in csp
    cache = respuesta.headers.get('Cache-Control', '')
    assert 'no-store' in cache


def test_estaticos_conservan_cache(logged_client):
    respuesta = logged_client.get('/static/css/custom.css')
    assert respuesta.status_code == 200
    assert 'no-store' not in respuesta.headers.get('Cache-Control', '')


def test_validar_png_real():
    contenido = io.BytesIO(b'\x89PNG\r\n\x1a\n' + b'\x00' * 32)
    valido, extension, _ = validar_imagen(contenido, 'logo.png')
    assert valido and extension == 'png'


def test_rechaza_html_disfrazado_de_png():
    contenido = io.BytesIO(b'<html><script>alert(1)</script></html>')
    valido, _, mensaje = validar_imagen(contenido, 'logo.png')
    assert not valido
    assert 'no corresponde' in mensaje


def test_rechaza_svg():
    contenido = io.BytesIO(b'<svg xmlns="http://www.w3.org/2000/svg"></svg>')
    valido, _, _ = validar_imagen(contenido, 'logo.svg')
    assert not valido


def test_acepta_webp():
    contenido = io.BytesIO(b'RIFF' + b'\x00' * 4 + b'WEBP' + b'\x00' * 16)
    valido, extension, _ = validar_imagen(contenido, 'logo.webp')
    assert valido and extension == 'webp'


def test_login_real_con_token_csrf(app, client, admin):
    """El flujo real (CSRF activo) debe aceptar el token de la plantilla."""
    import re
    app.config['WTF_CSRF_ENABLED'] = True
    try:
        pagina = client.get('/login')
        match = re.search(rb'name="csrf_token" value="([^"]+)"', pagina.data)
        assert match is not None, 'login.html no incluye csrf_token'
        respuesta = client.post('/login', data={
            'usuario': 'admin',
            'password': 'Admin1234',
            'csrf_token': match.group(1).decode(),
        })
        assert respuesta.status_code == 302
    finally:
        app.config['WTF_CSRF_ENABLED'] = False
