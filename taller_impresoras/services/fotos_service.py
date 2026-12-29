"""Gestión de fotos de recepción y entrega de las órdenes.

Los archivos viven en ``static/uploads/ordenes/<orden_id>/`` y la base de
datos solo guarda la ruta relativa a ``static/``. Se valida el contenido real
(magic bytes) y se generan nombres aleatorios para evitar colisiones y rutas
controladas por el usuario.
"""
import os
import uuid

from flask import current_app

from models import db, OrdenFoto
from utils.uploads import validar_imagen

TIPOS_VALIDOS = OrdenFoto.TIPOS_VALIDOS
MAX_ARCHIVOS_POR_SUBIDA = 10
MAX_FOTOS_POR_TIPO = 30
MAX_BYTES_POR_FOTO = 8 * 1024 * 1024  # 8 MB


def _base_uploads():
    """Carpeta raíz de fotos.

    Por defecto ``instance/uploads``; las pruebas pueden apuntar a una carpeta
    temporal con la clave de configuración ``FOTOS_UPLOAD_DIR``.
    """
    return current_app.config.get('FOTOS_UPLOAD_DIR') or os.path.join(
        current_app.instance_path, 'uploads')


def _directorio_orden(orden_id):
    return os.path.join(_base_uploads(), 'ordenes', str(orden_id))


def _ruta_absoluta_segura(ruta_relativa):
    """Resuelve una ruta de foto dentro de la carpeta de subidas, sin escapes."""
    if not ruta_relativa:
        return None
    base = os.path.realpath(_base_uploads())
    relativa = ruta_relativa
    if relativa.startswith('uploads/'):
        relativa = relativa[len('uploads/'):]
    ruta = os.path.realpath(os.path.join(base, relativa))
    if ruta != base and not ruta.startswith(base + os.sep):
        return None
    return ruta


def _tamano_stream(stream):
    try:
        actual = stream.tell()
        stream.seek(0, os.SEEK_END)
        tamano = stream.tell()
        stream.seek(actual if actual >= 0 else 0)
        return tamano
    except Exception:
        try:
            stream.seek(0)
        except Exception:
            pass
        return None


def guardar_fotos(orden, archivos, tipo, usuario_id=None):
    """Guarda las fotos recibidas para ``orden``.

    Devuelve ``(guardadas, errores)``. ``guardadas`` es la lista de
    ``OrdenFoto`` añadidas a la sesión (sin commit todavía) y ``errores`` una
    lista de mensajes legibles para mostrar al usuario.
    """
    if tipo not in TIPOS_VALIDOS:
        return [], ['Tipo de foto no válido.']

    archivos = [archivo for archivo in (archivos or []) if archivo and archivo.filename]
    if not archivos:
        return [], ['No se seleccionó ninguna foto.']

    if len(archivos) > MAX_ARCHIVOS_POR_SUBIDA:
        return [], [f'Solo se pueden subir {MAX_ARCHIVOS_POR_SUBIDA} fotos a la vez.']

    existentes = sum(1 for foto in orden.fotos if foto.tipo == tipo)
    disponible = MAX_FOTOS_POR_TIPO - existentes
    if disponible <= 0:
        return [], [f'Esta orden ya alcanzó el máximo de {MAX_FOTOS_POR_TIPO} '
                    f'fotos de {_etiqueta_tipo(tipo)}.']

    directorio = _directorio_orden(orden.id)
    try:
        os.makedirs(directorio, exist_ok=True)
    except OSError:
        return [], ['No se pudo preparar la carpeta de fotos.']

    guardadas = []
    errores = []
    rutas_creadas = []

    for archivo in archivos[:disponible]:
        valido, extension, mensaje = validar_imagen(archivo.stream, archivo.filename)
        if not valido:
            errores.append(f'{archivo.filename}: {mensaje}')
            continue

        tamano = _tamano_stream(archivo.stream)
        if tamano is not None and tamano > MAX_BYTES_POR_FOTO:
            errores.append(f'{archivo.filename}: supera el límite de 8 MB.')
            continue

        nombre = f'{tipo}_{uuid.uuid4().hex}.{extension}'
        ruta_fisica = os.path.join(directorio, nombre)
        try:
            archivo.save(ruta_fisica)
        except OSError:
            errores.append(f'{archivo.filename}: no se pudo guardar.')
            continue

        ruta_relativa = f'uploads/ordenes/{orden.id}/{nombre}'
        foto = OrdenFoto(
            orden_id=orden.id,
            tipo=tipo,
            nombre_archivo=ruta_relativa,
            usuario_id=usuario_id,
        )
        db.session.add(foto)
        guardadas.append(foto)
        rutas_creadas.append(ruta_fisica)

    if len(archivos) > disponible:
        errores.append(f'Solo se guardaron {disponible} foto(s): se alcanzó '
                       f'el máximo de {MAX_FOTOS_POR_TIPO} por tipo.')

    # Si no se pudo guardar ninguna, no dejes archivos ni carpetas vacías.
    if not guardadas:
        for ruta in rutas_creadas:
            try:
                os.remove(ruta)
            except OSError:
                pass
        try:
            if os.path.isdir(directorio) and not os.listdir(directorio):
                os.rmdir(directorio)
        except OSError:
            pass
        return [], errores or ['No se pudo guardar ninguna foto.']

    return guardadas, errores


def _etiqueta_tipo(tipo):
    return 'recepción' if tipo == 'recepcion' else 'entrega'


def eliminar_archivo(foto):
    """Borra del disco el archivo de una foto (no toca la base de datos)."""
    ruta = _ruta_absoluta_segura(foto.nombre_archivo)
    if not ruta:
        return False
    try:
        os.remove(ruta)
        return True
    except FileNotFoundError:
        return False
    except OSError:
        return False


def eliminar_archivos_orden(orden):
    """Borra todos los archivos de fotos de una orden antes de eliminarla."""
    for foto in list(orden.fotos):
        eliminar_archivo(foto)
    try:
        directorio = _directorio_orden(orden.id)
        if os.path.isdir(directorio) and not os.listdir(directorio):
            os.rmdir(directorio)
    except OSError:
        pass
