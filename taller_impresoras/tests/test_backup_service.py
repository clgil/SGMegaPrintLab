"""Pruebas unitarias del servicio de respaldos SQLite."""
import os
import sqlite3
import zipfile
import json
from datetime import datetime, timedelta

import pytest

from services import backup_service


def _crear_db(ruta, tablas=backup_service.TABLAS_REQUERIDAS):
    con = sqlite3.connect(ruta)
    try:
        for tabla in tablas:
            con.execute(f'CREATE TABLE {tabla} (id INTEGER PRIMARY KEY)')
        con.commit()
    finally:
        con.close()


def test_crear_backup_copia_datos_y_verifica(tmp_path):
    origen = tmp_path / 'origen.db'
    _crear_db(origen)
    con = sqlite3.connect(origen)
    con.execute("INSERT INTO clientes (id) VALUES (1)")
    con.commit()
    con.close()

    destino = tmp_path / 'backups'
    ruta = backup_service.crear_backup(str(origen), str(destino))

    assert os.path.isfile(ruta)
    assert os.path.basename(ruta).startswith(backup_service.PREFIJO_BACKUP)
    assert backup_service.validar_sqlite(ruta)[0] is True
    con = sqlite3.connect(ruta)
    try:
        assert con.execute('SELECT COUNT(*) FROM clientes').fetchone()[0] == 1
    finally:
        con.close()


def test_validar_sqlite_rechaza_archivo_inexistente(tmp_path):
    valido, mensaje = backup_service.validar_sqlite(str(tmp_path / 'nada.db'))
    assert valido is False
    assert mensaje


def test_validar_sqlite_rechaza_texto_plano(tmp_path):
    ruta = tmp_path / 'falso.db'
    ruta.write_bytes(b'no soy sqlite' * 200)
    valido, _ = backup_service.validar_sqlite(str(ruta))
    assert valido is False


def test_validar_sqlite_rechaza_base_sin_tablas_esperadas(tmp_path):
    ruta = tmp_path / 'parcial.db'
    _crear_db(ruta, tablas={'usuarios'})
    valido, mensaje = backup_service.validar_sqlite(str(ruta))
    assert valido is False
    assert 'Faltan tablas' in mensaje


def test_crear_backup_sin_origen_falla(tmp_path):
    with pytest.raises(ValueError):
        backup_service.crear_backup(
            str(tmp_path / 'no_existe.db'), str(tmp_path / 'backups'))


def test_purgar_conserva_los_mas_recientes(tmp_path):
    directorio = tmp_path / 'backups'
    directorio.mkdir()
    ahora = datetime(2026, 1, 1, 12, 0, 0)
    for i in range(5):
        ruta = directorio / (
            backup_service.PREFIJO_AUTO + f'archivo{i}.db')
        ruta.write_bytes(b'x')
        marca = (ahora + timedelta(minutes=i)).timestamp()
        os.utime(ruta, (marca, marca))

    eliminados = backup_service.purgar_backups(
        str(directorio), retener=2, prefijos=(backup_service.PREFIJO_AUTO,))

    assert len(eliminados) == 3
    restantes = backup_service.listar_backups(
        str(directorio), (backup_service.PREFIJO_AUTO,))
    assert len(restantes) == 2
    # Se conservan los dos más recientes (archivo3 y archivo4).
    nombres = {b['nombre'] for b in restantes}
    assert nombres == {
        backup_service.PREFIJO_AUTO + 'archivo3.db',
        backup_service.PREFIJO_AUTO + 'archivo4.db',
    }


def test_purgar_no_toca_backups_manuales(tmp_path):
    directorio = tmp_path / 'backups'
    directorio.mkdir()
    for prefijo in (backup_service.PREFIJO_BACKUP,
                    backup_service.PREFIJO_AUTO):
        for i in range(3):
            (directorio / f'{prefijo}auto{i}.db').write_bytes(b'x')

    backup_service.purgar_backups(
        str(directorio), retener=1, prefijos=(backup_service.PREFIJO_AUTO,))

    manuales = backup_service.listar_backups(
        str(directorio), (backup_service.PREFIJO_BACKUP,))
    assert len(manuales) == 3


def test_purgar_rechaza_retencion_invalida(tmp_path):
    with pytest.raises(ValueError):
        backup_service.purgar_backups(str(tmp_path), retener=0)


def test_crear_backup_completo_incluye_db_fotos_y_manifiesto(tmp_path):
    origen = tmp_path / 'origen.db'
    _crear_db(origen)
    uploads = tmp_path / 'uploads' / 'ordenes' / '7'
    uploads.mkdir(parents=True)
    (uploads / 'recepcion.jpg').write_bytes(b'foto-prueba')
    destino = tmp_path / 'backups'

    ruta = backup_service.crear_backup_completo(
        str(origen), str(destino), str(tmp_path / 'uploads'))

    assert os.path.isfile(ruta)
    with zipfile.ZipFile(ruta) as paquete:
        assert paquete.testzip() is None
        assert 'database/taller.db' in paquete.namelist()
        assert 'uploads/ordenes/7/recepcion.jpg' in paquete.namelist()
        manifiesto = json.loads(paquete.read('manifest.json'))
        assert manifiesto['cantidad_archivos_uploads'] == 1
        assert manifiesto['incluye_uploads'] is True


def test_crear_backup_completo_sin_uploads_es_valido(tmp_path):
    origen = tmp_path / 'origen.db'
    _crear_db(origen)
    ruta = backup_service.crear_backup_completo(
        str(origen), str(tmp_path / 'backups'), str(tmp_path / 'no-existe'))
    with zipfile.ZipFile(ruta) as paquete:
        manifiesto = json.loads(paquete.read('manifest.json'))
        assert manifiesto['cantidad_archivos_uploads'] == 0
        assert manifiesto['incluye_uploads'] is False


def test_restaurar_backup_completo_recupera_db_y_fotos(tmp_path):
    origen = tmp_path / 'origen.db'
    _crear_db(origen)
    con = sqlite3.connect(origen)
    con.execute('INSERT INTO clientes (id) VALUES (1)')
    con.commit()
    con.close()

    uploads_origen = tmp_path / 'uploads_origen' / 'ordenes' / '9'
    uploads_origen.mkdir(parents=True)
    (uploads_origen / 'antes.jpg').write_bytes(b'foto-original')
    paquete = backup_service.crear_backup_completo(
        str(origen), str(tmp_path / 'paquetes'), str(tmp_path / 'uploads_origen'))

    activa = tmp_path / 'activa.db'
    _crear_db(activa)
    con = sqlite3.connect(activa)
    con.execute('INSERT INTO clientes (id) VALUES (2)')
    con.commit()
    con.close()
    uploads_activos = tmp_path / 'static' / 'uploads'
    uploads_activos.mkdir(parents=True)
    (uploads_activos / 'foto-nueva.jpg').write_bytes(b'foto-actual')

    seguridad = backup_service.restaurar_backup_completo(
        str(activa), paquete, str(tmp_path / 'backups'), str(uploads_activos))

    con = sqlite3.connect(activa)
    try:
        assert con.execute('SELECT id FROM clientes').fetchall() == [(1,)]
    finally:
        con.close()
    assert (uploads_activos / 'ordenes' / '9' / 'antes.jpg').read_bytes() == b'foto-original'
    assert not (uploads_activos / 'foto-nueva.jpg').exists()
    assert os.path.isfile(seguridad)


def test_restaurar_backup_completo_rechaza_path_traversal(tmp_path):
    archivo = tmp_path / 'malicioso.zip'
    with zipfile.ZipFile(archivo, 'w') as paquete:
        paquete.writestr('manifest.json', '{}')
        paquete.writestr('../escape.txt', 'no permitido')
    db_activa = tmp_path / 'activa.db'
    _crear_db(db_activa)
    with pytest.raises(ValueError, match='ruta no permitida'):
        backup_service.restaurar_backup_completo(
            str(db_activa), str(archivo), str(tmp_path / 'backups'),
            str(tmp_path / 'static' / 'uploads'))
