"""Pruebas de restauración de respaldos desde el servicio y la CLI."""
import sqlite3

import pytest

from services import backup_service
from services.backup_service import restaurar_backup


def _crear_db(ruta, marca):
    """Crea una SQLite mínima con las tablas que exige el validador."""
    con = sqlite3.connect(ruta)
    try:
        for tabla in ('usuarios', 'clientes', 'ordenes', 'configuracion'):
            con.execute(
                f'CREATE TABLE {tabla} (id INTEGER PRIMARY KEY, dato TEXT)')
        con.execute('INSERT INTO usuarios (dato) VALUES (?)', (marca,))
        con.commit()
    finally:
        con.close()


def _marca(ruta):
    con = sqlite3.connect(ruta)
    try:
        return con.execute('SELECT dato FROM usuarios').fetchone()[0]
    finally:
        con.close()


def test_restaurar_backup_reemplaza_y_crea_seguridad(tmp_path):
    origen = tmp_path / 'respaldo.db'
    activa = tmp_path / 'taller.db'
    _crear_db(origen, 'respaldo')
    _crear_db(activa, 'actual')

    seguridad = restaurar_backup(
        str(activa), str(origen), str(tmp_path / 'backup'))

    assert _marca(activa) == 'respaldo'
    assert seguridad.endswith('.db')
    assert backup_service.validar_sqlite(seguridad)[0] is True


def test_restaurar_backup_rechaza_archivo_invalido(tmp_path):
    activa = tmp_path / 'taller.db'
    _crear_db(activa, 'actual')
    malo = tmp_path / 'malo.db'
    malo.write_bytes(b'no es sqlite' * 200)

    with pytest.raises(ValueError):
        restaurar_backup(
            str(activa), str(malo), str(tmp_path / 'backup'))

    assert _marca(activa) == 'actual'


def test_restaurar_backup_revierte_si_falla_verificacion(tmp_path, monkeypatch):
    origen = tmp_path / 'respaldo.db'
    activa = tmp_path / 'taller.db'
    _crear_db(origen, 'respaldo')
    _crear_db(activa, 'actual')

    real = backup_service.validar_sqlite
    llamadas = {'n': 0}

    def falso(ruta):
        llamadas['n'] += 1
        # 1 = archivo de origen, 2 = respaldo de seguridad,
        # 3 = base recién restaurada (aquí simulamos el fallo).
        if llamadas['n'] == 3:
            return False, 'fallo simulado'
        return real(ruta)

    monkeypatch.setattr(backup_service, 'validar_sqlite', falso)

    with pytest.raises(RuntimeError):
        restaurar_backup(
            str(activa), str(origen), str(tmp_path / 'backup'))

    assert _marca(activa) == 'actual'


def test_cli_restaurar_exige_base_en_archivo(app, tmp_path):
    origen = tmp_path / 'respaldo.db'
    _crear_db(origen, 'respaldo')

    resultado = app.test_cli_runner().invoke(
        args=['restaurar', str(origen), '--si'])

    assert resultado.exit_code == 1
    assert 'requiere una base SQLite en archivo' in resultado.output
