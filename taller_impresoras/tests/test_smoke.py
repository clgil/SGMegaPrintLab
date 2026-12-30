"""Pruebas de humo y de los fallos corregidos en la Fase 1."""


def test_login_y_dashboard(logged_client):
    respuesta = logged_client.get('/')
    assert respuesta.status_code == 200
    html = respuesta.get_data(as_text=True)
    assert 'admin-dashboard' in html
    assert 'Administración · MegaPrint Lab' in html
    assert 'Nueva orden' in html


def test_plantillas_antes_inexistentes(logged_client):
    for url in ('/inventario/categorias', '/ordenes/estadisticas', '/backup/listar'):
        assert logged_client.get(url).status_code == 200, url


def test_dashboard_fecha_personalizada_invalida(logged_client):
    respuesta = logged_client.get(
        '/?periodo=personalizado&fecha_inicio=xx&fecha_fin=yy')
    assert respuesta.status_code == 200


def test_csv_sin_fechas_no_revienta(logged_client):
    respuesta = logged_client.get('/reportes/exportar_csv/ingresos')
    assert respuesta.status_code == 302
    assert '/reportes/ingresos' in respuesta.headers.get('Location', '')


def test_helpers_fecha_mes():
    from utils.helpers import obtener_primer_y_ultimo_dia_mes
    primero, ultimo = obtener_primer_y_ultimo_dia_mes()
    assert primero.day == 1
    assert ultimo.day >= 28


def test_login_bloquea_open_redirect(client, admin):
    respuesta = client.post(
        '/login?next=https://evil.example/',
        data={'usuario': 'admin', 'password': 'Admin1234'})
    assert respuesta.status_code == 302
    assert respuesta.headers.get('Location') in ('/', 'http://localhost/')


def test_csrf_activo_rechaza_post_sin_token(app, client, admin):
    app.config['WTF_CSRF_ENABLED'] = True
    try:
        respuesta = client.post(
            '/login', data={'usuario': 'admin', 'password': 'Admin1234'})
        assert respuesta.status_code == 400
    finally:
        app.config['WTF_CSRF_ENABLED'] = False


def test_comando_fix_dates(app):
    runner = app.test_cli_runner()
    resultado = runner.invoke(args=['fix-dates', '--dry-run'])
    assert resultado.exit_code == 0, resultado.output


def test_backup_index_responde(logged_client):
    assert logged_client.get('/backup/').status_code == 200
