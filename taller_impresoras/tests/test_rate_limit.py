"""Pruebas del limitador de login persistente."""
from services.rate_limit_service import MAX_INTENTOS


def test_bloquea_tras_cinco_fallos(client, admin):
    for _ in range(MAX_INTENTOS):
        respuesta = client.post(
            '/login', data={'usuario': 'admin', 'password': 'incorrecta'})
        assert respuesta.status_code == 200

    # Aunque la contraseña sea correcta, la clave IP+usuario está bloqueada.
    respuesta = client.post(
        '/login', data={'usuario': 'admin', 'password': 'Admin1234'})
    assert respuesta.status_code == 429


def test_login_correcto_limpia_los_fallos(client, app, admin):
    for _ in range(2):
        client.post('/login', data={'usuario': 'admin', 'password': 'mala'})

    respuesta = client.post(
        '/login', data={'usuario': 'admin', 'password': 'Admin1234'})
    assert respuesta.status_code == 302

    from models import IntentoLogin
    from services.extensions import db
    with app.app_context():
        assert IntentoLogin.query.filter_by(clave='127.0.0.1|admin').count() == 0


def test_x_forwarded_for_no_permite_saltarse_el_limite(client, admin):
    """Sin TRUST_PROXY, rotar X-Forwarded-For no debe crear claves nuevas."""
    for i in range(MAX_INTENTOS):
        client.post('/login',
                    data={'usuario': 'admin', 'password': 'mala'},
                    headers={'X-Forwarded-For': '10.0.0.%d' % i})
    respuesta = client.post('/login',
                            data={'usuario': 'admin', 'password': 'Admin1234'},
                            headers={'X-Forwarded-For': '10.9.9.9'})
    assert respuesta.status_code == 429
