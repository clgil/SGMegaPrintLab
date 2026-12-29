"""Regresión: la pantalla de respaldos debe renderizar todas sus acciones."""

def test_pantalla_backup_renderiza_rutas_integrales(logged_client):
    respuesta = logged_client.get('/backup/')
    assert respuesta.status_code == 200
    html = respuesta.get_data(as_text=True)
    assert '/backup/descargar-completo' in html
    assert '/backup/restaurar-completo' in html
    assert 'Respaldo integral' in html
    assert 'data-backup-download' in html


def test_descarga_integral_devuelve_token_para_restablecer_boton(
        logged_client, app, monkeypatch, tmp_path):
    from routes import backup as backup_routes

    db_path = tmp_path / 'app.db'
    db_path.write_bytes(b'database-placeholder')
    zip_path = tmp_path / 'respaldo-integral.zip'
    zip_path.write_bytes(b'PK\\x03\\x04test-zip')

    monkeypatch.setattr(backup_routes, '_db_path', lambda: str(db_path))
    monkeypatch.setattr(backup_routes, '_backup_dir', lambda: str(tmp_path))
    monkeypatch.setattr(
        backup_routes, 'crear_backup_completo',
        lambda *args, **kwargs: str(zip_path))

    respuesta = logged_client.post(
        '/backup/descargar-completo',
        data={'download_token': 'token-prueba-123'})

    assert respuesta.status_code == 200
    assert respuesta.mimetype == 'application/zip'
    assert 'backup_download_token=token-prueba-123' in respuesta.headers.get('Set-Cookie', '')
