"""Validación de entradas públicas de registro."""

def test_registro_rechaza_tipo_cliente_no_permitido(client, app):
    respuesta = client.post('/registro', data={
        'usuario': 'usuario_prueba',
        'password': 'ClaveSegura123!',
        'password_confirm': 'ClaveSegura123!',
        'nombre_completo': 'Usuario de Prueba',
        'tipo_cliente': 'Tipo inventado',
    }, follow_redirects=True)
    assert respuesta.status_code == 200
    assert 'tipo de cliente seleccionado no es válido' in respuesta.get_data(as_text=True).lower()
