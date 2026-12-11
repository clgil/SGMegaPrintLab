"""Configuración de logging para SGMegaPrintLab.

Objetivos:
- Un formato único y legible en consola y en archivo.
- Rotación de archivos (5 MB x 5) para no llenar el disco.
- Una línea por petición (método, ruta, estado, duración, usuario e IP),
  excluyendo estáticos para no inundar el log.
- Nunca registrar cuerpos de formularios ni contraseñas.
"""
import logging
import os
from logging.handlers import RotatingFileHandler
from time import perf_counter

from flask import g, request
from flask_login import current_user

_FORMATO = logging.Formatter(
    '%(asctime)s %(levelname)-7s [%(name)s] %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S',
)


def _nivel(valor):
    return getattr(logging, str(valor or 'INFO').upper(), logging.INFO)


def _handler_marcado(handler):
    return getattr(handler, '_sgmegaprintlab', False)


def configurar_logging(app):
    """Instala handlers y el log de peticiones en la aplicación.

    En tests no se escribe en disco: pytest ya captura la salida y no
    queremos ensuciar ``logs/`` en cada ejecución.
    """
    nivel = _nivel(app.config.get('LOG_LEVEL', 'INFO'))
    app.logger.setLevel(nivel)

    if not app.config.get('TESTING'):
        raiz = logging.getLogger()
        raiz.setLevel(nivel)
        if not any(_handler_marcado(h) for h in raiz.handlers):
            consola = logging.StreamHandler()
            consola.setFormatter(_FORMATO)
            consola._sgmegaprintlab = True
            raiz.addHandler(consola)

            if app.config.get('LOG_TO_FILE', True):
                ruta = app.config.get('LOG_FILE') or os.path.join(
                    app.root_path, 'logs', 'app.log')
                try:
                    os.makedirs(os.path.dirname(ruta), exist_ok=True)
                    archivo = RotatingFileHandler(
                        ruta, maxBytes=5 * 1024 * 1024, backupCount=5,
                        encoding='utf-8')
                    archivo.setFormatter(_FORMATO)
                    archivo._sgmegaprintlab = True
                    raiz.addHandler(archivo)
                except OSError as exc:
                    app.logger.warning(
                        'No se pudo abrir el log %s: %s', ruta, exc)

        # Flask puede haber registrado su propio StreamHandler en app.logger.
        # Como ahora propaga al logger raíz, dejar ambos duplicaría cada línea.
        app.logger.handlers.clear()
        app.logger.propagate = True

    @app.before_request
    def _marcar_inicio_peticion():
        g._inicio_peticion = perf_counter()

    @app.after_request
    def _registrar_peticion(response):
        # Los estáticos y el chequeo de salud no aportan valor y son muy
        # numerosos si un monitor consulta /healthz cada pocos segundos.
        if request.endpoint in ('static', 'healthz'):
            return response
        inicio = getattr(g, '_inicio_peticion', None)
        duracion_ms = (perf_counter() - inicio) * 1000 if inicio else 0.0
        if current_user.is_authenticated:
            usuario = current_user.usuario
        else:
            usuario = '-'
        app.logger.info(
            '%s %s -> %s %.1fms usuario=%s ip=%s',
            request.method, request.path, response.status_code,
            duracion_ms, usuario, request.remote_addr or '-')
        return response

    return app
