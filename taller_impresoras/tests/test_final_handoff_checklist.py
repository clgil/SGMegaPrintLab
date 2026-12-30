from models import db, Orden, OrdenNota, ReservaPieza

CHECKS = {
    'prueba_funcional': 'on',
    'calidad_impresion': 'on',
    'limpieza_equipo': 'on',
    'accesorios': 'on',
    'piezas_verificadas': 'on',
}


def _preparar_orden(app, base_data):
    with app.app_context():
        orden = db.session.get(Orden, base_data['orden_id'])
        orden.estado = 'En reparacion'
        orden.diagnostico = 'Diagnóstico de prueba'
        db.session.commit()


def test_no_permite_marcar_lista_sin_checklist(logged_client, app, base_data):
    _preparar_orden(app, base_data)
    response = logged_client.post(f"/ordenes/{base_data['orden_id']}/accion",
                                  data={'estado': 'Listo para entregar'})
    assert response.status_code == 302
    with app.app_context():
        orden = db.session.get(Orden, base_data['orden_id'])
        assert orden.estado == 'En reparacion'
        assert OrdenNota.query.filter_by(orden_id=orden.id).count() == 0


def test_cierre_guarda_inspeccion_y_no_modifica_estado_antes_de_confirmar(logged_client, app, base_data):
    _preparar_orden(app, base_data)
    response = logged_client.post(f"/ordenes/{base_data['orden_id']}/accion",
                                  data={'estado': 'Listo para entregar', **CHECKS})
    assert response.status_code == 302
    with app.app_context():
        orden = db.session.get(Orden, base_data['orden_id'])
        nota = OrdenNota.query.filter_by(orden_id=orden.id).one()
        assert orden.estado == 'Listo para entregar'
        assert '[Inspección final de entrega]' in nota.texto
        assert 'Prueba funcional completada' in nota.texto
        assert 'Piezas utilizadas y consumos revisados' in nota.texto


def test_detalle_muestra_inspeccion_final(logged_client, app, base_data):
    _preparar_orden(app, base_data)
    response = logged_client.get(f"/ordenes/ver/{base_data['orden_id']}")
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert 'Inspección final antes de entregar' in html
    assert 'name="prueba_funcional"' in html
    assert 'name="piezas_verificadas"' in html
    assert 'Fotos del equipo' in html


def test_no_permite_cierre_con_piezas_solicitadas_o_reservadas(logged_client, app, base_data):
    _preparar_orden(app, base_data)
    with app.app_context():
        db.session.add(ReservaPieza(orden_id=base_data['orden_id'],
                                   pieza_id=base_data['pieza_id'], cantidad=1,
                                   estado='reservada'))
        db.session.commit()
    response = logged_client.post(f"/ordenes/{base_data['orden_id']}/accion",
                                  data={'estado': 'Listo para entregar', **CHECKS})
    assert response.status_code == 302
    with app.app_context():
        orden = db.session.get(Orden, base_data['orden_id'])
        assert orden.estado == 'En reparacion'
        assert OrdenNota.query.filter_by(orden_id=orden.id).count() == 0
