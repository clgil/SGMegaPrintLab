"""
Extensiones de Flask inicializadas a nivel de módulo
Esto permite importarlas en múltiples archivos sin crear dependencias circulares

Flask-Migrate (Alembic) gestiona el versionado del esquema de la base de datos:
los talleres pueden actualizar el software a futuras versiones sin perder sus
datos, aplicando los cambios de estructura con `flask db upgrade`.

Flask-WTF (CSRFProtect) protege TODAS las peticiones POST/PUT/PATCH/DELETE
frente a Cross-Site Request Forgery. Es obligatorio incluir
`<input type="hidden" name="csrf_token" value="{{ csrf_token() }}">` en cada
formulario POST (o enviar la cabecera `X-CSRFToken` en peticiones fetch).
"""
import sqlite3

from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_migrate import Migrate
from flask_wtf.csrf import CSRFProtect
from sqlalchemy import event
from sqlalchemy.engine import Engine

# Convención de nombres para constraints: necesario para que Alembic pueda
# generar migraciones correctas (DROP CONSTRAINT con nombre) en SQLite.
import sqlalchemy as sa
naming_convention = {
    'ix': 'ix_%(column_0_label)s',
    'uq': 'uq_%(table_name)s_%(column_0_name)s',
    'ck': 'ck_%(table_name)s_%(constraint_name)s',
    'fk': 'fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s',
    'pk': 'pk_%(table_name)s',
}
metadata = sa.MetaData(naming_convention=naming_convention)

db = SQLAlchemy(metadata=metadata)
login_manager = LoginManager()
migrate = Migrate()
csrf = CSRFProtect()


# ---------------------------------------------------------------------------
# PRAGMAs de SQLite: se aplican a CADA nueva conexión.
# ---------------------------------------------------------------------------
# foreign_keys=ON evita registros huérfanos (SQLite lo trae desactivado).
# busy_timeout reduce los "database is locked" con varios workers/procesos.
# journal_mode=WAL mejora la concurrencia lectura/escritura (persistente).
#
# El listener se registra una sola vez a nivel de módulo (no en init_app) para
# no acumular callbacks cuando los tests crean varias apps.
@event.listens_for(Engine, 'connect')
def _configurar_sqlite(dbapi_connection, connection_record):
    if not isinstance(dbapi_connection, sqlite3.Connection):
        return
    try:
        cursor = dbapi_connection.cursor()
        cursor.execute('PRAGMA foreign_keys=ON')
        cursor.execute('PRAGMA busy_timeout=5000')
        try:
            cursor.execute('PRAGMA journal_mode=WAL')
        except sqlite3.Error:
            # En memoria / sistemas de archivos sin WAL: no es bloqueante.
            pass
        cursor.close()
    except sqlite3.Error:
        # Nunca impedir que la aplicación abra la conexión por un PRAGMA.
        pass


def init_extensions(app):
    """Inicializa las extensiones con la aplicación Flask"""
    db.init_app(app)
    login_manager.init_app(app)
    # Bind de la app y la instancia db para los comandos `flask db init/migrate/upgrade`
    migrate.init_app(app, db)
    # Protección CSRF global para todos los métodos no seguros.
    csrf.init_app(app)

    # Configurar login manager
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Por favor, inicie sesión para acceder.'
    login_manager.login_message_category = 'warning'

    return db, login_manager, migrate
