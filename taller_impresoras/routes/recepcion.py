"""Panel operativo de recepción: entradas, seguimiento y entregas."""
from flask import Blueprint, render_template, request, abort
from models import Orden, Cliente, Dispositivo
from routes.decorators import rol_requerido

recepcion_bp = Blueprint('recepcion', __name__, template_folder='../templates')


@recepcion_bp.route('/')
@rol_requerido(['recepcion'])
def index():
    """Vista simplificada; no muestra diagnóstico, notas internas ni importes."""
    estado = (request.args.get('estado') or '').strip()
    busqueda = (request.args.get('busqueda') or '').strip()
    query = Orden.query
    if estado:
        query = query.filter(Orden.estado == estado)
    if busqueda:
        query = query.join(Cliente).outerjoin(Orden.dispositivo).filter(
            Orden.numero_orden.ilike(f'%{busqueda}%') |
            Cliente.nombre.ilike(f'%{busqueda}%') |
            Cliente.telefono.ilike(f'%{busqueda}%') |
            Dispositivo.modelo.ilike(f'%{busqueda}%') |
            Dispositivo.numero_serie.ilike(f'%{busqueda}%')
        )
    ordenes = query.order_by(Orden.fecha_entrada.desc(), Orden.id.desc()).limit(100).all()
    estados_activos = ('Recibido', 'En diagnostico', 'Esperando piezas', 'En reparacion', 'Listo para entregar')
    return render_template(
        'recepcion/index.html', ordenes=ordenes, estado_seleccionado=estado,
        busqueda=busqueda, total_pendientes=Orden.query.filter(Orden.estado.in_(estados_activos)).count(),
        total_listas=Orden.query.filter_by(estado='Listo para entregar').count(),
        total_entregadas=Orden.query.filter_by(estado='Entregado').count(),
        total_recibidas=Orden.query.filter_by(estado='Recibido').count(),
    )


@recepcion_bp.route('/entrega/<int:id>')
@rol_requerido(['recepcion'])
def preparar_entrega(id):
    """Pantalla de comprobación para la entrega física al cliente."""
    orden = Orden.query.filter_by(id=id).first_or_404()
    if orden.estado != 'Listo para entregar':
        abort(404)
    return render_template('recepcion/entrega.html', orden=orden)
