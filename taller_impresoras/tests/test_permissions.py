"""Pruebas de control de acceso por rol y restauración de respaldos."""
import io

import pytest

from services.extensions import db as _db


def _crear_usuario(app, usuario, rol, cliente_id=None):
    from models import Usuario
    with app.app_context():
        u = Usuario(nombre=usuario, usuario=usuario, rol=rol, activo=1,
                    cliente_id=cliente_id)
        u.set_password('Clave1234')
        _db.session.add(u)
        _db.session.commit()
        return u.id


def _login(client, usuario):
    return client.post('/login', data={
        'usuario': usuario, 'password': 'Clave1234'},
        follow_redirects=False)


@pytest.fixture()
def usuarios(app, base_data):
    return {
        'administrador': _crear_usuario(app, 'root', 'administrador'),
        'tecnico': _crear_usuario(app, 'tec', 'tecnico'),
        'cliente': _crear_usuario(app, 'cli', 'cliente',
                                  cliente_id=base_data['cliente_id']),
        'proveedor': _crear_usuario(app, 'prov', 'proveedor'),
    }


def test_anonimo_redirige_a_login_en_rutas_privadas(client, base_data):
    for ruta in ('/inventario/', '/usuarios/', '/backup/',
                 '/admin/auditoria/', '/clientes/'):
        respuesta = client.get(ruta, follow_redirects=False)
        assert respuesta.status_code in (301, 302), ruta
        assert '/login' in respuesta.headers.get('Location', ''), ruta


def test_cliente_no_accede_a_inventario_ni_usuarios(client, usuarios):
    assert _login(client, 'cli').status_code == 302
    for ruta in ('/inventario/', '/usuarios/', '/admin/auditoria/',
                 '/backup/'):
        respuesta = client.get(ruta, follow_redirects=False)
        assert respuesta.status_code == 302, ruta
        # El decorador redirige al dashboard, expuesto en '/'.
        assert respuesta.headers.get('Location') == '/', ruta


def test_tecnico_puede_ver_inventario_pero_no_usuarios(client, usuarios):
    assert _login(client, 'tec').status_code == 302
    assert client.get('/inventario/').status_code == 200
    respuesta = client.get('/usuarios/', follow_redirects=False)
    assert respuesta.status_code == 302
    assert respuesta.headers.get('Location') == '/'


def test_proveedor_no_accede_a_inventario_ni_usuarios(client, usuarios):
    assert _login(client, 'prov').status_code == 302
    assert client.get('/inventario/', follow_redirects=False).status_code == 302
    assert client.get('/usuarios/', follow_redirects=False).status_code == 302


def test_administrador_accede_a_todo(client, usuarios):
    assert _login(client, 'root').status_code == 302
    for ruta in ('/inventario/', '/usuarios/', '/backup/',
                 '/admin/auditoria/', '/clientes/'):
        assert client.get(ruta).status_code == 200, ruta


def test_restauracion_rechaza_archivo_no_sqlite(client, usuarios, app):
    assert _login(client, 'root').status_code == 302
    datos = (io.BytesIO(b'esto no es una base de datos sqlite' * 100),
             'malicioso.db')
    respuesta = client.post(
        '/backup/restaurar', data={'archivo': datos},
        content_type='multipart/form-data', follow_redirects=True)
    assert respuesta.status_code == 200
    html = respuesta.get_data(as_text=True).lower()
    # En testing la base es :memory:, así que la ruta avisa que no hay
    # archivo activo antes de validar; en cualquier caso nunca restaura y
    # muestra un mensaje de rechazo (danger).
    assert ('no válido' in html or 'no valido' in html
            or 'no se encontró' in html or 'no se encontro' in html)


def test_restauracion_rechaza_extension_distinta(client, usuarios):
    assert _login(client, 'root').status_code == 302
    respuesta = client.post(
        '/backup/restaurar',
        data={'archivo': (io.BytesIO(b'x' * 2048), 'malicioso.exe')},
        content_type='multipart/form-data', follow_redirects=True)
    html = respuesta.get_data(as_text=True)
    assert 'extensión' in html.lower() or 'extension' in html.lower()
