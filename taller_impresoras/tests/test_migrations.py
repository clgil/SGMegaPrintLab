"""Pruebas del flujo de migraciones Alembic sobre una base temporal."""
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


def _flask(env, *args):
    return subprocess.run(
        [sys.executable, '-m', 'flask', '--app', 'app'] + list(args),
        cwd=str(RAIZ), env=env, capture_output=True, text=True, timeout=120,
    )


def _env(db_path):
    env = os.environ.copy()
    env.update({
        'DATABASE_URL': 'sqlite:///' + str(db_path),
        'FLASK_ENV': 'development',
        'SECRET_KEY': 'x' * 64,
    })
    env.pop('FLASK_APP', None)
    return env


def test_upgrade_completo_y_idempotente(tmp_path):
    db_path = tmp_path / 'migraciones.db'
    env = _env(db_path)

    resultado = _flask(env, 'db', 'upgrade')
    assert resultado.returncode == 0, resultado.stderr + resultado.stdout

    con = sqlite3.connect(str(db_path))
    try:
        tablas = {fila[0] for fila in con.execute(
            "SELECT name FROM sqlite_master WHERE type='table'")}
        version = con.execute(
            'SELECT version_num FROM alembic_version').fetchone()[0]
        indices = {fila[0] for fila in con.execute(
            "SELECT name FROM sqlite_master WHERE type='index'")}
    finally:
        con.close()

    assert 'audit_log' in tablas
    assert 'login_intentos' in tablas
    assert 'orden_fotos' in tablas

    assert 'ix_ordenes_estado' in indices
    assert 'ix_gastos_fecha' in indices
    assert 'ix_movimientos_inventario_pieza_id' in indices
    assert 'ix_orden_fotos_orden_id' in indices
    assert version == '3c7e9a1b5d24'

    # Aplicar de nuevo no debe fallar ni cambiar la versión.
    resultado = _flask(env, 'db', 'upgrade')
    assert resultado.returncode == 0, resultado.stderr + resultado.stdout

    con = sqlite3.connect(str(db_path))
    try:
        version2 = con.execute(
            'SELECT version_num FROM alembic_version').fetchone()[0]
    finally:
        con.close()
    assert version2 == version
