"""Servicio de respaldos SQLite.

Centraliza la creación, verificación y rotación de copias para que la
interfaz web (``routes/backup.py``) y el comando ``flask backup-auto`` usen
exactamente la misma lógica.

Todas las copias se hacen con la API ``sqlite3.Connection.backup``, que es
consistente aunque la aplicación tenga conexiones abiertas, y se verifican
con ``PRAGMA integrity_check`` antes de darlas por buenas.
"""
import json
import os
from contextlib import closing
import sqlite3
import tempfile
import zipfile
import shutil
from pathlib import PurePosixPath
from datetime import datetime

# Tablas mínimas que debe contener cualquier respaldo válido de este sistema.
TABLAS_REQUERIDAS = {'usuarios', 'clientes', 'ordenes', 'configuracion'}
PREFIJO_BACKUP = 'taller_backup_'
PREFIJO_AUTO = 'taller_auto_backup_'
PREFIJOS = (PREFIJO_BACKUP, PREFIJO_AUTO)


def copiar_sqlite(origen, destino):
    """Copia consistente usando la API de backup de SQLite."""
    # sqlite3.Connection.__exit__ no cierra la conexión; closing evita
    # archivos temporales abiertos durante empaquetado y limpieza.
    with closing(sqlite3.connect(origen)) as con_origen, \
            closing(sqlite3.connect(destino)) as con_destino:
        con_origen.backup(con_destino)


def validar_sqlite(ruta):
    """Comprueba que el archivo sea SQLite, íntegro y con las tablas esperadas.

    Devuelve ``(valido, mensaje)``.
    """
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
    faltan = TABLAS_REQUERIDAS - tablas
    if faltan:
        return False, 'Faltan tablas esperadas: ' + ', '.join(sorted(faltan))
    return True, ''


def _nombre_libre(backup_dir, prefijo, fecha):
    """Nombre con marca de tiempo, evitando colisiones en el mismo segundo."""
    base = f'{prefijo}{fecha}'
    nombre = base + '.db'
    contador = 1
    while os.path.exists(os.path.join(backup_dir, nombre)):
        nombre = f'{base}_{contador}.db'
        contador += 1
    return nombre


def crear_backup(db_path, backup_dir, prefijo=PREFIJO_BACKUP, momento=None):
    """Crea y verifica una copia; devuelve la ruta absoluta del archivo.

    Lanza ``ValueError`` si la base de origen no existe y ``RuntimeError`` si
    la copia no supera la verificación (en ese caso se elimina el archivo
    defectuoso).
    """
    if not db_path or not os.path.isfile(db_path):
        raise ValueError('No se encontró la base de datos de origen.')
    os.makedirs(backup_dir, exist_ok=True)
    fecha = (momento or datetime.now()).strftime('%Y%m%d_%H%M%S')
    nombre = _nombre_libre(backup_dir, prefijo, fecha)
    destino = os.path.join(backup_dir, nombre)
    copiar_sqlite(db_path, destino)

    valido, mensaje = validar_sqlite(destino)
    if not valido:
        try:
            os.remove(destino)
        except OSError:
            pass
        raise RuntimeError('El respaldo no superó la verificación: ' + mensaje)
    return os.path.abspath(destino)


def restaurar_backup(db_path, archivo, backup_dir, desconectar=None):
    """Restaura ``archivo`` sobre ``db_path`` de forma segura.

    Pasos:
    1. Valida el archivo de origen antes de tocar la base activa.
    2. Crea un respaldo automático verificado de la base actual.
    3. Copia y verifica la base restaurada.
    4. Si la verificación falla, revierte al respaldo de seguridad.

    ``desconectar`` es un callable opcional (por ejemplo, para cerrar las
    conexiones del ORM) que se ejecuta antes de sobrescribir el archivo y
    después de cada copia.

    Devuelve la ruta del respaldo de seguridad. Lanza ``ValueError`` si el
    archivo no es válido y ``RuntimeError`` si la restauración no supera la
    verificación (en ese caso la base queda con el respaldo de seguridad).
    """
    if not db_path or not os.path.isfile(db_path):
        raise ValueError('No se encontró la base de datos activa.')

    valido, mensaje = validar_sqlite(archivo)
    if not valido:
        raise ValueError('Respaldo no válido: ' + mensaje)

    seguridad = crear_backup(db_path, backup_dir, prefijo=PREFIJO_AUTO)

    try:
        if desconectar:
            desconectar()
        copiar_sqlite(archivo, db_path)
    finally:
        if desconectar:
            desconectar()

    restaurada_ok, motivo = validar_sqlite(db_path)
    if not restaurada_ok:
        try:
            if desconectar:
                desconectar()
            copiar_sqlite(seguridad, db_path)
        finally:
            if desconectar:
                desconectar()
        raise RuntimeError(
            'La restauración no superó la verificación (' + motivo +
            '). Se recuperó automáticamente el respaldo previo.')

    return seguridad


def listar_backups(backup_dir, prefijos=PREFIJOS):
    """Lista respaldos ordenados del más reciente al más antiguo."""
    if not os.path.isdir(backup_dir):
        return []
    resultado = []
    for nombre in os.listdir(backup_dir):
        if not nombre.endswith('.db'):
            continue
        if not any(nombre.startswith(p) for p in prefijos):
            continue
        ruta = os.path.join(backup_dir, nombre)
        if not os.path.isfile(ruta):
            continue
        resultado.append({
            'nombre': nombre,
            'ruta': ruta,
            'tamano': os.path.getsize(ruta),
            'fecha': datetime.fromtimestamp(os.path.getmtime(ruta)),
        })
    resultado.sort(key=lambda b: b['fecha'], reverse=True)
    return resultado


def purgar_backups(backup_dir, retener=30, prefijos=PREFIJOS):
    """Elimina los respaldos más antiguos conservando ``retener`` archivos.

    Devuelve la lista de nombres eliminados.
    """
    if retener < 1:
        raise ValueError('La retención debe ser al menos 1.')
    backups = listar_backups(backup_dir, prefijos)
    eliminados = []
    for backup in backups[retener:]:
        try:
            os.remove(backup['ruta'])
            eliminados.append(backup['nombre'])
        except OSError:
            continue
    return eliminados


def crear_backup_completo(db_path, backup_dir, uploads_dir, momento=None):
    """Crea un ZIP con SQLite, fotografías/subidas y manifiesto JSON.

    El archivo SQLite se copia mediante la API de backup y se valida antes
    de empaquetarlo. Los archivos de uploads se incorporan conservando sus
    rutas relativas; si el directorio no existe, el respaldo sigue siendo
    válido e informa que no había archivos para incluir.
    """
    if not db_path or not os.path.isfile(db_path):
        raise ValueError('No se encontró la base de datos de origen.')
    os.makedirs(backup_dir, exist_ok=True)
    fecha = (momento or datetime.now()).strftime('%Y%m%d_%H%M%S')
    base = 'taller_completo_' + fecha
    nombre = base + '.zip'
    contador = 1
    while os.path.exists(os.path.join(backup_dir, nombre)):
        nombre = f'{base}_{contador}.zip'
        contador += 1
    destino = os.path.join(backup_dir, nombre)

    with tempfile.TemporaryDirectory(prefix='megaprint_backup_') as temporal:
        db_copia = os.path.join(temporal, 'taller.db')
        copiar_sqlite(db_path, db_copia)
        valido, mensaje = validar_sqlite(db_copia)
        if not valido:
            raise RuntimeError('La base de datos no superó la verificación: ' + mensaje)

        archivos_uploads = []
        if uploads_dir and os.path.isdir(uploads_dir):
            for raiz, _, archivos in os.walk(uploads_dir):
                for archivo in archivos:
                    ruta = os.path.join(raiz, archivo)
                    if os.path.isfile(ruta) and not os.path.islink(ruta):
                        archivos_uploads.append(ruta)

        manifiesto = {
            'formato': 'SGMegaPrintLab-backup-completo',
            'version': 1,
            'creado': (momento or datetime.now()).isoformat(timespec='seconds'),
            'base_datos': 'database/taller.db',
            'directorio_fotos': 'uploads/',
            'cantidad_archivos_uploads': len(archivos_uploads),
            'incluye_uploads': bool(archivos_uploads),
        }
        try:
            with zipfile.ZipFile(destino, 'w', compression=zipfile.ZIP_DEFLATED) as paquete:
                paquete.write(db_copia, 'database/taller.db')
                paquete.writestr('manifest.json', json.dumps(manifiesto, ensure_ascii=False, indent=2))
                for ruta in archivos_uploads:
                    relativo = os.path.relpath(ruta, uploads_dir).replace(os.sep, '/')
                    paquete.write(ruta, 'uploads/' + relativo)
            with zipfile.ZipFile(destino, 'r') as paquete:
                corrupto = paquete.testzip()
                if corrupto is not None:
                    raise RuntimeError('El archivo ZIP contiene un elemento dañado: ' + corrupto)
                if 'database/taller.db' not in paquete.namelist() or 'manifest.json' not in paquete.namelist():
                    raise RuntimeError('El respaldo ZIP está incompleto.')
        except Exception:
            try:
                os.remove(destino)
            except OSError:
                pass
            raise
    return os.path.abspath(destino)


def restaurar_backup_completo(db_path, archivo_zip, backup_dir, uploads_dir, desconectar=None):
    """Restaura de forma coordinada la base SQLite y los archivos uploads.

    Valida el ZIP y sus rutas antes de extraer. Crea primero un respaldo
    integral del estado actual. Si la restauración de SQLite falla, recupera
    el directorio de uploads anterior. Devuelve la ruta del respaldo integral
    previo a la restauración.
    """
    if not os.path.isfile(archivo_zip):
        raise ValueError('No se encontró el archivo de respaldo integral.')
    if not db_path or not os.path.isfile(db_path):
        raise ValueError('No se encontró la base de datos activa.')

    static_dir = os.path.dirname(os.path.abspath(uploads_dir))
    os.makedirs(static_dir, exist_ok=True)
    with zipfile.ZipFile(archivo_zip, 'r') as paquete, \
            tempfile.TemporaryDirectory(prefix='.restore_megaprint_', dir=static_dir) as temporal:
        if paquete.testzip() is not None:
            raise ValueError('El archivo ZIP está dañado.')
        nombres = paquete.namelist()
        if len(nombres) > 20000:
            raise ValueError('El respaldo contiene demasiados archivos.')
        total_descomprimido = sum(info.file_size for info in paquete.infolist())
        if total_descomprimido > 2 * 1024 * 1024 * 1024:
            raise ValueError('El respaldo supera el límite de tamaño permitido (2 GB).')
        for nombre in nombres:
            normalizado = nombre.replace('\\', '/')
            ruta = PurePosixPath(normalizado)
            if not ruta.parts or ruta.is_absolute() or '..' in ruta.parts or ':' in ruta.parts[0]:
                raise ValueError('El respaldo contiene una ruta no permitida.')
            if normalizado not in ('manifest.json', 'database/taller.db') and not normalizado.startswith('uploads/'):
                raise ValueError('El respaldo contiene un elemento no reconocido.')

        try:
            manifiesto = json.loads(paquete.read('manifest.json').decode('utf-8'))
        except (KeyError, ValueError, UnicodeDecodeError) as exc:
            raise ValueError('El manifiesto del respaldo no es válido.') from exc
        if manifiesto.get('formato') != 'SGMegaPrintLab-backup-completo' or manifiesto.get('version') != 1:
            raise ValueError('El formato o la versión del respaldo no son compatibles.')

        db_temporal = os.path.join(temporal, 'taller.db')
        uploads_temporal = os.path.join(temporal, 'uploads')
        os.makedirs(uploads_temporal, exist_ok=True)
        try:
            with paquete.open('database/taller.db') as origen, open(db_temporal, 'wb') as destino:
                shutil.copyfileobj(origen, destino)
        except KeyError as exc:
            raise ValueError('El respaldo no contiene la base de datos.') from exc

        cantidad_uploads = 0
        for info in paquete.infolist():
            nombre = info.filename.replace('\\', '/')
            if not nombre.startswith('uploads/') or info.is_dir():
                continue
            partes = PurePosixPath(nombre).parts[1:]
            destino = os.path.join(uploads_temporal, *partes)
            os.makedirs(os.path.dirname(destino), exist_ok=True)
            with paquete.open(info) as origen, open(destino, 'wb') as salida:
                shutil.copyfileobj(origen, salida)
            cantidad_uploads += 1

        valido, mensaje = validar_sqlite(db_temporal)
        if not valido:
            raise ValueError('La base de datos del respaldo no es válida: ' + mensaje)
        if cantidad_uploads != int(manifiesto.get('cantidad_archivos_uploads', -1)):
            raise ValueError('La cantidad de archivos no coincide con el manifiesto.')

        # Guardar una copia integral del estado actual antes de tocarlo.
        seguridad_integral = crear_backup_completo(db_path, backup_dir, uploads_dir)
        uploads_anterior = os.path.join(temporal, 'uploads_anterior')
        existia_uploads = os.path.isdir(uploads_dir)
        try:
            if existia_uploads:
                os.replace(uploads_dir, uploads_anterior)
            os.replace(uploads_temporal, uploads_dir)
            restaurar_backup(db_path, db_temporal, backup_dir, desconectar=desconectar)
        except Exception:
            if os.path.isdir(uploads_dir):
                shutil.rmtree(uploads_dir, ignore_errors=True)
            if existia_uploads and os.path.isdir(uploads_anterior):
                os.replace(uploads_anterior, uploads_dir)
            raise
        if existia_uploads and os.path.isdir(uploads_anterior):
            shutil.rmtree(uploads_anterior)

    return seguridad_integral
