"""Plantilla WSGI para PythonAnywhere.

Copiar el contenido al archivo WSGI de la aplicación en PythonAnywhere y
sustituir USERNAME / PROJECT_PATH. No colocar aquí contraseñas ni secretos.
La SECRET_KEY y DATABASE_URL deben configurarse en el .env privado del
proyecto (o en el entorno del proceso web).
"""
import os
import sys

PROJECT_PATH = '/home/USERNAME/SGMegaPrintLab/taller_impresoras'
if PROJECT_PATH not in sys.path:
    sys.path.insert(0, PROJECT_PATH)

os.environ.setdefault('FLASK_ENV', 'production')

from app import create_app  # noqa: E402

application = create_app('production')
