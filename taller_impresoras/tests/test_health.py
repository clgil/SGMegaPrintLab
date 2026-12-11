"""Pruebas de salud, diagnóstico y alertas operativas."""
from datetime import date, datetime

from services import health_service
from services.extensions import db as _db


def test_healthz_responde_ok(client):
    respuesta = client.get('/healthz')
    assert respuesta.status_code == 200
    datos = respuesta.get_json()
    assert datos['status'] == 'ok'
    assert datos['checks']['base_datos'] is True


def test_healthz_no_requiere_login(client):
    # La ruta es pública para que un monitor local pueda consultarla.
    respuesta = client.get('/healthz')
    assert respuesta.status_code == 200


def test_health_ok_sin_directorio_de_respaldos(app, monkeypatch, tmp_path):
    monkeypatch.setattr(
        health_service, '_backup_dir', lambda: str(tmp_path / 'no-existe'))
    with app.app_context():
        estado = health_service.estado_salud()
    assert estado['ok'] is True
    assert estado['checks']['disco'] is True
    assert estado['checks']['respaldo'] is False
    assert estado['advertencias']


def test_diagnostico_cli_ok(app):
    resultado = app.test_cli_runner().invoke(args=['diagnostico'])
    assert resultado.exit_code == 0
    assert 'Estado: OK' in resultado.output


def test_diagnostico_cli_json(app):
    import json

    resultado = app.test_cli_runner().invoke(
        args=['diagnostico', '--json'])
    assert resultado.exit_code == 0
    datos = json.loads(resultado.output)
    assert datos['ok'] is True


def _respaldo_reciente(monkeypatch):
    monkeypatch.setattr(
        health_service, 'ultimo_respaldo',
        lambda: {'fecha': datetime.now()})


def test_alertas_sin_alertas(app, base_data, monkeypatch):
    _respaldo_reciente(monkeypatch)
    resultado = app.test_cli_runner().invoke(args=['alertas'])
    assert resultado.exit_code == 0
    assert 'Sin alertas' in resultado.output


def test_alertas_detecta_stock_bajo_y_contrato(app, base_data, monkeypatch):
    from models import Contrato, Pieza

    _respaldo_reciente(monkeypatch)
    _db.session.add(Pieza(nombre='Sin stock', cantidad=0,
                          cantidad_minima=1, precio_costo=1,
                          precio_venta=2, unidad='unidad'))
    _db.session.add(Contrato(cliente_id=base_data['cliente_id'],
                             frecuencia='mensual',
                             fecha_inicio=date.today(), activo=1))
    _db.session.commit()

    resultado = app.test_cli_runner().invoke(args=['alertas'])
    assert resultado.exit_code == 1
    assert 'Stock bajo' in resultado.output
    assert 'Sin stock' in resultado.output
    assert 'Contratos por vencer' in resultado.output


def test_alertas_json(app, base_data, monkeypatch):
    import json

    _respaldo_reciente(monkeypatch)
    from models import Pieza
    _db.session.add(Pieza(nombre='Bajo', cantidad=1, cantidad_minima=2,
                          precio_costo=1, precio_venta=2, unidad='unidad'))
    _db.session.commit()

    resultado = app.test_cli_runner().invoke(args=['alertas', '--json'])
    assert resultado.exit_code == 1
    datos = json.loads(resultado.output)
    assert datos['stock_bajo'][0]['nombre'] == 'Bajo'
    assert datos['respaldo_vencido'] is False


def test_alertas_respaldo_vencido(app, base_data, monkeypatch):
    from datetime import timedelta

    monkeypatch.setattr(
        health_service, 'ultimo_respaldo',
        lambda: {'fecha': datetime.now() - timedelta(days=30)})
    resultado = app.test_cli_runner().invoke(args=['alertas'])
    assert resultado.exit_code == 1
    assert 'Respaldo' in resultado.output
