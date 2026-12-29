"""Presupuestos versionados, cálculos y registro de respuesta del cliente."""
from decimal import Decimal


def _crear_presupuesto(logged_client, app, base_data, descuento='5', impuesto='10'):
    from models import OrdenPieza, Orden
    from services.extensions import db
    with app.app_context():
        orden = db.session.get(Orden, base_data['orden_id'])
        orden.mano_obra_desc = 'Limpieza y reparación'
        orden.mano_obra_costo = 50
        db.session.add(OrdenPieza(orden_id=orden.id, pieza_id=base_data['pieza_id'],
                                  cantidad=2, precio_unitario=10))
        db.session.commit()
    return logged_client.post(
        f"/ordenes/{base_data['orden_id']}/presupuestos/nuevo",
        data={'moneda': 'CUP', 'descuento': descuento,
              'impuesto_porcentaje': impuesto, 'observaciones': 'Incluye pruebas finales'},
        follow_redirects=False)


def test_presupuesto_detallado_calcula_descuento_impuesto_y_conserva_items(
        logged_client, app, base_data):
    respuesta = _crear_presupuesto(logged_client, app, base_data)
    assert respuesta.status_code == 302
    from models import Presupuesto
    with app.app_context():
        presupuesto = Presupuesto.query.filter_by(orden_id=base_data['orden_id']).one()
        assert presupuesto.estado == 'pendiente'
        assert presupuesto.moneda == 'CUP'
        assert presupuesto.subtotal == Decimal('70.00')
        assert presupuesto.descuento == Decimal('5.00')
        assert presupuesto.impuesto_monto == Decimal('6.50')
        assert presupuesto.total == Decimal('71.50')
        assert len(presupuesto.items) == 2
        assert {item.tipo for item in presupuesto.items} == {'pieza', 'mano_obra'}


def test_cliente_aprueba_presupuesto_y_queda_evidencia(logged_client, app, base_data):
    _crear_presupuesto(logged_client, app, base_data)
    from models import Presupuesto
    from services.extensions import db
    with app.app_context():
        presupuesto = Presupuesto.query.filter_by(orden_id=base_data['orden_id']).one()
        presupuesto_id = presupuesto.id
    respuesta = logged_client.post(
        f'/ordenes/presupuestos/{presupuesto_id}/respuesta',
        data={'decision': 'aprobado', 'nombre_quien_responde': 'Cliente Uno',
              'metodo_respuesta': 'whatsapp', 'evidencia_respuesta': 'Mensaje recibido'},
        follow_redirects=True)
    assert respuesta.status_code == 200
    assert 'respuesta del cliente' in respuesta.get_data(as_text=True).lower()
    with app.app_context():
        presupuesto = db.session.get(Presupuesto, presupuesto_id)
        assert presupuesto.estado == 'aprobado'
        assert presupuesto.nombre_quien_responde == 'Cliente Uno'
        assert presupuesto.metodo_respuesta == 'whatsapp'
        assert presupuesto.evidencia_respuesta == 'Mensaje recibido'
        assert presupuesto.respondido_en is not None


def test_no_permite_iniciar_reparacion_con_presupuesto_pendiente(
        logged_client, app, base_data):
    _crear_presupuesto(logged_client, app, base_data)
    from models import Orden
    from services.extensions import db
    with app.app_context():
        orden = db.session.get(Orden, base_data['orden_id'])
        orden.estado = 'En diagnostico'
        db.session.commit()
        datos = {
            'cliente_id': str(base_data['cliente_id']),
            'estado': 'En reparacion',
            'problema_reportado': 'No imprime',
            'diagnostico': 'Requiere limpieza',
            'piezas_usadas': '[]',
            'mano_obra_costo': '0',
        }
    respuesta = logged_client.post(
        f"/ordenes/editar/{base_data['orden_id']}", data=datos,
        follow_redirects=True)
    assert respuesta.status_code == 200
    assert 'presupuesto debe estar aprobado' in respuesta.get_data(as_text=True).lower()
    with app.app_context():
        assert db.session.get(Orden, base_data['orden_id']).estado == 'En diagnostico'


def test_rechaza_descuento_mayor_que_subtotal(logged_client, app, base_data):
    respuesta = _crear_presupuesto(logged_client, app, base_data, descuento='999', impuesto='0')
    assert respuesta.status_code == 302
    from models import Presupuesto
    from services.extensions import db
    with app.app_context():
        assert db.session.query(Presupuesto).count() == 0


def test_pantallas_presupuesto_e_imprimir(logged_client, app, base_data):
    _crear_presupuesto(logged_client, app, base_data)
    from models import Presupuesto
    presupuesto = Presupuesto.query.filter_by(orden_id=base_data['orden_id']).one()
    detalle = logged_client.get(f'/ordenes/presupuestos/{presupuesto.id}')
    imprimir = logged_client.get(f'/ordenes/presupuestos/{presupuesto.id}/imprimir')
    assert detalle.status_code == 200
    assert 'Registrar respuesta del cliente' in detalle.get_data(as_text=True)
    assert imprimir.status_code == 200
    assert 'Firma del cliente' in imprimir.get_data(as_text=True)


def test_no_permite_aprobar_presupuesto_vencido(logged_client, app, base_data):
    from datetime import date, timedelta
    from models import Presupuesto
    from services.extensions import db
    respuesta = logged_client.post(
        f"/ordenes/{base_data['orden_id']}/presupuestos/nuevo",
        data={'moneda': 'USD', 'descuento': '0', 'impuesto_porcentaje': '0',
              'validez_hasta': (date.today() - timedelta(days=1)).isoformat()})
    assert respuesta.status_code == 302
    with app.app_context():
        presupuesto = db.session.query(Presupuesto).filter_by(
            orden_id=base_data['orden_id']).one_or_none()
        assert presupuesto is None


def test_nueva_version_sustituye_solo_presupuesto_pendiente(logged_client, app, base_data):
    _crear_presupuesto(logged_client, app, base_data)
    _crear_presupuesto(logged_client, app, base_data, descuento='0', impuesto='0')
    from models import Presupuesto
    from services.extensions import db
    with app.app_context():
        versiones = db.session.query(Presupuesto).filter_by(
            orden_id=base_data['orden_id']).order_by(Presupuesto.version).all()
        assert [(p.version, p.estado) for p in versiones] == [
            (1, 'sustituido'), (2, 'pendiente')]


def test_presupuesto_se_muestra_en_detalle_de_orden(logged_client, app, base_data):
    _crear_presupuesto(logged_client, app, base_data)
    respuesta = logged_client.get(f"/ordenes/ver/{base_data['orden_id']}")
    assert respuesta.status_code == 200
    html = respuesta.get_data(as_text=True)
    assert 'Presupuesto v' not in html or 'Versión 1' in html
    assert 'CUP 71.50' in html


def test_creacion_y_respuesta_quedan_en_auditoria(logged_client, app, base_data):
    _crear_presupuesto(logged_client, app, base_data)
    from models import Presupuesto, AuditLog
    from services.extensions import db
    with app.app_context():
        presupuesto = db.session.query(Presupuesto).filter_by(
            orden_id=base_data['orden_id']).one()
        presupuesto_id = presupuesto.id
        assert db.session.query(AuditLog).filter_by(
            table_name='presupuestos', record_id=str(presupuesto_id),
            action='CREATE').count() == 1
    logged_client.post(
        f'/ordenes/presupuestos/{presupuesto_id}/respuesta',
        data={'decision': 'rechazado', 'nombre_quien_responde': 'Cliente Uno',
              'metodo_respuesta': 'presencial', 'evidencia_respuesta': 'No acepta el importe'},
        follow_redirects=True)
    with app.app_context():
        cambios = db.session.query(AuditLog).filter_by(
            table_name='presupuestos', record_id=str(presupuesto_id),
            action='UPDATE').count()
        assert cambios == 1


def _aprobar_presupuesto(logged_client, app, orden_id):
    from models import Presupuesto
    from services.extensions import db
    with app.app_context():
        presupuesto = db.session.query(Presupuesto).filter_by(
            orden_id=orden_id).order_by(Presupuesto.version.desc()).first()
        presupuesto_id = presupuesto.id
    logged_client.post(
        f'/ordenes/presupuestos/{presupuesto_id}/respuesta',
        data={'decision': 'aprobado', 'nombre_quien_responde': 'Cliente Uno',
              'metodo_respuesta': 'whatsapp', 'evidencia_respuesta': 'Confirmación recibida'})
    return presupuesto_id


def _datos_edicion(base_data, estado='Recibido', mano_obra='60'):
    import json
    return {
        'cliente_id': str(base_data['cliente_id']),
        'estado': estado,
        'problema_reportado': 'No imprime',
        'diagnostico': 'Limpieza y reparación',
        'tecnico_id': '',
        'fecha_prevista': '',
        'notas_cliente': '',
        'notas_internas': '',
        'mano_obra_desc': 'Limpieza y reparación',
        'mano_obra_costo': mano_obra,
        'piezas_usadas': json.dumps([
            {'id': base_data['pieza_id'], 'cantidad': 2, 'precio': 10}]),
    }


def test_cambiar_importes_sustituye_presupuesto_ya_aprobado(logged_client, app, base_data):
    _crear_presupuesto(logged_client, app, base_data)
    _aprobar_presupuesto(logged_client, app, base_data['orden_id'])
    respuesta = logged_client.post(
        f"/ordenes/editar/{base_data['orden_id']}",
        data=_datos_edicion(base_data, mano_obra='60'), follow_redirects=True)
    assert respuesta.status_code == 200
    assert 'presupuesto anterior quedó sustituido' in respuesta.get_data(as_text=True).lower()
    from models import Presupuesto, Orden
    from services.extensions import db
    with app.app_context():
        presupuesto = db.session.query(Presupuesto).filter_by(
            orden_id=base_data['orden_id']).one()
        orden = db.session.get(Orden, base_data['orden_id'])
        assert presupuesto.estado == 'sustituido'
        assert orden.mano_obra_costo == 60


def test_no_permite_avanzar_a_listo_si_se_modifico_presupuesto_aprobado(
        logged_client, app, base_data):
    _crear_presupuesto(logged_client, app, base_data)
    _aprobar_presupuesto(logged_client, app, base_data['orden_id'])
    from models import Orden
    from services.extensions import db
    with app.app_context():
        orden = db.session.get(Orden, base_data['orden_id'])
        orden.estado = 'En reparacion'
        db.session.commit()
    logged_client.post(
        f"/ordenes/editar/{base_data['orden_id']}",
        data=_datos_edicion(base_data, estado='En reparacion', mano_obra='60'))
    respuesta = logged_client.post(
        f"/ordenes/editar/{base_data['orden_id']}",
        data=_datos_edicion(base_data, estado='Listo para entregar', mano_obra='60'),
        follow_redirects=True)
    assert respuesta.status_code == 200
    assert 'último presupuesto debe estar aprobado' in respuesta.get_data(as_text=True).lower()
    with app.app_context():
        assert db.session.get(Orden, base_data['orden_id']).estado == 'En reparacion'
