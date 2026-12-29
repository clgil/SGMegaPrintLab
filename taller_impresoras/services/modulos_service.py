"""Registro central de módulos opcionales del taller."""
from models import Configuracion, db


MODULOS = {
    'presupuestos': {
        'nombre': 'Presupuestos y aprobación',
        'descripcion': 'Emisión de presupuestos por versión y registro de la aprobación del cliente.',
        'icono': 'receipt',
    },
    'pagos': {
        'nombre': 'Pagos y saldos',
        'descripcion': 'Registro de cobros parciales, anulaciones y saldo pendiente por orden.',
        'icono': 'cash-coin',
    },
    'reservas_piezas': {
        'nombre': 'Solicitudes y reservas de piezas',
        'descripcion': 'Permite solicitar piezas, reservar existencias y confirmar su consumo desde una orden.',
        'icono': 'boxes',
    },
}


def modulo_habilitado(clave):
    """Los módulos nuevos o sin configuración permanecen habilitados por defecto."""
    if clave not in MODULOS:
        return False
    registro = db.session.get(Configuracion, 'modulo_' + clave)
    if registro is None:
        return True
    return str(registro.valor).strip().lower() in ('1', 'true', 'si', 'sí', 'on', 'enabled')


def obtener_modulos():
    return {clave: modulo_habilitado(clave) for clave in MODULOS}


def guardar_modulos(form):
    """Guarda exclusivamente claves incluidas en el catálogo permitido."""
    if form.get('modulo_reservas_piezas') != '1':
        from sqlalchemy import func
        from models import ReservaPieza
        activas = db.session.query(func.count(ReservaPieza.id)).filter(
            ReservaPieza.estado.in_(('solicitada', 'reservada'))).scalar() or 0
        if activas:
            raise ValueError(
                f'No se puede desactivar Reservas de piezas: hay {activas} solicitudes o reservas pendientes. Atiéndelas o libéralas primero.')
    for clave in MODULOS:
        valor = '1' if form.get('modulo_' + clave) == '1' else '0'
        registro = db.session.get(Configuracion, 'modulo_' + clave)
        if registro is None:
            db.session.add(Configuracion(clave='modulo_' + clave, valor=valor))
        else:
            registro.valor = valor
    db.session.commit()
    return obtener_modulos()
