"""Limitador de intentos de login persistente (anti fuerza bruta).

La Fase 1 usaba un diccionario en memoria: con varios workers de Gunicorn
cada proceso llevaba su propio contador. Ahora los fallos se guardan en la
tabla ``login_intentos``, por lo que el límite es consistente entre procesos
y sobrevive a reinicios.

Si la tabla aún no existe (base sin migrar), el servicio degrada a un
contador en memoria para no romper el login.
"""
import threading
from collections import defaultdict
from datetime import datetime, timedelta

from sqlalchemy.exc import SQLAlchemyError

from models import db, IntentoLogin

MAX_INTENTOS = 5
VENTANA = timedelta(minutes=15)
RETENCION = timedelta(days=2)

# Fallback en memoria (solo si la tabla no está disponible).
_mem = defaultdict(list)
_mem_lock = threading.Lock()


def _limpiar_memoria(clave, ahora):
    with _mem_lock:
        recientes = [t for t in _mem[clave] if ahora - t < VENTANA]
        if recientes:
            _mem[clave] = recientes
        else:
            _mem.pop(clave, None)
        return len(recientes)


def _mem_bloqueado(clave):
    return _limpiar_memoria(clave, datetime.now()) >= MAX_INTENTOS


def _mem_registrar(clave):
    with _mem_lock:
        _mem[clave].append(datetime.now())


def _mem_limpiar(clave):
    with _mem_lock:
        _mem.pop(clave, None)


def esta_bloqueado(clave):
    """True si ``clave`` (IP|usuario) superó los fallos permitidos."""
    ahora = datetime.now()
    try:
        desde = ahora - VENTANA
        fallos = IntentoLogin.query.filter(
            IntentoLogin.clave == clave,
            IntentoLogin.exito == 0,
            IntentoLogin.fecha >= desde,
        ).count()
        return fallos >= MAX_INTENTOS
    except SQLAlchemyError:
        db.session.rollback()
        return _mem_bloqueado(clave)


def registrar_fallo(clave):
    """Anota un intento fallido y purga registros antiguos."""
    ahora = datetime.now()
    try:
        db.session.add(IntentoLogin(clave=clave, exito=0, fecha=ahora))
        # Purga ligera: mantiene la tabla pequeña sin depender de un cron.
        IntentoLogin.query.filter(
            IntentoLogin.fecha < ahora - RETENCION
        ).delete(synchronize_session=False)
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        _mem_registrar(clave)


def limpiar_intentos(clave):
    """Elimina los fallos de ``clave`` tras un login correcto."""
    try:
        IntentoLogin.query.filter_by(clave=clave).delete(
            synchronize_session=False)
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
    _mem_limpiar(clave)


def purgar_antiguos(dias=2):
    """Borra intentos más antiguos que ``dias``; devuelve cuántos eliminó."""
    limite = datetime.now() - timedelta(days=dias)
    try:
        eliminados = IntentoLogin.query.filter(
            IntentoLogin.fecha < limite
        ).delete(synchronize_session=False)
        db.session.commit()
        return eliminados
    except SQLAlchemyError:
        db.session.rollback()
        return 0
