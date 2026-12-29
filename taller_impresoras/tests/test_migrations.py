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
        moneda_default = next(fila[4] for fila in con.execute(
            'PRAGMA table_info(presupuestos)') if fila[1] == 'moneda')
        columnas_usuario = {fila[1] for fila in con.execute('PRAGMA table_info(usuarios)')}
    finally:
        con.close()

    assert 'audit_log' in tablas
    assert 'login_intentos' in tablas
    assert 'orden_fotos' in tablas
    assert 'presupuestos' in tablas
    assert 'presupuesto_items' in tablas
    assert 'pagos_orden' in tablas
    assert 'reservas_piezas' in tablas

    assert 'ix_ordenes_estado' in indices
    assert 'ix_gastos_fecha' in indices
    assert 'ix_movimientos_inventario_pieza_id' in indices
    assert 'ix_orden_fotos_orden_id' in indices
    assert 'ix_presupuestos_orden_id' in indices
    assert 'ix_presupuesto_items_presupuesto_id' in indices
    assert 'ix_pagos_orden_orden_id' in indices
    assert 'ix_pagos_orden_estado' in indices
    assert 'ix_reservas_piezas_orden_id' in indices
    assert 'ix_reservas_piezas_pieza_id' in indices
    assert 'ix_reservas_piezas_estado' in indices
    assert {'solicitud_nombre', 'solicitud_telefono', 'solicitud_direccion',
            'solicitud_tipo_cliente', 'tecnico_id'} <= columnas_usuario
    assert 'ix_usuarios_tecnico_id' in indices
    assert version == 'f6a2c9d1e830'
    assert moneda_default == "'CUP'"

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
