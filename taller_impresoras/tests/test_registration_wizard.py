"""Pruebas del flujo progresivo de solicitud de cuenta cliente."""


def test_registro_muestra_wizard_de_dos_pasos(client):
    respuesta = client.get('/registro')
    html = respuesta.get_data(as_text=True)

    assert respuesta.status_code == 200
    assert 'Crea tu cuenta' in html
    assert 'Paso 1 de 2' in html
    assert 'data-signup-panel="0"' in html
    assert 'data-signup-panel="1"' in html
    assert 'name="nombre_completo"' in html
    assert 'name="tipo_cliente"' in html
    assert 'name="telefono"' in html
    assert 'name="direccion"' in html
    assert 'name="usuario"' in html
    assert 'name="password"' in html
    assert 'name="password_confirm"' in html
    assert 'data-signup-next' in html
    assert 'data-signup-back' in html
    assert 'data-signup-submit' in html
    assert 'prefers-reduced-motion' in html


def test_registro_mantiene_la_solicitud_pendiente_sin_crear_cliente(client, app):
    respuesta = client.post('/registro', data={
        'usuario': 'mipyme_portal',
        'password': 'ClaveSegura123',
        'password_confirm': 'ClaveSegura123',
        'nombre_completo': 'MIPYME Portal Demo',
        'telefono': '51234567',
        'direccion': 'Santa Clara',
        'tipo_cliente': 'Mypyme',
    }, follow_redirects=True)

    assert respuesta.status_code == 200
    assert 'Solicitud recibida' in respuesta.get_data(as_text=True)

    from models import Cliente, Usuario
    with app.app_context():
        usuario = Usuario.query.filter_by(usuario='mipyme_portal').one()
        assert usuario.rol == 'cliente'
        assert usuario.activo == 0
        assert usuario.cliente_id is None
        assert usuario.solicitud_nombre == 'MIPYME Portal Demo'
        assert Cliente.query.filter_by(nombre='MIPYME Portal Demo').count() == 0
