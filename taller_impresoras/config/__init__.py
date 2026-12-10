"""
Configuración de la aplicación Flask.

Prioridad de configuración:
1. Variables de entorno del sistema (producción / systemd / Gunicorn).
2. Archivo .env del proyecto o de taller_impresoras/.
3. Valores por defecto SOLO válidos para desarrollo local.

En producción la aplicación falla al arrancar si SECRET_KEY no fue configurada.
"""
import os
from datetime import timedelta

from dotenv import load_dotenv

# Cargar .env de forma explícita. `python app.py` no lo hace por sí solo.
_CONFIG_DIR = os.path.dirname(os.path.abspath(__file__))
_APP_DIR = os.path.dirname(_CONFIG_DIR)          # taller_impresoras/
_PROJECT_DIR = os.path.dirname(_APP_DIR)         # raíz del repositorio
for _candidate in (
    os.path.join(_PROJECT_DIR, '.env'),
    os.path.join(_APP_DIR, '.env'),
):
    if os.path.isfile(_candidate):
        load_dotenv(_candidate, override=False)
        break

DEFAULT_SECRET_KEY = 'dev-key-cambiar-en-produccion-generar-con-secrets.token_hex(32)'


class Config:
    """Clase base de configuración."""

    # Clave secreta para sesiones, CSRF y cookies firmadas.
    SECRET_KEY = os.getenv('SECRET_KEY', DEFAULT_SECRET_KEY)

    # Base de datos. SQLite es el valor por defecto para instalaciones locales.
    SQLALCHEMY_DATABASE_URI = os.getenv('DATABASE_URL', 'sqlite:///taller.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Archivos subidos / respaldos.
    UPLOAD_FOLDER = os.path.join(_APP_DIR, 'backup')
    MAX_CONTENT_LENGTH = 32 * 1024 * 1024  # 32 MB

    # Sesión.
    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    SESSION_COOKIE_SECURE = False       # se activa en ProductionConfig
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SAMESITE = 'Lax'
    REMEMBER_COOKIE_SECURE = False      # se activa en ProductionConfig

    # CSRF (Flask-WTF). 8 horas permiten formularios abiertos durante una
    # jornada. Debe ser un entero en SEGUNDOS: Flask-WTF lo pasa a
    # itsdangerous como max_age y un timedelta provoca TypeError.
    WTF_CSRF_TIME_LIMIT = 8 * 60 * 60
    WTF_CSRF_SSL_STRICT = True

    # Confiar en X-Forwarded-* solo cuando hay un proxy inverso delante.
    TRUST_PROXY = os.getenv('TRUST_PROXY', '').strip().lower() in (
        '1', 'true', 'yes', 'si', 'sí')

    # Logging operativo. En producción conviene INFO; DEBUG solo para depurar.
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    LOG_TO_FILE = os.getenv('LOG_TO_FILE', '1').strip().lower() not in (
        '0', 'false', 'no')
    LOG_FILE = os.getenv('LOG_FILE') or None

    @classmethod
    def verify_secret_key(cls, app=None):
        """Comprueba que la SECRET_KEY no sea la de ejemplo.

        Devuelve True si es segura. En producción se lanza RuntimeError desde
        ProductionConfig.init_app() para impedir arrancar con una clave pública.
        """
        valor = (app.config.get('SECRET_KEY') if app is not None else cls.SECRET_KEY) or ''
        return bool(valor and valor != DEFAULT_SECRET_KEY and len(valor) >= 32)


class DevelopmentConfig(Config):
    """Configuración para desarrollo local."""

    DEBUG = True
    FLASK_ENV = 'development'


class ProductionConfig(Config):
    """Configuración para producción."""

    DEBUG = False
    FLASK_ENV = 'production'
    SESSION_COOKIE_SECURE = True
    REMEMBER_COOKIE_SECURE = True
    PREFERRED_URL_SCHEME = 'https'

    @classmethod
    def init_app(cls, app):
        """Validaciones que deben ejecutarse al crear la aplicación."""
        if not Config.verify_secret_key(app):
            raise RuntimeError(
                'SECRET_KEY no configurada o demasiado débil. '
                'Genere una con: python -c "import secrets; print(secrets.token_hex(32))" '
                'y defínala en el archivo .env o en las variables de entorno.'
            )


class TestingConfig(Config):
    """Configuración para pruebas automatizadas."""

    TESTING = True
    SECRET_KEY = 'test-secret-key-solo-para-pruebas-1234567890'
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    WTF_CSRF_ENABLED = False
    SERVER_NAME = 'localhost'


# Diccionario de configuraciones disponibles.
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig,
}
