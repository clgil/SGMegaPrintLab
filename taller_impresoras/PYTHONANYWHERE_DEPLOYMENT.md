# Preparación para PythonAnywhere

Este documento prepara el despliegue; **no significa que la aplicación ya esté publicada**. La prueba funcional se mantiene en el entorno local hasta completar el alta y la configuración de la cuenta de PythonAnywhere.

## 1. Archivos y rutas persistentes

- Código: carpeta `taller_impresoras/` del proyecto.
- Base SQLite recomendada: `instance/taller.db` (usar una ruta absoluta bajo `/home/USERNAME/`).
- Fotografías privadas de órdenes: `instance/uploads/ordenes/` o la ruta absoluta definida en `FOTOS_UPLOAD_DIR`.
- Respaldos: carpeta `taller_impresoras/backup/`.
- En PythonAnywhere, mapear como estático únicamente `taller_impresoras/static/`. **Nunca** publicar `instance/`, `backup/`, `.env` ni el directorio privado de fotografías.

## 2. Variables privadas

Crear un `.env` privado en la raíz del proyecto o en `taller_impresoras/` con valores propios del alojamiento:

```dotenv
FLASK_ENV=production
SECRET_KEY=GENERAR_UN_SECRETO_ALEATORIO_DE_AL_MENOS_64_CARACTERES
DATABASE_URL=sqlite:////home/USERNAME/SGMegaPrintLab/taller_impresoras/instance/taller.db
FOTOS_UPLOAD_DIR=/home/USERNAME/SGMegaPrintLab/taller_impresoras/instance/uploads
LOG_LEVEL=INFO
LOG_TO_FILE=1
```

No subir ese archivo a Git ni copiar secretos de ejemplo. Crear previamente `instance/` y `instance/uploads/` con permisos de escritura para el usuario de la aplicación.

## 3. Entorno Python

1. Crear un entorno virtual en PythonAnywhere con una versión de Python compatible con las dependencias instaladas.
2. Instalar `requirements.txt` dentro de ese entorno.
3. Configurar la aplicación web para usar ese entorno virtual.
4. Copiar `pythonanywhere_wsgi.example.py` al archivo WSGI de la aplicación y sustituir `USERNAME` y `PROJECT_PATH`.
5. En el WSGI, dejar que `create_app('production')` cargue la configuración y valide `SECRET_KEY`.

El entorno local actual se ejecuta con Python 3.13.12; antes de desplegar, confirmar que la versión elegida en PythonAnywhere coincide con las dependencias del proyecto. Si no coincide, crear allí un entorno nuevo y ejecutar la suite de pruebas en esa versión.

## 4. Primera inicialización

Desde la consola Bash de PythonAnywhere, activar el entorno virtual y situarse en `taller_impresoras/`:

```bash
export FLASK_APP=app
export FLASK_ENV=production
flask db upgrade
```

Solo si se trata de una base completamente nueva y aún no existe administrador, ejecutar `flask init-db` y guardar la contraseña inicial que el comando genere. No ejecutar `init-db` sobre una instalación que ya tenga sus usuarios.

Para una migración de una instalación existente, primero respaldar la base y las fotos; copiar los archivos privados a `instance/uploads/ordenes/`, conservar sus rutas relativas `uploads/ordenes/...` y luego aplicar `flask db upgrade`.

## 5. Comprobaciones antes de abrir el portal

- La URL `/healthz` responde correctamente.
- El inicio de sesión de administrador funciona y la contraseña inicial fue cambiada.
- `/registro` permite solicitar acceso, pero una cuenta nueva no puede iniciar sesión hasta su aprobación.
- El administrador puede vincular una solicitud a una ficha existente.
- Una cuenta de cliente solo puede ver órdenes y fotos de su propia ficha.
- Las fotos no son accesibles mediante `/static/uploads/ordenes/...`.
- Se crea y descarga un respaldo integral; se comprueba que contiene la base y las fotos privadas.
- Se conserva una copia externa del respaldo antes de actualizar código o migraciones.

No desplegar datos reales hasta verificar almacenamiento persistente, permisos, restauración y límites del plan contratado.
