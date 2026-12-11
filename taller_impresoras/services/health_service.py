"""Servicios de salud y alertas operativas.

Se usan desde ``/healthz`` (monitoreo), ``flask diagnostico`` y
``flask alertas`` (cron/systemd). No exponen rutas internas ni secretos.
"""
import os
import shutil
from datetime import date, timedelta

from sqlalchemy import text

from services.extensions import db

# Umbrales operativos. Se pueden ajustar aquí sin tocar las rutas/CLI.
UMBRAL_DISCO_MB = 100
DIAS_RESPALDO_ACEPTABLE = 7
DIAS_AVISO_CONTRATO = 30


def _backup_dir():
    from flask import current_app
    return os.path.join(current_app.root_path, 'backup')


def ultimo_respaldo():
    """Devuelve el respaldo más reciente (dict del servicio) o ``None``."""
    from services.backup_service import listar_backups
    backups = listar_backups(_backup_dir())
    return backups[0] if backups else None


def _comprobar_base_datos():
    """Comprueba que la base responde. Devuelve ``(ok, error)``."""
    try:
        db.session.execute(text('SELECT 1')).scalar()
        return True, None
    except Exception as exc:  # pragma: no cover - depende del motor real
        return False, str(exc)
    finally:
        db.session.rollback()


def _comprobar_disco():
    """Devuelve ``(ok, libre_mb, error)``.

    Se mide el sistema de archivos que contiene la aplicación, no el
    directorio de respaldos: en una instalación nueva ``backup/`` puede no
    existir todavía y no queremos que eso tumbe el chequeo de salud.
    """
    from flask import current_app
    try:
        uso = shutil.disk_usage(current_app.root_path)
        libre_mb = uso.free // (1024 * 1024)
        return libre_mb >= UMBRAL_DISCO_MB, libre_mb, None
    except OSError as exc:  # pragma: no cover - sistema sin permisos
        return False, None, str(exc)


def estado_salud():
    """Estado resumido para /healthz y ``flask diagnostico``.

    La base de datos y el disco son críticos; la antigüedad del respaldo es
    una advertencia para no tumbar el servicio por una copia pendiente.
    """
    resultado = {
        'ok': True,
        'checks': {},
        'advertencias': [],
        'errores': [],
    }

    db_ok, db_error = _comprobar_base_datos()
    resultado['checks']['base_datos'] = db_ok
    if not db_ok:
        resultado['ok'] = False
        resultado['errores'].append('Base de datos: ' + (db_error or 'sin respuesta'))

    disco_ok, libre_mb, disco_error = _comprobar_disco()
    resultado['checks']['disco'] = disco_ok
    resultado['disco_libre_mb'] = libre_mb
    if not disco_ok:
        resultado['ok'] = False
        resultado['errores'].append(
            'Disco: ' + (disco_error or f'menos de {UMBRAL_DISCO_MB} MB libres'))

    ultimo = ultimo_respaldo()
    if ultimo is None:
        resultado['checks']['respaldo'] = False
        resultado['respaldo_dias'] = None
        resultado['advertencias'].append('No hay respaldos disponibles.')
    else:
        dias = (date.today() - ultimo['fecha'].date()).days
        resultado['respaldo_dias'] = dias
        resultado['checks']['respaldo'] = dias <= DIAS_RESPALDO_ACEPTABLE
        if dias > DIAS_RESPALDO_ACEPTABLE:
            resultado['advertencias'].append(
                f'El último respaldo tiene {dias} días '
                f'(recomendado: <= {DIAS_RESPALDO_ACEPTABLE}).')

    return resultado


def alertas_operativas(dias_contrato=DIAS_AVISO_CONTRATO):
    """Reúne stock bajo, contratos próximos y estado del respaldo.

    Devuelve un dict con listas de diccionarios simples, listo para imprimir
    por CLI o serializar a JSON.
    """
    from models import Contrato, Pieza

    limite = date.today() + timedelta(days=dias_contrato)

    piezas = Pieza.query.filter(
        Pieza.cantidad <= Pieza.cantidad_minima
    ).order_by(Pieza.nombre).all()
    stock_bajo = [
        {
            'id': p.id,
            'nombre': p.nombre,
            'cantidad': p.cantidad,
            'minima': p.cantidad_minima,
            'unidad': p.unidad,
        }
        for p in piezas
    ]

    contratos = []
    for contrato in Contrato.query.filter_by(activo=1).all():
        proxima = contrato.calcular_proxima_visita()
        if proxima is None or proxima > limite:
            continue
        contratos.append({
            'id': contrato.id,
            'cliente': contrato.cliente.nombre if contrato.cliente else 'N/D',
            'proxima_visita': proxima.isoformat(),
            'frecuencia': contrato.frecuencia,
        })
    contratos.sort(key=lambda c: c['proxima_visita'])

    ultimo = ultimo_respaldo()
    respaldo_dias = None
    if ultimo is not None:
        respaldo_dias = (date.today() - ultimo['fecha'].date()).days

    return {
        'stock_bajo': stock_bajo,
        'contratos': contratos,
        'respaldo_dias': respaldo_dias,
        'respaldo_vencido': (respaldo_dias is None
                             or respaldo_dias > DIAS_RESPALDO_ACEPTABLE),
    }


def hay_alertas(alertas):
    """True si hay algo que justifique avisar (para el código de salida)."""
    return bool(alertas['stock_bajo'] or alertas['contratos']
                or alertas['respaldo_vencido'])
