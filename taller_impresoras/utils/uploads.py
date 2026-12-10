"""Validación de archivos subidos por contenido real (magic bytes).

Confiar solo en la extensión permite subir un script PHP/HTML renombrado a
``.png``. Aquí se comprueba la firma binaria y se normaliza la extensión que
se usará en disco.
"""
import os

# Firma -> extensión canónica.
_FIRMAS = (
    (b'\x89PNG\r\n\x1a\n', 'png'),
    (b'\xff\xd8\xff', 'jpg'),
    (b'GIF87a', 'gif'),
    (b'GIF89a', 'gif'),
)

_EXTENSIONES_PERMITIDAS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
_MAX_CABECERA = 16


def _extension(nombre):
    return os.path.splitext(nombre or '')[1].lstrip('.').lower()


def validar_imagen(stream, nombre_archivo):
    """Valida que ``stream`` contenga una imagen raster permitida.

    Devuelve ``(valido, extension_canonica, mensaje)``. El stream se rebobina
    para que el llamador pueda guardarlo después.
    """
    extension = _extension(nombre_archivo)
    if extension not in _EXTENSIONES_PERMITIDAS:
        return False, None, 'Formato no permitido (use PNG, JPG, GIF o WebP).'

    try:
        cabecera = stream.read(_MAX_CABECERA)
        stream.seek(0)
    except Exception:
        return False, None, 'No se pudo leer el archivo.'

    if not cabecera:
        return False, None, 'El archivo está vacío.'

    for firma, canonica in _FIRMAS:
        if cabecera.startswith(firma):
            return True, canonica, ''

    if cabecera.startswith(b'RIFF') and cabecera[8:12] == b'WEBP':
        return True, 'webp', ''

    return False, None, 'El contenido del archivo no corresponde a una imagen válida.'
