"""Pruebas de las fotos de recepción y entrega de las órdenes."""
import base64
import io
import os

# PNG transparente de 1x1 píxel.
PNG_1X1 = base64.b64decode(
    'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=='
)


def _subir(client, orden_id, tipo='recepcion', nombre='foto.png', contenido=PNG_1X1):
    return client.post(
        f'/ordenes/{orden_id}/fotos',
        data={
            'tipo': tipo,
            'fotos': (io.BytesIO(contenido), nombre),
        },
        content_type='multipart/form-data',
    )


def test_subir_foto_de_recepcion(logged_client, app, base_data, tmp_path):
    app.config['FOTOS_UPLOAD_DIR'] = str(tmp_path)

    respuesta = _subir(logged_client, base_data['orden_id'])

    assert respuesta.status_code == 302
    from models import OrdenFoto
    with app.app_context():
        fotos = OrdenFoto.query.filter_by(orden_id=base_data['orden_id']).all()
        assert len(fotos) == 1
        foto = fotos[0]
        assert foto.tipo == 'recepcion'
        assert foto.nombre_archivo.startswith(
            f'uploads/ordenes/{base_data["orden_id"]}/')
        assert foto.usuario_id is not None
        ruta = os.path.join(
            str(tmp_path), foto.nombre_archivo[len('uploads/'):])
        assert os.path.isfile(ruta)
        assert os.path.getsize(ruta) == len(PNG_1X1)


def test_rechaza_archivo_que_no_es_imagen(logged_client, app, base_data, tmp_path):
    app.config['FOTOS_UPLOAD_DIR'] = str(tmp_path)

    respuesta = _subir(logged_client, base_data['orden_id'],
                       nombre='malicioso.png', contenido=b'<script>alert(1)</script>')

    assert respuesta.status_code == 302
    from models import OrdenFoto
    with app.app_context():
        assert OrdenFoto.query.count() == 0
    assert not os.path.isdir(str(tmp_path / 'ordenes' / str(base_data['orden_id'])))


def test_tipo_de_foto_invalido_es_rechazado(logged_client, app, base_data, tmp_path):
    app.config['FOTOS_UPLOAD_DIR'] = str(tmp_path)

    respuesta = _subir(logged_client, base_data['orden_id'], tipo='inventada')

    assert respuesta.status_code == 302
    from models import OrdenFoto
    with app.app_context():
        assert OrdenFoto.query.count() == 0


def test_eliminar_foto_borra_registro_y_archivo(logged_client, app, base_data, tmp_path):
    app.config['FOTOS_UPLOAD_DIR'] = str(tmp_path)
    _subir(logged_client, base_data['orden_id'])

    from models import OrdenFoto
    with app.app_context():
        foto = OrdenFoto.query.one()
        foto_id, nombre = foto.id, foto.nombre_archivo

    respuesta = logged_client.post(f'/ordenes/fotos/{foto_id}/eliminar')

    assert respuesta.status_code == 302
    with app.app_context():
        assert OrdenFoto.query.count() == 0
    assert not os.path.exists(
        os.path.join(str(tmp_path), nombre[len('uploads/'):]))


def test_eliminar_orden_borra_sus_fotos(logged_client, app, base_data, tmp_path):
    app.config['FOTOS_UPLOAD_DIR'] = str(tmp_path)
    _subir(logged_client, base_data['orden_id'])

    from models import OrdenFoto
    with app.app_context():
        nombre = OrdenFoto.query.one().nombre_archivo

    respuesta = logged_client.post(f'/ordenes/eliminar/{base_data["orden_id"]}')

    assert respuesta.status_code == 302
    from models import Orden
    with app.app_context():
        assert Orden.query.count() == 0
        assert OrdenFoto.query.count() == 0
    assert not os.path.exists(
        os.path.join(str(tmp_path), nombre[len('uploads/'):]))


def test_presentacion_antes_y_despues(logged_client, app, base_data, tmp_path):
    app.config['FOTOS_UPLOAD_DIR'] = str(tmp_path)
    _subir(logged_client, base_data['orden_id'], tipo='recepcion',
           nombre='antes.png')
    _subir(logged_client, base_data['orden_id'], tipo='entrega',
           nombre='despues.png')

    respuesta = logged_client.get(
        f'/ordenes/{base_data["orden_id"]}/presentacion')

    assert respuesta.status_code == 200
    html = respuesta.get_data(as_text=True)
    assert 'Antes' in html
    assert 'Después' in html
    assert 'antes.png' not in html  # el nombre real se aleatoriza


def test_nueva_orden_guarda_fotos_de_recepcion(logged_client, app, base_data,
                                               tmp_path):
    app.config['FOTOS_UPLOAD_DIR'] = str(tmp_path)

    respuesta = logged_client.post(
        '/ordenes/nuevo',
        data={
            'cliente_id': str(base_data['cliente_id']),
            'problema_reportado': 'No enciende',
            'fotos_recepcion': (io.BytesIO(PNG_1X1), 'ingreso.png'),
        },
        content_type='multipart/form-data',
    )

    assert respuesta.status_code == 302
    from models import Orden, OrdenFoto
    with app.app_context():
        orden = Orden.query.filter_by(problema_reportado='No enciende').one()
        foto = OrdenFoto.query.filter_by(orden_id=orden.id).one()
        assert foto.tipo == 'recepcion'
        assert os.path.isfile(os.path.join(
            str(tmp_path), foto.nombre_archivo[len('uploads/'):]))
