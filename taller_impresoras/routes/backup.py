"""
Rutas de copia de seguridad y restauración para el Sistema de Gestión de Taller de Impresoras
Adaptado a la realidad cubana - Junio 2026

Funcionalidad crítica para la realidad cubana: permite respaldar datos en USB.

Seguridad / integridad:
- La copia se hace con la API de backup de SQLite (consistente aunque haya
  conexiones abiertas), no con shutil.copy2 sobre un archivo vivo.
- La restauración valida que el archivo sea una base SQLite íntegra con las
  tablas esperadas y crea un respaldo automático antes de sobrescribir.
- Los nombres de archivo se normalizan a `basename` para evitar path traversal.
"""
import os
import sqlite3
from datetime import datetime

from flask import (Blueprint, current_app, flash, redirect, render_template,
                   request, send_file, url_for)
from flask_login import login_required

from models import db, Configuracion
from routes.decorators import rol_requerido

backup_bp = Blueprint('backup', __name__, template_folder='../templates')

# Tablas mínimas que debe contener cualquier respaldo válido de este sistema.
_TABLAS_REQUERIDAS = {'usuarios', 'clientes', 'ordenes', 'configuracion'}
_PREFIJO_BACKUP = 'taller_backup_'


def _db_path():
    """Ruta absoluta de la base SQLite activa (o None si no es un archivo)."""
    try:
        database = db.engine.url.database
    except Exception:
        return None
    if not database or database == ':memory:':
        return None
    return os.path.abspath(database)


def _backup_dir():
    """Directorio de respaldos: taller_impresoras/backup."""
    return os.path.join(current_app.root_path, 'backup')


def _validar_sqlite(ruta):
    """Comprueba que el archivo sea SQLite, íntegro y con las tablas esperadas."""
    if not os.path.isfile(ruta) or os.path.getsize(ruta) < 1024:
        return False, 'El archivo no parece una base de datos SQLite válida.'
    try:
        con = sqlite3.connect(ruta)
        try:
            resultado = con.execute('PRAGMA integrity_check').fetchone()
            if not resultado or resultado[0] != 'ok':
                return False, 'La verificación de integridad de SQLite falló.'
            tablas = {fila[0] for fila in con.execute(
                "SELECT name FROM sqlite_master WHERE type='table'")}
        finally:
            con.close()
    except sqlite3.Error as exc:
        return False, 'No se pudo leer la base de datos: ' + str(exc)
    faltan = _TABLAS_REQUERIDAS - tablas
    if faltan:
        return False, 'Faltan tablas esperadas: ' + ', '.join(sorted(faltan))
    return True, ''


def _copiar_sqlite(origen, destino):
    """Copia consistente usando la API de backup de SQLite."""
    with sqlite3.connect(origen) as con_origen, sqlite3.connect(destino) as con_destino:
        con_origen.backup(con_destino)


@backup_bp.route('/')
@rol_requerido(['administrador'])
def index():
    """Página principal de respaldo y restauración"""
    db_path = _db_path()
    db_existe = bool(db_path and os.path.exists(db_path))
    return render_template('backup/index.html', db_existe=db_existe, db_path=db_path)


@backup_bp.route('/crear', methods=['POST'])
@rol_requerido(['administrador'])
def crear():
    """Crear copia de seguridad de la base de datos"""
    try:
        db_path = _db_path()
        if not db_path or not os.path.exists(db_path):
            flash('No se encontró la base de datos', 'danger')
            return redirect(url_for('backup.index'))

        backup_dir = _backup_dir()
        os.makedirs(backup_dir, exist_ok=True)

        fecha = datetime.now().strftime('%Y%m%d_%H%M%S')
        nombre_archivo = f'{_PREFIJO_BACKUP}{fecha}.db'
        ruta_destino = os.path.join(backup_dir, nombre_archivo)

        _copiar_sqlite(db_path, ruta_destino)
        flash(f'Respaldo creado correctamente: {nombre_archivo}', 'success')
        return redirect(url_for('backup.index'))

    except Exception as exc:
        flash(f'Error al crear respaldo: {exc}', 'danger')
        return redirect(url_for('backup.index'))


@backup_bp.route('/descargar')
@rol_requerido(['administrador'])
def descargar():
    """Descargar la copia de seguridad más reciente"""
    try:
        backup_dir = _backup_dir()
        if not os.path.exists(backup_dir):
            flash('No hay respaldos disponibles', 'warning')
            return redirect(url_for('backup.index'))

        archivos = [f for f in os.listdir(backup_dir)
                    if f.startswith(_PREFIJO_BACKUP) and f.endswith('.db')]
        if not archivos:
            flash('No hay respaldos disponibles', 'warning')
            return redirect(url_for('backup.index'))

        archivos.sort(reverse=True)
        archivo_mas_reciente = archivos[0]
        ruta_archivo = os.path.join(backup_dir, archivo_mas_reciente)
        return send_file(ruta_archivo, as_attachment=True,
                         download_name=archivo_mas_reciente)

    except Exception as exc:
        flash(f'Error al descargar respaldo: {exc}', 'danger')
        return redirect(url_for('backup.index'))


@backup_bp.route('/descargar/<nombre>')
@rol_requerido(['administrador'])
def descargar_archivo(nombre):
    """Descargar un respaldo concreto por nombre (validado)."""
    nombre = os.path.basename(nombre)
    if not (nombre.startswith(_PREFIJO_BACKUP) and nombre.endswith('.db')):
        flash('Nombre de respaldo no válido', 'danger')
        return redirect(url_for('backup.listar'))
    ruta = os.path.join(_backup_dir(), nombre)
    if not os.path.exists(ruta):
        flash('El archivo no existe', 'warning')
        return redirect(url_for('backup.listar'))
    return send_file(ruta, as_attachment=True, download_name=nombre)


@backup_bp.route('/restaurar', methods=['POST'])
@rol_requerido(['administrador'])
def restaurar():
    """Restaurar base de datos desde un respaldo, de forma segura."""
    try:
        if 'archivo' not in request.files:
            flash('No se seleccionó ningún archivo', 'warning')
            return redirect(url_for('backup.index'))

        archivo = request.files['archivo']
        if not archivo or archivo.filename == '':
            flash('No se seleccionó ningún archivo', 'warning')
            return redirect(url_for('backup.index'))

        if not archivo.filename.lower().endswith('.db'):
            flash('El archivo debe tener extensión .db', 'danger')
            return redirect(url_for('backup.index'))

        db_path = _db_path()
        if not db_path or not os.path.exists(db_path):
            flash('No se encontró la base de datos activa', 'danger')
            return redirect(url_for('backup.index'))

        backup_dir = _backup_dir()
        os.makedirs(backup_dir, exist_ok=True)
        ruta_temporal = os.path.join(backup_dir, 'restauracion_temporal.db')
        archivo.save(ruta_temporal)

        # 1) Validar el archivo ANTES de tocar la base productiva.
        valido, mensaje = _validar_sqlite(ruta_temporal)
        if not valido:
            os.remove(ruta_temporal)
            flash('Respaldo no válido: ' + mensaje, 'danger')
            return redirect(url_for('backup.index'))

        # 2) Respaldo automático de la base actual (consistente).
        fecha = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_anterior = os.path.join(backup_dir, f'taller_auto_backup_{fecha}.db')
        _copiar_sqlite(db_path, backup_anterior)

        # 3) Cerrar conexiones ORM y restaurar con la API de backup.
        db.session.remove()
        db.engine.dispose()
        _copiar_sqlite(ruta_temporal, db_path)
        db.engine.dispose()
        os.remove(ruta_temporal)

        flash(
            'Base de datos restaurada correctamente. Respaldo automático: '
            + os.path.basename(backup_anterior)
            + '. Reinicie la aplicación para descartar conexiones en caché.',
            'success')
        return redirect(url_for('backup.index'))

    except Exception as exc:
        flash(f'Error al restaurar respaldo: {exc}', 'danger')
        return redirect(url_for('backup.index'))


@backup_bp.route('/listar')
@rol_requerido(['administrador'])
def listar():
    """Listar respaldos disponibles"""
    backup_dir = _backup_dir()
    backups = []

    if os.path.exists(backup_dir):
        archivos = [f for f in os.listdir(backup_dir)
                    if f.startswith(_PREFIJO_BACKUP) and f.endswith('.db')]
        archivos.sort(reverse=True)
        for archivo in archivos:
            ruta = os.path.join(backup_dir, archivo)
            tamaño = os.path.getsize(ruta)
            fecha_mod = datetime.fromtimestamp(os.path.getmtime(ruta))
            backups.append({
                'nombre': archivo,
                'tamaño': tamaño,
                'fecha': fecha_mod.strftime('%Y-%m-%d %H:%M'),
            })

    return render_template('backup/listar.html', backups=backups)


@backup_bp.route('/eliminar/<nombre>', methods=['POST'])
@rol_requerido(['administrador'])
def eliminar(nombre):
    """Eliminar un respaldo específico (solo dentro del directorio de respaldos)"""
    try:
        nombre = os.path.basename(nombre)
        if not (nombre.startswith(_PREFIJO_BACKUP) and nombre.endswith('.db')):
            flash('Nombre de respaldo no válido', 'danger')
            return redirect(url_for('backup.listar'))

        backup_dir = _backup_dir()
        ruta_archivo = os.path.join(backup_dir, nombre)
        if os.path.dirname(os.path.abspath(ruta_archivo)) != os.path.abspath(backup_dir):
            flash('Ruta de respaldo no válida', 'danger')
            return redirect(url_for('backup.listar'))

        if os.path.exists(ruta_archivo):
            os.remove(ruta_archivo)
            flash(f'Respaldo {nombre} eliminado', 'info')
        else:
            flash('El archivo no existe', 'warning')

        return redirect(url_for('backup.listar'))

    except Exception as exc:
        flash(f'Error al eliminar respaldo: {exc}', 'danger')
        return redirect(url_for('backup.listar'))


@backup_bp.route('/configuracion', methods=['GET', 'POST'])
@rol_requerido(['administrador'])
def configuracion():
    """Configuración de datos del taller para impresiones"""
    if request.method == 'POST':
        config_vals = {
            'nombre_taller': request.form.get('nombre_taller'),
            'direccion_taller': request.form.get('direccion_taller'),
            'telefono_taller': request.form.get('telefono_taller'),
            'email_taller': request.form.get('email_taller'),
            'nit_taller': request.form.get('nit_taller'),
            'responsable_taller': request.form.get('responsable_taller'),
        }

        for clave, valor in config_vals.items():
            config = db.session.get(Configuracion, clave)
            if not config:
                config = Configuracion(clave=clave, valor=valor)
                db.session.add(config)
            else:
                config.valor = valor

        # Subida de logotipo: solo raster (sin SVG, que puede ejecutar JS) y
        # validando el contenido real, no solo la extensión.
        if 'logotipo' in request.files:
            archivo_logotipo = request.files['logotipo']
            if archivo_logotipo and archivo_logotipo.filename != '':
                from utils.uploads import validar_imagen
                valido, extension, mensaje = validar_imagen(
                    archivo_logotipo.stream, archivo_logotipo.filename)
                if valido:
                    import uuid
                    upload_dir = os.path.join(current_app.root_path, 'static', 'uploads')
                    os.makedirs(upload_dir, exist_ok=True)
                    nombre_archivo = f'logotipo_taller_{uuid.uuid4().hex}.{extension}'
                    archivo_logotipo.save(os.path.join(upload_dir, nombre_archivo))

                    ruta_relativa = f'static/uploads/{nombre_archivo}'
                    config_logo = db.session.get(Configuracion, 'logotipo_taller')
                    if not config_logo:
                        db.session.add(Configuracion(clave='logotipo_taller', valor=ruta_relativa))
                    else:
                        config_logo.valor = ruta_relativa
                    flash(f'Logotipo subido correctamente: {archivo_logotipo.filename}', 'success')
                else:
                    flash(mensaje, 'warning')

        db.session.commit()
        flash('Configuración actualizada correctamente', 'success')
        return redirect(url_for('backup.configuracion'))

    config = {}
    for c in Configuracion.query.all():
        config[c.clave] = c.valor

    return render_template('backup/configuracion.html', config=config)
