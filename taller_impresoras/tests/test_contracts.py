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


def test_todas_las_frecuencias_soportadas():
    casos = {
        'semanal': date(2026, 1, 8),
        'quincenal': date(2026, 1, 16),
        'mensual': date(2026, 2, 1),
        'trimestral': date(2026, 4, 1),
        'semestral': date(2026, 7, 1),
        'anual': date(2027, 1, 1),
    }
    for frecuencia, esperada in casos.items():
        contrato = _contrato(frecuencia=frecuencia,
                             ultima_visita=date(2026, 1, 1))
        assert contrato.calcular_proxima_visita() == esperada, frecuencia


def test_frecuencia_desconocida_no_inventa_fecha():
    contrato = _contrato(frecuencia='cada_luna_llena',
                         ultima_visita=date(2026, 1, 1))
    assert contrato.calcular_proxima_visita() is None


def test_no_programa_visita_despues_del_fin_del_contrato():
    contrato = _contrato(frecuencia='mensual',
                         fecha_fin=date(2026, 1, 15),
                         ultima_visita=date(2026, 1, 10))
    assert contrato.calcular_proxima_visita() is None
