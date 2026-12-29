"""Protección de rutas de módulos opcionales."""
from functools import wraps
from flask import flash, redirect, url_for
from services.modulos_service import modulo_habilitado, MODULOS


def modulo_requerido(clave):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            if clave not in MODULOS or not modulo_habilitado(clave):
                flash('Este módulo está desactivado por el administrador.', 'warning')
                return redirect(url_for('dashboard'))
            return func(*args, **kwargs)
        return wrapper
    return decorator
