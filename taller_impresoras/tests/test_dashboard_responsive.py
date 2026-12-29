"""Regresiones de usabilidad móvil del dashboard administrativo."""


def test_tarjetas_resumen_administrador_no_se_comprimen_en_movil(logged_client):
    respuesta = logged_client.get('/')
    assert respuesta.status_code == 200
    html = respuesta.get_data(as_text=True)
    clase_movil = 'col-12 col-sm-6 col-md-4 col-xxl-2'
    assert html.count(clase_movil) == 6
