"""Regresión para fotos de órdenes y distribución del comprobante PDF."""
from io import BytesIO

from models import OrdenFoto


def test_subir_foto_de_recepcion_y_entrega(logged_client, app, base_data, tmp_path):
    app.config['FOTOS_UPLOAD_DIR'] = str(tmp_path)
    for tipo in ('recepcion', 'entrega'):
        respuesta = logged_client.post(
            f"/ordenes/{base_data['orden_id']}/fotos",
            data={
                'tipo': tipo,
                'fotos': (BytesIO(bytes([137, 80, 78, 71, 13, 10, 26, 10]) + b'contenido-prueba'), f'{tipo}.png'),
            },
            content_type='multipart/form-data',
        )
        assert respuesta.status_code == 302

    with app.app_context():
        fotos = OrdenFoto.query.filter_by(orden_id=base_data['orden_id']).all()
        assert {foto.tipo for foto in fotos} == {'recepcion', 'entrega'}
        assert len(fotos) == 2
        for foto in fotos:
            assert (tmp_path / 'ordenes' / str(base_data['orden_id']) /
                    foto.nombre_archivo.rsplit('/', 1)[-1]).is_file()


def test_rechaza_tipo_de_foto_invalido(logged_client, base_data):
    respuesta = logged_client.post(
        f"/ordenes/{base_data['orden_id']}/fotos",
        data={'tipo': 'documento', 'fotos': (BytesIO(b'contenido'), 'archivo.txt')},
        content_type='multipart/form-data',
    )
    assert respuesta.status_code == 302


def test_detalle_muestra_accion_compartir_pdf(logged_client, base_data):
    respuesta = logged_client.get(f"/ordenes/ver/{base_data['orden_id']}")
    assert respuesta.status_code == 200
    html = respuesta.get_data(as_text=True)
    assert 'data-share-order-pdf' in html
    assert 'Compartir PDF' in html
    assert 'data-pdf-url=' in html


def test_descarga_pdf_de_orden(monkeypatch, logged_client, base_data):
    from services.pdf_service import pdf_service
    monkeypatch.setattr(
        pdf_service, 'generar_recibo_orden',
        lambda orden, config, historial=None: BytesIO(b'%PDF-1.4 documento de prueba'),
    )
    respuesta = logged_client.get(f"/ordenes/descargar/{base_data['orden_id']}")
    assert respuesta.status_code == 200
    assert respuesta.mimetype == 'application/pdf'
    assert 'attachment;' in respuesta.headers.get('Content-Disposition', '')


def test_edicion_muestra_carga_de_fotos_de_entrega(logged_client, base_data):
    respuesta = logged_client.get(f"/ordenes/editar/{base_data['orden_id']}")
    assert respuesta.status_code == 200
    html = respuesta.get_data(as_text=True)
    assert 'fotos_entrega' in html
    assert 'data-max-files="10"' in html
    assert 'data-max-file-size="8388608"' in html
    assert 'data-photo-status="fotos_entrega"' in html
