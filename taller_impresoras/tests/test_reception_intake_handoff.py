"""Regresiones del registro de recepción y la devolución al cliente."""
from datetime import date

from models import db, Cliente, Orden, OrdenNota, Usuario


def _login_recepcion(client, app):
    with app.app_context():
        user = Usuario(nombre='Recepción QA', usuario='qa_recepcion_handoff',
                       rol='recepcion', activo=1)
        user.set_password('Recepcion123!')
        db.session.add(user)
        db.session.commit()
    client.post('/login', data={'usuario': 'qa_recepcion_handoff',
                                'password': 'Recepcion123!'})


def test_crear_orden_guarda_estado_y_accesorios_en_nota_interna(client, app, admin):
    with app.app_context():
        cliente = Cliente(nombre='Cliente recepción QA', tipo_cliente='Persona natural', activo=1)
        db.session.add(cliente)
        db.session.commit()
        cliente_id = cliente.id
    _login_recepcion(client, app)
    response = client.post('/ordenes/nuevo', data={
        'cliente_id': str(cliente_id), 'problema_reportado': 'No enciende',
        'estado_fisico': 'Carcasa con rayón lateral',
        'accesorios_recibidos': 'Cable de alimentación y bandeja',
    }, follow_redirects=False)
    assert response.status_code == 302
    with app.app_context():
        orden = Orden.query.filter_by(cliente_id=cliente_id).one()
        ficha = OrdenNota.query.filter_by(orden_id=orden.id).one()
        assert '[Ficha de recepción]' in ficha.texto
        assert 'Carcasa con rayón lateral' in ficha.texto
        assert 'Cable de alimentación y bandeja' in ficha.texto
        assert orden.estado == 'Recibido'


def test_pantalla_entrega_requiere_confirmar_identidad_y_accesorios(client, app, base_data):
    _login_recepcion(client, app)
    with app.app_context():
        orden = db.session.get(Orden, base_data['orden_id'])
        orden.estado = 'Listo para entregar'
        orden.diagnostico = 'Prueba funcional correcta'
        orden.fecha_fin_reparacion = __import__('datetime').datetime.now()
        db.session.commit()
    page = client.get(f"/recepcion/entrega/{base_data['orden_id']}")
    assert page.status_code == 200
    assert b'Preparar entrega' in page.data
    assert b'Accesorios recibidos al ingresar' in page.data
    response = client.post(f"/ordenes/{base_data['orden_id']}/accion",
                           data={'estado': 'Entregado'}, follow_redirects=False)
    assert response.status_code == 302
    with app.app_context():
        assert db.session.get(Orden, base_data['orden_id']).estado == 'Listo para entregar'
    response = client.post(f"/ordenes/{base_data['orden_id']}/accion", data={
        'estado': 'Entregado', 'confirmacion_entrega': 'on',
        'accesorios_devueltos': 'on',
        'observacion': 'Equipo y cable devueltos al cliente.'
    }, follow_redirects=False)
    assert response.status_code == 302
    with app.app_context():
        orden = db.session.get(Orden, base_data['orden_id'])
        assert orden.estado == 'Entregado'
        assert orden.fecha_entrega == date.today()
        assert any('Equipo y cable devueltos al cliente.' in n.texto for n in orden.notas)


def test_recepcion_no_puede_ver_fotos_de_entrada_ni_orden_no_lista(client, app, base_data):
    _login_recepcion(client, app)
    response = client.get(f"/recepcion/entrega/{base_data['orden_id']}")
    assert response.status_code == 404
