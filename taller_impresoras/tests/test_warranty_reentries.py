"""Pruebas del ciclo de garantía y reingresos."""

from datetime import date, timedelta


def _crear_orden_entregada_con_garantia(app, base_data, dias=30):
    from models import Dispositivo, Orden
    from services.extensions import db
    with app.app_context():
        equipo = Dispositivo(cliente_id=base_data['cliente_id'], marca='Epson',
                            modelo='L3210', numero_serie='GAR-3210')
        db.session.add(equipo)
        db.session.flush()
        original = Orden(
            numero_orden='OT-GAR-0001', cliente_id=base_data['cliente_id'],
            dispositivo_id=equipo.id, problema_reportado='No imprime',
            estado='Entregado', fecha_entrada=date.today() - timedelta(days=5),
            fecha_entrega=date.today() - timedelta(days=5), garantia_meses=2,
            fecha_fin_garantia=date.today() + timedelta(days=dias),
        )
        db.session.add(original)
        db.session.commit()
        return original.id, equipo.id


def test_orden_entregada_muestra_garantia_y_accion_reingreso(logged_client, app, base_data):
    original_id, _ = _crear_orden_entregada_con_garantia(app, base_data)
    respuesta = logged_client.get(f'/ordenes/ver/{original_id}')
    assert respuesta.status_code == 200
    html = respuesta.get_data(as_text=True)
    assert 'Garantía:' in html
    assert 'Registrar reingreso' in html


def test_crea_reingreso_vinculado_sin_asumir_cobertura_gratuita(logged_client, app, base_data):
    from models import Orden
    original_id, equipo_id = _crear_orden_entregada_con_garantia(app, base_data)
    formulario = logged_client.get(f'/ordenes/{original_id}/reingreso')
    assert formulario.status_code == 200
    assert 'no determina automáticamente' in formulario.get_data(as_text=True)

    respuesta = logged_client.post(
        f'/ordenes/{original_id}/reingreso',
        data={'problema_reportado': 'Vuelve a atascar el papel'},
        follow_redirects=False,
    )
    assert respuesta.status_code == 302
    with app.app_context():
        reingreso = Orden.query.filter_by(orden_original_id=original_id).one()
        assert reingreso.es_reingreso == 1
        assert reingreso.tipo_orden == 'garantia'
        assert reingreso.dispositivo_id == equipo_id
        assert reingreso.cliente_id == base_data['cliente_id']
        assert reingreso.estado == 'Recibido'
        assert reingreso.garantia_meses == 0
        assert 'pendiente de evaluación' in reingreso.notas_internas


def test_no_permite_reingreso_con_garantia_vencida(logged_client, app, base_data):
    original_id, _ = _crear_orden_entregada_con_garantia(app, base_data, dias=-1)
    respuesta = logged_client.get(f'/ordenes/{original_id}/reingreso', follow_redirects=False)
    assert respuesta.status_code == 302
    assert respuesta.headers['Location'].endswith(f'/ordenes/ver/{original_id}')


def test_duracion_garantia_se_valida_y_calcula_desde_entrega(logged_client, app, base_data):
    from models import Orden
    from services.extensions import db
    from models import _add_months
    original_id, _ = _crear_orden_entregada_con_garantia(app, base_data)
    with app.app_context():
        original = db.session.get(Orden, original_id)
        original.garantia_meses = 0
        original.fecha_fin_garantia = None
        db.session.commit()
        fecha_entrega = original.fecha_entrega

    datos = {
        'cliente_id': str(base_data['cliente_id']), 'dispositivo_id': '',
        'tecnico_id': '', 'fecha_prevista': '', 'estado': 'Entregado',
        'problema_reportado': 'No imprime', 'diagnostico': '',
        'notas_internas': '', 'notas_cliente': '', 'mano_obra_desc': '',
        'mano_obra_costo': '0', 'garantia_meses': '3', 'piezas_usadas': '[]',
    }
    respuesta = logged_client.post(f'/ordenes/editar/{original_id}', data=datos)
    assert respuesta.status_code == 302
    with app.app_context():
        original = db.session.get(Orden, original_id)
        assert original.garantia_meses == 3
        assert original.fecha_fin_garantia == _add_months(
            __import__('datetime').datetime(fecha_entrega.year, fecha_entrega.month, fecha_entrega.day), 3
        ).date()


def test_duracion_garantia_fuera_de_rango_se_rechaza(logged_client, app, base_data):
    from models import Orden
    from services.extensions import db
    original_id, _ = _crear_orden_entregada_con_garantia(app, base_data)
    datos = {
        'cliente_id': str(base_data['cliente_id']), 'dispositivo_id': '',
        'tecnico_id': '', 'fecha_prevista': '', 'estado': 'Entregado',
        'problema_reportado': 'No imprime', 'diagnostico': '',
        'notas_internas': '', 'notas_cliente': '', 'mano_obra_desc': '',
        'mano_obra_costo': '0', 'garantia_meses': '99', 'piezas_usadas': '[]',
    }
    logged_client.post(f'/ordenes/editar/{original_id}', data=datos)
    with app.app_context():
        assert db.session.get(Orden, original_id).garantia_meses == 2
