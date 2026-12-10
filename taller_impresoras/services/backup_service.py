"""Servicio de respaldos SQLite.

Centraliza la creación, verificación y rotación de copias para que la
interfaz web (``routes/backup.py``) y el comando ``flask backup-auto`` usen
exactamente la misma lógica.

Todas las copias se hacen con la API ``sqlite3.Connection.backup``, que es
consistente aunque la aplicación tenga conexiones abiertas, y se verifican
con ``PRAGMA integrity_check`` antes de darlas por buenas.
"""
import os
import sqlite3
from datetime import datetime

# Tablas mínimas que debe contener cualquier respaldo válido de este sistema.
TABLAS_REQUERIDAS = {'usuarios', 'clientes', 'ordenes', 'configuracion'}
PREFIJO_BACKUP = 'taller_backup_'
PREFIJO_AUTO = 'taller_auto_backup_'
PREFIJOS = (PREFIJO_BACKUP, PREFIJO_AUTO)


def copiar_sqlite(origen, destino):
    """Copia consistente usando la API de backup de SQLite."""
    with sqlite3.connect(origen) as con_origen, \
            sqlite3.connect(destino) as con_destino:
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
