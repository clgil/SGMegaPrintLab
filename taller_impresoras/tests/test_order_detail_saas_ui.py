"""Regresiones visuales de la ficha profesional de órdenes."""


def test_detalle_presenta_navegacion_por_secciones_y_modulos(logged_client, base_data):
    response = logged_client.get(f"/ordenes/ver/{base_data['orden_id']}")
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert 'class="order-detail-nav"' in html
    assert 'aria-label="Secciones de la orden"' in html
    for anchor in ('#order-overview', '#acciones-rapidas', '#piezas-reservadas',
                   '#presupuesto', '#pagos', '#fotos', '#order-progress'):
        assert f'href="{anchor}"' in html
    for section_id in ('order-overview', 'order-details', 'piezas-reservadas',
                       'presupuesto', 'pagos', 'fotos', 'order-progress', 'costos'):
        assert f'id="{section_id}"' in html
    assert 'Continuar reparación' in html
    assert 'Seguimiento de la reparación' in html
    assert 'Fotos del equipo' in html
    assert 'name="csrf_token"' in html


def test_detalle_conserva_acceso_restringido_a_ordenes_ajenas(client, app, base_data):
    from models import Usuario
    from services.extensions import db
    with app.app_context():
        user = Usuario(nombre='Técnico UI QA', usuario='qa_order_detail_ui',
                       rol='tecnico', activo=1)
        user.set_password('ClaveSegura123!')
        db.session.add(user)
        db.session.commit()
    client.post('/login', data={'usuario': 'qa_order_detail_ui',
                                'password': 'ClaveSegura123!'})
    response = client.get(f"/ordenes/ver/{base_data['orden_id']}")
    assert response.status_code == 404
