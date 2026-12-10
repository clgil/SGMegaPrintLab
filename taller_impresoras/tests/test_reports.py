"""Pruebas de reportes: el total de gastos incluye todos los registros."""
def test_total_gastos_no_se_limita_a_50(logged_client, app):
    from models import Gasto
    from services.extensions import db
    with app.app_context():
        for i in range(1, 61):
            db.session.add(Gasto(descripcion='Gasto %d' % i, monto=float(i)))
        db.session.commit()

    respuesta = logged_client.get('/reportes/gastos')
    assert respuesta.status_code == 200
    # 1 + 2 + ... + 60 = 1830. La lista visible solo muestra 50, pero el
    # total debe sumar los 60.
    assert b'Total: $1830.00' in respuesta.data
