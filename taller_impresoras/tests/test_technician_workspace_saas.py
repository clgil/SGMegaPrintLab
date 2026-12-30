from datetime import date, timedelta
from models import db, Usuario, Orden

def _login_tecnico(app, client, tecnico_id):
    with app.app_context():
        user = Usuario(nombre='Técnico QA', usuario='tecnico_workspace_qa', rol='tecnico', activo=1, tecnico_id=tecnico_id)
        user.set_password('ClaveSegura123!')
        db.session.add(user)
        db.session.commit()
    client.post('/login', data={'usuario': 'tecnico_workspace_qa', 'password': 'ClaveSegura123!'})

def test_workspace_muestra_prioridades_y_ordenes_asignadas(app, client, base_data):
    with app.app_context():
        orden = db.session.get(Orden, base_data['orden_id'])
        orden.tecnico_id = base_data['tecnico_id']
        orden.fecha_prevista = date.today() - timedelta(days=2)
        db.session.commit()
    _login_tecnico(app, client, base_data['tecnico_id'])
    response = client.get('/')
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    for text in ['technician-dashboard', 'Mi carga de trabajo', 'Entregas para hoy', 'Entregas vencidas', 'Requieren prioridad', 'Entrega vencida', 'OT-26-0001']:
        assert text in html

def test_workspace_muestra_entrega_prevista_hoy(app, client, base_data):
    with app.app_context():
        orden = db.session.get(Orden, base_data['orden_id'])
        orden.tecnico_id = base_data['tecnico_id']
        orden.fecha_prevista = date.today()
        db.session.commit()
    _login_tecnico(app, client, base_data['tecnico_id'])
    html = client.get('/').get_data(as_text=True)
    assert 'Entrega hoy' in html
    assert 'Entregas para hoy' in html

def test_workspace_no_expone_ordenes_sin_asignacion(app, client, base_data):
    _login_tecnico(app, client, base_data['tecnico_id'])
    with app.app_context():
        orden = Orden(numero_orden='OT-26-9876', cliente_id=base_data['cliente_id'], problema_reportado='Texto privado de QA', estado='En reparacion', fecha_entrada=date.today(), tecnico_id=None)
        db.session.add(orden)
        db.session.commit()
    html = client.get('/').get_data(as_text=True)
    assert 'OT-26-9876' not in html
    assert 'Texto privado de QA' not in html
