"""Regresiones de interfaz para la edición de órdenes."""


def test_formulario_edicion_presenta_secciones_y_conserva_campos(logged_client, base_data):
    response = logged_client.get(f"/ordenes/editar/{base_data['orden_id']}")
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert 'class="container-fluid order-form-page order-edit-page"' in html
    assert 'aria-label="Secciones de edición de la orden"' in html
    for anchor in ('#edit-client', '#edit-repair', '#edit-parts', '#edit-labor',
                   '#edit-warranty', '#edit-costs', '#edit-notes', '#edit-photos'):
        assert f'href="{anchor}"' in html
    for section_id in ('edit-client', 'edit-repair', 'edit-parts', 'edit-labor',
                       'edit-warranty', 'edit-costs', 'edit-notes', 'edit-photos'):
        assert f'id="{section_id}"' in html
    for field in ('cliente_id', 'dispositivo_id', 'tecnico_id', 'fecha_prevista',
                  'estado', 'problema_reportado', 'diagnostico', 'piezas_usadas',
                  'mano_obra_desc', 'mano_obra_costo', 'garantia_meses',
                  'notas_internas', 'notas_cliente', 'fotos_entrega'):
        assert f'name="{field}"' in html
    assert 'name="csrf_token"' in html
    assert 'id="save-order-changes"' in html
    assert 'Volver al detalle' in html


def test_edicion_no_expone_cambio_de_estado_fuera_de_transiciones_permitidas(logged_client, base_data):
    response = logged_client.get(f"/ordenes/editar/{base_data['orden_id']}")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert 'id="estado"' in html
    assert 'Solo se muestran las transiciones permitidas desde' in html
