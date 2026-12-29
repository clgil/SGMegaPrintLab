"""Pruebas del expediente histórico por dispositivo."""

from datetime import date


def test_historial_dispositivo_muestra_solo_sus_ordenes(logged_client, app, base_data):
    from models import Cliente, Dispositivo, Orden
    from services.extensions import db

    with app.app_context():
        cliente = db.session.get(Cliente, base_data['cliente_id'])
        equipo = Dispositivo(cliente_id=cliente.id, marca='Epson', modelo='L3210',
                            numero_serie='SERIE-3210', tipo='Inyección de tinta')
        otro = Dispositivo(cliente_id=cliente.id, marca='HP', modelo='415',
                           numero_serie='SERIE-415', tipo='Inyección de tinta')
        db.session.add_all([equipo, otro])
        db.session.flush()
        primera = Orden(numero_orden='OT-HIST-001', cliente_id=cliente.id,
                        dispositivo_id=equipo.id, problema_reportado='No enciende',
                        estado='Entregado', fecha_entrada=date(2026, 1, 10),
                        fecha_entrega=date(2026, 1, 12), garantia_meses=3,
                        fecha_fin_garantia=date(2026, 4, 12))
        segunda = Orden(numero_orden='OT-HIST-002', cliente_id=cliente.id,
                        dispositivo_id=equipo.id, problema_reportado='No imprime',
                        estado='Recibido', fecha_entrada=date(2026, 2, 10),
                        es_reingreso=1, orden_original=primera)
        ajena = Orden(numero_orden='OT-HIST-003', cliente_id=cliente.id,
                      dispositivo_id=otro.id, problema_reportado='Atasco',
                      estado='Recibido', fecha_entrada=date(2026, 3, 10))
        db.session.add_all([primera, segunda, ajena])
        db.session.commit()
        equipo_id = equipo.id

    respuesta = logged_client.get(f'/dispositivos/{equipo_id}/historial')
    assert respuesta.status_code == 200
    html = respuesta.get_data(as_text=True)
    assert 'Epson' in html and 'L3210' in html and 'SERIE-3210' in html
    assert 'OT-HIST-002' in html and 'OT-HIST-001' in html
    assert 'Reingreso' in html
    assert 'OT-HIST-003' not in html


def test_historial_dispositivo_requiere_autenticacion(client, app, base_data):
    from models import Dispositivo
    from services.extensions import db

    with app.app_context():
        equipo = Dispositivo(cliente_id=base_data['cliente_id'], marca='Canon')
        db.session.add(equipo)
        db.session.commit()
        equipo_id = equipo.id

    respuesta = client.get(f'/dispositivos/{equipo_id}/historial')
    assert respuesta.status_code == 302


def test_detalle_orden_enlaza_historial_del_equipo(logged_client, app, base_data):
    from models import Dispositivo, Orden
    from services.extensions import db

    with app.app_context():
        equipo = Dispositivo(cliente_id=base_data['cliente_id'], marca='Brother', modelo='DCP')
        db.session.add(equipo)
        db.session.flush()
        orden = db.session.get(Orden, base_data['orden_id'])
        orden.dispositivo_id = equipo.id
        db.session.commit()
        equipo_id = equipo.id

    respuesta = logged_client.get(f"/ordenes/ver/{base_data['orden_id']}")
    assert respuesta.status_code == 200
    assert f'/dispositivos/{equipo_id}/historial' in respuesta.get_data(as_text=True)
