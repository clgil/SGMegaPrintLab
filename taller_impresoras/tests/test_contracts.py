"""Pruebas de fechas de contratos de mantenimiento."""
from datetime import date

from models import Contrato


def _contrato(**kwargs):
    datos = {
        'frecuencia': 'mensual',
        'fecha_inicio': date(2026, 1, 1),
        'activo': 1,
    }
    datos.update(kwargs)
    return Contrato(**datos)


def test_sin_ultima_visita_devuelve_inicio():
    contrato = _contrato(fecha_inicio=date(2026, 3, 15))
    assert contrato.calcular_proxima_visita() == date(2026, 3, 15)


def test_mensual_usa_meses_de_calendario():
    contrato = _contrato(ultima_visita=date(2026, 1, 31))
    # 31 de enero + 1 mes = 28 de febrero (2026 no bisiesto).
    assert contrato.calcular_proxima_visita() == date(2026, 2, 28)


def test_semanal_suma_dias():
    contrato = _contrato(frecuencia='semanal',
                         ultima_visita=date(2026, 5, 1))
    assert contrato.calcular_proxima_visita() == date(2026, 5, 8)


def test_contrato_inactivo_o_vencido_no_tiene_proxima():
    assert _contrato(activo=0,
                     ultima_visita=date(2026, 1, 1)).calcular_proxima_visita() is None
    assert _contrato(fecha_fin=date(2020, 1, 1),
                     ultima_visita=date(2026, 1, 1)).calcular_proxima_visita() is None
