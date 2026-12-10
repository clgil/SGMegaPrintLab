"""Pruebas unitarias del servicio de respaldos SQLite."""
import os
import sqlite3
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
