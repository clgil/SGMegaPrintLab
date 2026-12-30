"""
Rutas de gestión de órdenes de reparación para el Sistema de Gestión de Taller de Impresoras
Adaptado a la realidad cubana - Junio 2026

Este es el módulo principal del sistema, maneja el ciclo completo de las órdenes
"""
from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify, send_file, abort
from flask_login import current_user
from models import (db, Orden, OrdenFoto, Cliente, Dispositivo, Tecnico, Pieza,
                    Presupuesto, PagoOrden, Configuracion, OrdenNota)
from models import parsear_fecha_form, fecha_input, datetime_input
from datetime import date, datetime
from decimal import Decimal
from routes.decorators import rol_requerido
from routes.modulos import modulo_requerido
from services.modulos_service import modulo_habilitado
import json
import os
from sqlalchemy.exc import IntegrityError
from services import fotos_service
from services.inventario_service import (actualizar_piezas_orden,
                                         preparar_eliminacion_orden,
                                         StockInsuficiente)
from services.reservas_service import (solicitar_pieza, reservar_solicitud,
    consumir_reserva, liberar_reserva, disponibilidad_pieza,
    liberar_reservas_orden)
from services.orden_historial_service import obtener_historial_estados
from services.presupuesto_service import (crear_presupuesto, items_desde_orden,
                                          dinero, lineas_coinciden_con_orden)
from services.pagos_service import resumen_financiero_orden, importe_positivo
from services.orden_estado_service import (descripcion_transicion,
                                           estados_permitidos,
                                           transicion_valida)

ordenes_bp = Blueprint('ordenes', __name__, template_folder='../templates')

# Lista blanca de estados permitidos. Cualquier otro valor enviado por el
# cliente se rechaza (antes se guardaba literalmente, p. ej. "HACKEADO").
ESTADOS_VALIDOS = [
    'Recibido', 'En diagnostico', 'Esperando piezas', 'En reparacion',
    'Listo para entregar', 'Entregado', 'Cancelado',
]


def _obtener_orden_accesible(id):
    query = Orden.query.filter_by(id=id)
    if current_user.rol == 'tecnico':
        if not current_user.tecnico_id:
            abort(404)
        query = query.filter_by(tecnico_id=current_user.tecnico_id)
    return query.first_or_404()


def _guardar_fotos_subidas(orden, archivos, tipo):
    """Guarda fotos recibidas desde un formulario y avisa por flash.

    No interrumpe la operación principal (crear/editar la orden): si una
    foto falla, la orden se guarda igual y el usuario ve el motivo.
    """
    archivos = [archivo for archivo in (archivos or []) if archivo and archivo.filename]
    if not archivos:
        return 0

    guardadas, errores = fotos_service.guardar_fotos(
        orden, archivos, tipo, getattr(current_user, 'id', None))

    if guardadas:
        try:
            db.session.commit()
        except Exception:
            db.session.rollback()
            for foto in guardadas:
                fotos_service.eliminar_archivo(foto)
            flash('No se pudieron guardar las fotos de la orden.', 'danger')
            return 0
        etiqueta = 'recepción' if tipo == 'recepcion' else 'entrega'
        flash(f'{len(guardadas)} foto(s) de {etiqueta} guardada(s).', 'success')
    else:
        db.session.rollback()

    for error in errores:
        flash(error, 'warning' if guardadas else 'danger')
    return len(guardadas)


def generar_numero_orden():
    """Genera número de orden único con formato OT-AA-0001"""
    anio = datetime.now().year % 100  # Últimos 2 dígitos del año
    ultima_orden = Orden.query.filter(Orden.numero_orden.like(f'OT-{anio:02d}-%')).order_by(Orden.id.desc()).first()
    
    if ultima_orden:
        try:
            ultimo_numero = int(ultima_orden.numero_orden.split('-')[2])
            nuevo_numero = ultimo_numero + 1
        except:
            nuevo_numero = 1
    else:
        nuevo_numero = 1
    
    return f'OT-{anio:02d}-{nuevo_numero:04d}'


@ordenes_bp.route('/')
@rol_requerido(['administrador', 'tecnico'])
def index():
    """Listado de órdenes con filtros por estado"""
    pagina = request.args.get('pagina', 1, type=int)
    estado = request.args.get('estado', '')
    cliente_id = request.args.get('cliente_id', type=int)
    busqueda = request.args.get('busqueda', '')
    
    query = Orden.query
    if current_user.rol == 'tecnico':
        if not current_user.tecnico_id:
            query = query.filter(db.false())
        else:
            query = query.filter_by(tecnico_id=current_user.tecnico_id)
    
    if estado:
        query = query.filter_by(estado=estado)
    
    if cliente_id:
        query = query.filter_by(cliente_id=cliente_id)
    
    if busqueda:
        # Búsqueda por número de orden o nombre de cliente
        query = query.join(Cliente).filter(
            (Orden.numero_orden.ilike(f'%{busqueda}%')) |
            (Cliente.nombre.ilike(f'%{busqueda}%'))
        )
    
    # Paginación de 20 registros
    ordenes_pagina = query.order_by(Orden.fecha_entrada.desc()).paginate(page=pagina, per_page=20, error_out=False)
    
    estados = ['Recibido', 'En diagnostico', 'Esperando piezas', 'En reparacion', 'Listo para entregar', 'Entregado', 'Cancelado']
    if current_user.rol == 'tecnico':
        clientes = (Cliente.query
                    .join(Orden, Orden.cliente_id == Cliente.id)
                    .filter(Orden.tecnico_id == current_user.tecnico_id, Cliente.activo == 1)
                    .distinct()
                    .order_by(Cliente.nombre)
                    .all()) if current_user.tecnico_id else []
    else:
        clientes = Cliente.query.filter_by(activo=1).order_by(Cliente.nombre).all()
    
    return render_template('ordenes/index.html', 
                         ordenes=ordenes_pagina, 
                         estados=estados,
                         estado_seleccionado=estado,
                         clientes=clientes,
                         cliente_seleccionado=cliente_id,
                         busqueda=busqueda,
                         pagina_actual=pagina)


@ordenes_bp.route('/nuevo', methods=['GET', 'POST'])
@rol_requerido(['administrador', 'recepcion'])
def nuevo():
    """Crear nueva orden de reparación"""
    if request.method == 'POST':
        cliente_id = request.form.get('cliente_id', type=int)
        dispositivo_id = request.form.get('dispositivo_id', type=int)
        problema_reportado = request.form.get('problema_reportado')
        tecnico_id = request.form.get('tecnico_id', type=int) if current_user.rol == 'administrador' else None
        if current_user.rol == 'tecnico':
            if not current_user.tecnico_id:
                flash('Tu cuenta aún no está vinculada a una ficha de técnico. Solicita al administrador que la configure.', 'warning')
                return redirect(url_for('dashboard'))
            tecnico_id = current_user.tecnico_id
        elif current_user.rol == 'recepcion':
            tecnico_id = None
        notas_cliente = request.form.get('notas_cliente')
        estado_fisico = (request.form.get('estado_fisico') or '').strip()
        accesorios_recibidos = (request.form.get('accesorios_recibidos') or '').strip()
        if len(estado_fisico) > 2000 or len(accesorios_recibidos) > 1000:
            flash('La descripción del estado o los accesorios supera el límite permitido.', 'warning')
            return redirect(url_for('ordenes.nuevo'))
        
        if not cliente_id or db.session.get(Cliente, cliente_id) is None:
            flash('Debe seleccionar un cliente válido', 'warning')
            return redirect(url_for('ordenes.nuevo'))
        if not problema_reportado:
            flash('El problema reportado es obligatorio', 'warning')
            return redirect(url_for('ordenes.nuevo'))

        if dispositivo_id:
            dispositivo = db.session.get(Dispositivo, dispositivo_id)
            if dispositivo is None or dispositivo.cliente_id != cliente_id:
                flash('El dispositivo seleccionado no pertenece al cliente', 'danger')
                return redirect(url_for('ordenes.nuevo'))

        if tecnico_id and db.session.get(Tecnico, tecnico_id) is None:
            tecnico_id = None
        
        # Parsear el input <input type="date"> a objeto date nativo
        try:
            fecha_prevista = parsear_fecha_form(request.form.get('fecha_prevista'), tipo='date')
        except ValueError as e:
            flash(f'Fecha prevista inválida: {e}', 'danger')
            return redirect(url_for('ordenes.nuevo'))
        
        numero_orden = generar_numero_orden()
        
        orden = Orden(
            numero_orden=numero_orden,
            cliente_id=cliente_id,
            dispositivo_id=dispositivo_id,
            problema_reportado=problema_reportado,
            tecnico_id=tecnico_id,
            fecha_prevista=fecha_prevista,
            estado='Recibido',
            notas_cliente=notas_cliente,
            fecha_entrada=date.today()  # objeto date nativo -> columna db.Date
        )
        
        db.session.add(orden)
        try:
            db.session.commit()
        except IntegrityError:
            # Carrera entre dos peticiones que generaron el mismo numero.
            # Reintentar una vez con un numero nuevo.
            db.session.rollback()
            orden.numero_orden = generar_numero_orden()
            db.session.add(orden)
            db.session.commit()
            numero_orden = orden.numero_orden

        # Datos de recepción como nota interna auditable, sin migrar el esquema
        # ni exponer observaciones internas en el portal del cliente.
        if estado_fisico or accesorios_recibidos:
            partes = ['[Ficha de recepción]']
            if estado_fisico:
                partes.append('Estado físico al recibir:\n' + estado_fisico)
            if accesorios_recibidos:
                partes.append('Accesorios recibidos:\n' + accesorios_recibidos)
            db.session.add(OrdenNota(orden_id=orden.id, texto='\n\n'.join(partes),
                                     usuario_id=current_user.id))
            db.session.commit()

        # Fotos del estado en que se recibe el equipo (el «antes»).
        _guardar_fotos_subidas(orden, request.files.getlist('fotos_recepcion'),
                               'recepcion')

        flash(f'Orden {numero_orden} creada correctamente', 'success')
        if current_user.rol == 'recepcion':
            return redirect(url_for('recepcion.index'))
        return redirect(url_for('ordenes.editar', id=orden.id))
    
    clientes = Cliente.query.filter_by(activo=1).order_by(Cliente.nombre).all()
    tecnicos = (Tecnico.query.filter_by(activo=1).order_by(Tecnico.nombre).all()
                if current_user.rol == 'administrador' else [])
    
    return render_template('ordenes/formulario.html', 
                         orden=None, 
                         clientes=clientes,
                         tecnicos=tecnicos,
                         fecha_input=fecha_input,
                         accion='Crear')


def _acciones_rapidas_orden(orden):
    """Acciones de avance válidas para el estado actual; Cancelar sigue en edición."""
    acciones = {
        'Recibido': [('En diagnostico', 'Iniciar diagnóstico', 'search')],
        'En diagnostico': [
            ('En diagnostico', 'Guardar diagnóstico', 'save'),
            ('Esperando piezas', 'Esperando piezas', 'hourglass-split'),
            ('En reparacion', 'Iniciar reparación', 'tools'),
            ('Listo para entregar', 'Marcar listo para entregar', 'box-seam'),
        ],
        'Esperando piezas': [
            ('Esperando piezas', 'Guardar diagnóstico', 'save'),
            ('En reparacion', 'Iniciar reparación', 'tools'),
        ],
        'En reparacion': [
            ('Esperando piezas', 'Esperando piezas', 'hourglass-split'),
            ('Listo para entregar', 'Marcar listo para entregar', 'box-seam'),
        ],
        'Listo para entregar': [
            ('En reparacion', 'Reabrir reparación', 'arrow-counterclockwise'),
            ('Entregado', 'Registrar entrega', 'check2-circle'),
        ],
    }
    permitidos = set(estados_permitidos(orden.estado))
    return [
        {'estado': estado, 'etiqueta': etiqueta, 'icono': icono}
        for estado, etiqueta, icono in acciones.get(orden.estado, [])
        if estado in permitidos
    ]


@ordenes_bp.route('/<int:id>/accion', methods=['POST'])
@rol_requerido(['administrador', 'tecnico', 'recepcion'])
def accion_rapida(id):
    """Avanza una orden desde el detalle sin abrir el formulario completo."""
    orden = _obtener_orden_accesible(id)
    estado_anterior = orden.estado
    nuevo_estado = (request.form.get('estado') or '').strip()
    observacion = (request.form.get('observacion') or '').strip()
    diagnostico_form = request.form.get('diagnostico')
    diagnostico_nuevo = diagnostico_form.strip() if diagnostico_form is not None else None

    acciones_validas = {item['estado'] for item in _acciones_rapidas_orden(orden)}
    if current_user.rol == 'recepcion':
        acciones_validas = {'Entregado'} if orden.estado == 'Listo para entregar' else set()
        if nuevo_estado == 'Entregado' and orden.estado == 'Listo para entregar' and (
                request.form.get('confirmacion_entrega') != 'on' or
                request.form.get('accesorios_devueltos') != 'on'):
            flash('Confirma la identidad del cliente y la comprobación de accesorios antes de cerrar la entrega.', 'warning')
            return redirect(url_for('recepcion.preparar_entrega', id=orden.id))
    if nuevo_estado not in acciones_validas or not transicion_valida(estado_anterior, nuevo_estado):
        flash('La acción solicitada no está disponible para el estado actual de la orden.', 'warning')
        return redirect(url_for('recepcion.index') if current_user.rol == 'recepcion' else url_for('ordenes.ver', id=orden.id) + '#acciones-rapidas')
    if len(observacion) > 1000:
        flash('La observación no puede superar 1000 caracteres.', 'danger')
        return redirect(url_for('ordenes.ver', id=orden.id) + '#acciones-rapidas')

    # Cierre técnico: no se permite preparar la entrega con piezas aún
    # solicitadas/reservadas ni sin confirmar las comprobaciones finales.
    checklist_cierre = (
        ('prueba_funcional', 'Prueba funcional completada'),
        ('calidad_impresion', 'Calidad de impresión comprobada'),
        ('limpieza_equipo', 'Equipo limpio y ensamblado'),
        ('accesorios', 'Accesorios y componentes verificados'),
        ('piezas_verificadas', 'Piezas utilizadas y consumos revisados'),
    )
    if nuevo_estado == 'Listo para entregar':
        if any(request.form.get(campo) != 'on' for campo, _ in checklist_cierre):
            flash('Completa todos los puntos de la inspección final antes de marcar la orden como lista para entregar.', 'warning')
            return redirect(url_for('ordenes.ver', id=orden.id) + '#acciones-rapidas')
        from models import ReservaPieza
        pendientes = ReservaPieza.query.filter(
            ReservaPieza.orden_id == orden.id,
            ReservaPieza.estado.in_(('solicitada', 'reservada'))
        ).count()
        if pendientes:
            flash('Hay piezas solicitadas o reservadas sin confirmar su uso o liberación. Resuelve esas piezas antes del cierre.', 'warning')
            return redirect(url_for('ordenes.ver', id=orden.id) + '#piezas-reservadas')

    if nuevo_estado in ('Esperando piezas', 'En reparacion', 'Listo para entregar', 'Entregado'):
        diagnostico_final = diagnostico_nuevo or (orden.diagnostico or '').strip()
        if not diagnostico_final:
            flash('Completa el diagnóstico técnico antes de solicitar piezas, iniciar o cerrar la reparación.', 'warning')
            return redirect(url_for('ordenes.ver', id=orden.id) + '#acciones-rapidas')

    # Guardar/actualizar el diagnóstico sin cambiar de etapa no debe exigir
    # aprobación: la aprobación se requiere al comenzar el trabajo facturable
    # o marcarlo listo/entregado, no para documentar el diagnóstico.
    if (modulo_habilitado('presupuestos') and nuevo_estado != estado_anterior and
            nuevo_estado in ('En reparacion', 'Listo para entregar', 'Entregado')):
        presupuesto = Presupuesto.query.filter_by(orden_id=orden.id).order_by(
            Presupuesto.version.desc()).first()
        if presupuesto and presupuesto.estado != 'aprobado':
            flash('Antes de iniciar la reparación o cerrar la orden, el último presupuesto debe estar aprobado por el cliente.', 'warning')
            return redirect(url_for('ordenes.ver', id=orden.id) + '#presupuesto')

    ahora = datetime.now()
    if diagnostico_nuevo:
        orden.diagnostico = diagnostico_nuevo
    orden.estado = nuevo_estado
    if nuevo_estado == 'En reparacion' and not orden.fecha_inicio_reparacion:
        orden.fecha_inicio_reparacion = ahora
    if nuevo_estado in ('Listo para entregar', 'Entregado') and not orden.fecha_fin_reparacion:
        orden.fecha_fin_reparacion = ahora
    if nuevo_estado == 'Entregado':
        liberar_reservas_orden(orden, current_user.id, 'Orden entregada')
        orden.fecha_entrega = date.today()
        if orden.garantia_meses:
            orden.activar_garantia_desde_entrega()
        else:
            orden.fecha_fin_garantia = None

    if nuevo_estado == 'Listo para entregar':
        resumen_checklist = '\n'.join('✓ ' + etiqueta for _, etiqueta in checklist_cierre)
        db.session.add(OrdenNota(
            orden_id=orden.id,
            texto='[Inspección final de entrega]\n' + resumen_checklist,
            usuario_id=current_user.id))
    if observacion:
        db.session.add(OrdenNota(
            orden_id=orden.id, texto=f'[{estado_anterior} → {nuevo_estado}] {observacion}',
            usuario_id=current_user.id))
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        flash('No se pudo actualizar la orden. Inténtalo nuevamente.', 'danger')
        return redirect(url_for('ordenes.ver', id=orden.id) + '#acciones-rapidas')

    flash(f'Orden actualizada: {nuevo_estado}.', 'success')
    if current_user.rol == 'recepcion':
        return redirect(url_for('recepcion.index'))
    return redirect(url_for('ordenes.ver', id=orden.id) + '#acciones-rapidas')


@ordenes_bp.route('/<int:id>/registro-tecnico', methods=['POST'])
@rol_requerido(['administrador', 'tecnico'])
def registrar_intervencion_tecnica(id):
    """Guarda diagnóstico y bitácora de trabajo sin alterar el estado ni el inventario."""
    orden = _obtener_orden_accesible(id)
    if orden.estado in ('Entregado', 'Cancelado'):
        flash('No se pueden añadir intervenciones a una orden cerrada.', 'warning')
        return redirect(url_for('ordenes.ver', id=orden.id) + '#registro-tecnico')

    diagnostico = (request.form.get('diagnostico') or '').strip()
    trabajo = (request.form.get('trabajo_realizado') or '').strip()
    if len(diagnostico) > 4000 or len(trabajo) > 4000:
        flash('El diagnóstico y el registro de trabajo admiten hasta 4000 caracteres cada uno.', 'danger')
        return redirect(url_for('ordenes.ver', id=orden.id) + '#registro-tecnico')
    if not diagnostico and not trabajo:
        flash('Escribe el diagnóstico o describe el trabajo realizado antes de guardar.', 'warning')
        return redirect(url_for('ordenes.ver', id=orden.id) + '#registro-tecnico')

    if diagnostico:
        orden.diagnostico = diagnostico
    partes = ['[Registro técnico]']
    if trabajo:
        partes.append('Trabajo realizado / pruebas:\n' + trabajo)
    if diagnostico:
        partes.append('Diagnóstico actualizado:\n' + diagnostico)
    db.session.add(OrdenNota(orden_id=orden.id, texto='\n\n'.join(partes), usuario_id=current_user.id))
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        flash('No se pudo guardar el registro técnico. Inténtalo nuevamente.', 'danger')
        return redirect(url_for('ordenes.ver', id=orden.id) + '#registro-tecnico')

    flash('Registro técnico guardado. El estado y el inventario no fueron modificados.', 'success')
    return redirect(url_for('ordenes.ver', id=orden.id) + '#notas-seguimiento')


@ordenes_bp.route('/ver/<int:id>')
@rol_requerido(['administrador', 'tecnico'])
def ver(id):
    """Ver detalle completo de una orden"""
    orden = _obtener_orden_accesible(id)
    presupuesto_actual = (Presupuesto.query.filter_by(orden_id=orden.id).order_by(
        Presupuesto.version.desc()).first() if modulo_habilitado('presupuestos') else None)
    piezas_catalogo = Pieza.query.order_by(Pieza.nombre).all() if modulo_habilitado('reservas_piezas') else []
    disponibilidad_piezas = {pieza.id: disponibilidad_pieza(pieza) for pieza in piezas_catalogo}
    return render_template('ordenes/detalle.html', orden=orden,
                           presupuesto_actual=presupuesto_actual,
                           piezas_catalogo=piezas_catalogo,
                           disponibilidad_piezas=disponibilidad_piezas,
                           historial_estados=obtener_historial_estados(orden.id),
                           acciones_rapidas=_acciones_rapidas_orden(orden),
                           resumen_pagos=resumen_financiero_orden(orden) if modulo_habilitado('pagos') else None,
                           fecha_input=fecha_input,
                           datetime_input=datetime_input)


@ordenes_bp.route('/<int:id>/pagos', methods=['POST'])
@rol_requerido(['administrador'])
@modulo_requerido('pagos')
def registrar_pago(id):
    """Registra un cobro parcial o total usando la moneda del importe aprobado."""
    orden = _obtener_orden_accesible(id)
    resumen = resumen_financiero_orden(orden)
    metodo = request.form.get('metodo')
    referencia = (request.form.get('referencia') or '').strip()
    try:
        monto = importe_positivo(request.form.get('monto'))
        if not resumen['habilitado']:
            raise ValueError(resumen['motivo'] or 'No se puede registrar el pago.')
        if metodo not in PagoOrden.METODOS:
            raise ValueError('Selecciona un método de pago válido.')
        if len(referencia) > 120:
            raise ValueError('La referencia no puede superar 120 caracteres.')
        if monto > resumen['saldo']:
            raise ValueError(
                f'El pago supera el saldo pendiente de {resumen["moneda"]} '
                f'{resumen["saldo"]:.2f}.')
        pago = PagoOrden(
            orden_id=orden.id, presupuesto_id=resumen['presupuesto_id'],
            monto=monto, moneda=resumen['moneda'], metodo=metodo,
            referencia=referencia or None, recibido_en=datetime.now(),
            recibido_por_id=current_user.id, estado='activo',
        )
        db.session.add(pago)
        db.session.commit()
        flash(f'Pago de {pago.moneda} {pago.monto:.2f} registrado correctamente.', 'success')
    except ValueError as exc:
        db.session.rollback()
        flash(str(exc), 'danger')
    except Exception:
        db.session.rollback()
        raise
    return redirect(url_for('ordenes.ver', id=orden.id) + '#pagos')


@ordenes_bp.route('/pagos/<int:pago_id>/anular', methods=['POST'])
@rol_requerido(['administrador'])
@modulo_requerido('pagos')
def anular_pago(pago_id):
    """Anula un cobro conservando su importe y trazabilidad original."""
    pago = PagoOrden.query.get_or_404(pago_id)
    motivo = (request.form.get('motivo_anulacion') or '').strip()
    if pago.estado != 'activo':
        flash('Este pago ya está anulado.', 'warning')
    elif len(motivo) < 5 or len(motivo) > 500:
        flash('Explica el motivo de anulación (entre 5 y 500 caracteres).', 'danger')
    else:
        pago.estado = 'anulado'
        pago.anulado_en = datetime.now()
        pago.anulado_por_id = current_user.id
        pago.motivo_anulacion = motivo
        db.session.commit()
        flash('Pago anulado. El saldo pendiente se ha recalculado.', 'success')
    return redirect(url_for('ordenes.ver', id=pago.orden_id) + '#pagos')


@ordenes_bp.route('/<int:id>/fotos', methods=['POST'])
@rol_requerido(['administrador', 'tecnico', 'recepcion'])
def subir_fotos(id):
    """Sube fotos de recepción o entrega desde el detalle de la orden."""
    orden = _obtener_orden_accesible(id)
    tipo = request.form.get('tipo', 'recepcion')
    if current_user.rol == 'recepcion' and (tipo != 'entrega' or orden.estado != 'Listo para entregar'):
        flash('Recepción solo puede adjuntar fotos de entrega cuando el equipo está listo.', 'warning')
        return redirect(url_for('recepcion.index'))
    if tipo not in OrdenFoto.TIPOS_VALIDOS:
        flash('Tipo de foto no válido.', 'danger')
        return redirect(url_for('recepcion.index') if current_user.rol == 'recepcion' else url_for('ordenes.ver', id=orden.id) + '#fotos')

    _guardar_fotos_subidas(orden, request.files.getlist('fotos'), tipo)
    return redirect(url_for('recepcion.preparar_entrega', id=orden.id) if current_user.rol == 'recepcion' else url_for('ordenes.ver', id=orden.id) + '#fotos')


@ordenes_bp.route('/fotos/<int:foto_id>/eliminar', methods=['POST'])
@rol_requerido(['administrador', 'tecnico'])
def eliminar_foto(foto_id):
    """Elimina una foto de la orden y su archivo en disco."""
    foto = OrdenFoto.query.get_or_404(foto_id)
    orden = _obtener_orden_accesible(foto.orden_id)
    orden_id = orden.id
    fotos_service.eliminar_archivo(foto)
    db.session.delete(foto)
    db.session.commit()
    flash('Foto eliminada.', 'info')
    return redirect(url_for('ordenes.ver', id=orden_id) + '#fotos')


@ordenes_bp.route('/<int:id>/presentacion')
@rol_requerido(['administrador', 'tecnico'])
def presentacion(id):
    """Vista limpia «antes / después» para preparar contenido de redes."""
    orden = _obtener_orden_accesible(id)
    from models import Configuracion
    config = {c.clave: c.valor for c in Configuracion.query.all()}
    return render_template('ordenes/presentacion.html', orden=orden,
                           config=config)


@ordenes_bp.route('/editar/<int:id>', methods=['GET', 'POST'])
@rol_requerido(['administrador', 'tecnico'])
def editar(id):
    """Editar orden de reparación - formulario completo con piezas y mano de obra
    
    Workflow de estados y gestión de inventario:
    1. Recibido → En diagnostico → Esperando piezas → En reparacion → Listo para entregar → Entregado
    2. Las piezas se descuentan del inventario INMEDIATAMENTE al ser agregadas a la orden
    3. Si se edita una orden y se eliminan piezas, estas se devuelven al stock
    4. Si se cancela o elimina la orden, todas las piezas se devuelven al stock
    """
    orden = _obtener_orden_accesible(id)
    
    if request.method == 'POST':
        # PASO 1: Capturar el estado actual ANTES de hacer cambios
        estado_anterior = orden.estado

        # PASO 2: Validar datos basicos y relaciones
        cliente_id = request.form.get('cliente_id', type=int)
        if not cliente_id or db.session.get(Cliente, cliente_id) is None:
            flash('Debe seleccionar un cliente valido', 'danger')
            return redirect(url_for('ordenes.editar', id=orden.id))

        nuevo_estado = request.form.get('estado')
        if nuevo_estado not in ESTADOS_VALIDOS:
            flash('Estado de orden no valido', 'danger')
            return redirect(url_for('ordenes.editar', id=orden.id))

        # Lista blanca + máquina de estados: evita saltos incoherentes
        # (p. ej. Recibido -> Entregado) y cambios desde estados terminales.
        if not transicion_valida(estado_anterior, nuevo_estado):
            flash(descripcion_transicion(estado_anterior, nuevo_estado), 'danger')
            return redirect(url_for('ordenes.editar', id=orden.id))
        if nuevo_estado == 'Listo para entregar' and estado_anterior != nuevo_estado:
            flash('Para marcar la orden como lista, utiliza la inspección final del detalle de la orden.', 'warning')
            return redirect(url_for('ordenes.ver', id=orden.id) + '#acciones-rapidas')
        if modulo_habilitado('presupuestos') and nuevo_estado != estado_anterior and nuevo_estado in (
                'En reparacion', 'Listo para entregar', 'Entregado'):
            presupuesto_actual = Presupuesto.query.filter_by(orden_id=orden.id).order_by(
                Presupuesto.version.desc()).first()
            if presupuesto_actual and presupuesto_actual.estado != 'aprobado':
                flash('No se puede iniciar la reparación: el último presupuesto debe estar aprobado por el cliente.', 'warning')
                return redirect(url_for('ordenes.editar', id=orden.id))

        dispositivo_id = request.form.get('dispositivo_id', type=int)
        if dispositivo_id:
            dispositivo = db.session.get(Dispositivo, dispositivo_id)
            if not dispositivo or dispositivo.cliente_id != cliente_id:
                flash('El dispositivo seleccionado no pertenece al cliente', 'danger')
                return redirect(url_for('ordenes.editar', id=orden.id))

        tecnico_id = request.form.get('tecnico_id', type=int)
        if current_user.rol == 'tecnico':
            tecnico_id = current_user.tecnico_id
        elif tecnico_id and db.session.get(Tecnico, tecnico_id) is None:
            tecnico_id = None

        try:
            fecha_prevista = parsear_fecha_form(request.form.get('fecha_prevista'), tipo='date')
        except ValueError as e:
            flash('Fecha prevista invalida: ' + str(e), 'danger')
            return redirect(url_for('ordenes.editar', id=orden.id))

        try:
            mano_obra_costo = float(request.form.get('mano_obra_costo') or 0)
        except (TypeError, ValueError):
            mano_obra_costo = 0.0
        if mano_obra_costo < 0:
            mano_obra_costo = 0.0

        try:
            garantia_meses = int(request.form.get('garantia_meses', orden.garantia_meses or 0) or 0)
        except (TypeError, ValueError):
            flash('La duración de la garantía debe ser un número entero de meses.', 'danger')
            return redirect(url_for('ordenes.editar', id=orden.id))
        if garantia_meses < 0 or garantia_meses > 60:
            flash('La garantía debe estar entre 0 y 60 meses.', 'danger')
            return redirect(url_for('ordenes.editar', id=orden.id))

        # PASO 3: Parsear y validar las piezas enviadas como JSON
        try:
            piezas_data = json.loads(request.form.get('piezas_usadas') or '[]')
            if not isinstance(piezas_data, list):
                raise ValueError('se esperaba una lista')
        except (ValueError, TypeError):
            flash('Los datos de piezas enviados no son validos', 'danger')
            return redirect(url_for('ordenes.editar', id=orden.id))

        piezas_norm = []  # (pieza_id | None, cantidad, precio_unitario)
        for item in piezas_data:
            if not isinstance(item, dict):
                flash('Formato de pieza invalido', 'danger')
                return redirect(url_for('ordenes.editar', id=orden.id))
            try:
                pid_raw = item.get('id')
                pid = None if pid_raw in (None, '') else int(pid_raw)
                cantidad = float(item.get('cantidad', 1) or 0)
                precio_form = float(item.get('precio', 0) or 0)
            except (TypeError, ValueError):
                flash('Cantidad o precio de pieza invalido', 'danger')
                return redirect(url_for('ordenes.editar', id=orden.id))

            if cantidad <= 0:
                continue

            if pid is not None and pid >= 0:
                pieza = db.session.get(Pieza, pid)
                if pieza is None:
                    flash('La pieza con id ' + str(pid) + ' no existe', 'danger')
                    return redirect(url_for('ordenes.editar', id=orden.id))
                # El precio SIEMPRE se toma del catalogo en el servidor.
                precio = float(pieza.precio_venta or 0)
                piezas_norm.append((pid, cantidad, precio))
            else:
                # Pieza manual: no afecta inventario; se acepta el precio
                # informado (solo administrador/tecnico llegan aqui).
                piezas_norm.append((None, cantidad, max(precio_form, 0.0)))

        # Una aprobación solo cubre exactamente los conceptos y precios que
        # el cliente aceptó. Si se modifica el presupuesto económico, la
        # versión pendiente/aprobada deja de ser válida y debe emitirse otra.
        presupuesto_actual = (Presupuesto.query.filter_by(orden_id=orden.id).order_by(
            Presupuesto.version.desc()).first() if modulo_habilitado('presupuestos') else None)
        presupuesto_invalidado = False
        if presupuesto_actual and presupuesto_actual.estado in ('pendiente', 'aprobado'):
            coincide = lineas_coinciden_con_orden(
                orden, piezas_norm, request.form.get('mano_obra_desc'), mano_obra_costo)
            if not coincide:
                if (nuevo_estado != estado_anterior and nuevo_estado in
                        ('En reparacion', 'Listo para entregar', 'Entregado')):
                    flash('Los conceptos o importes cambiaron respecto al presupuesto aprobado. Guarda los cambios económicos sin avanzar de etapa, emite una nueva versión y espera su aprobación.', 'warning')
                    return redirect(url_for('ordenes.editar', id=orden.id))
                presupuesto_actual.estado = 'sustituido'
                presupuesto_invalidado = True

        # PASO 4: Actualizar datos basicos
        orden.cliente_id = cliente_id
        orden.dispositivo_id = dispositivo_id
        orden.problema_reportado = request.form.get('problema_reportado')
        orden.diagnostico = request.form.get('diagnostico')
        orden.estado = nuevo_estado
        orden.tecnico_id = tecnico_id
        orden.fecha_prevista = fecha_prevista
        orden.mano_obra_desc = request.form.get('mano_obra_desc')
        orden.mano_obra_costo = mano_obra_costo
        orden.notas_internas = request.form.get('notas_internas')
        orden.notas_cliente = request.form.get('notas_cliente')
        orden.garantia_meses = garantia_meses

        if orden.estado == 'Entregado' and not orden.fecha_entrega:
            orden.fecha_entrega = date.today()
        if orden.estado == 'En reparacion' and not orden.fecha_inicio_reparacion:
            orden.fecha_inicio_reparacion = datetime.now()
        if orden.estado in ('Listo para entregar', 'Entregado') and not orden.fecha_fin_reparacion:
            orden.fecha_fin_reparacion = datetime.now()
        if orden.estado == 'Entregado' and orden.fecha_entrega:
            if orden.garantia_meses:
                # Si se cambia la duración, recalcular desde la entrega real.
                orden.activar_garantia_desde_entrega()
            else:
                orden.fecha_fin_garantia = None

        # PASO 5: Actualizar piezas por diferencia. Si solo cambian notas,
        # técnico, fechas o estado, no se generan movimientos de inventario.
        total_piezas = 0.0
        try:
            total_piezas = actualizar_piezas_orden(
                orden, piezas_norm if nuevo_estado != 'Cancelado' else [],
                concepto='Ajuste de piezas por edición')
        except StockInsuficiente as exc:
            db.session.rollback()
            flash('No hay suficiente stock: ' + '; '.join(exc.errores), 'danger')
            return redirect(url_for('ordenes.editar', id=orden.id))
        except ValueError as exc:
            db.session.rollback()
            flash('Piezas inválidas: ' + str(exc), 'danger')
            return redirect(url_for('ordenes.editar', id=orden.id))

        # Al cerrar o cancelar la orden, las solicitudes y reservas no
        # consumidas se liberan automáticamente para devolver disponibilidad.
        if nuevo_estado in ('Entregado', 'Cancelado'):
            liberar_reservas_orden(
                orden, current_user.id,
                'Orden entregada' if nuevo_estado == 'Entregado' else 'Orden cancelada')

        # PASO 7: Total = piezas (solo si no esta cancelada) + mano de obra.
        # Una orden cancelada no debe facturar nada.
        if nuevo_estado == 'Cancelado':
            orden.costo_total = 0.0
        else:
            orden.costo_total = total_piezas + (mano_obra_costo or 0.0)

        # PASO 8: Guardar cambios
        db.session.commit()

        # Fotos de entrega subidas desde el formulario de edición (el «después»).
        _guardar_fotos_subidas(orden, request.files.getlist('fotos_entrega'),
                               'entrega')

        flash('Orden ' + str(orden.numero_orden) + ' actualizada correctamente', 'success')
        if presupuesto_invalidado:
            flash('El presupuesto anterior quedó sustituido porque cambiaron los conceptos o importes. Emite una nueva versión para obtener aprobación.', 'warning')
        return redirect(url_for('ordenes.ver', id=orden.id))

    clientes = Cliente.query.filter_by(activo=1).order_by(Cliente.nombre).all()
    tecnicos = Tecnico.query.filter_by(activo=1).order_by(Tecnico.nombre).all()
    dispositivos = Dispositivo.query.filter_by(cliente_id=orden.cliente_id).all() if orden.cliente_id else []
    
    # Preparar piezas usadas en formato JSON para el frontend
    piezas_usadas_json = json.dumps([{
        'id': op.pieza_id,
        'nombre': op.pieza_rel.nombre if op.pieza_rel else 'Pieza manual',
        'cantidad': op.cantidad,
        'precio': op.precio_unitario,
        'unidad': op.pieza_rel.unidad if op.pieza_rel else 'unidad'
    } for op in orden.piezas_usadas])
    
    return render_template('ordenes/formulario_edicion.html', 
                         orden=orden, 
                         clientes=clientes,
                         tecnicos=tecnicos,
                         fecha_input=fecha_input,
                         datetime_input=datetime_input,
                         dispositivos=dispositivos,
                         piezas_usadas_json=piezas_usadas_json,
                         estados_permitidos=estados_permitidos(orden.estado),
                         accion='Editar')


@ordenes_bp.route('/eliminar/<int:id>', methods=['POST'])
@rol_requerido(['administrador', 'tecnico'])
def eliminar(id):
    """Eliminar orden (solo si está en estado inicial)
    
    IMPORTANTE: Se muestra una confirmación JavaScript antes de ejecutar
    """
    orden = _obtener_orden_accesible(id)
    
    if orden.estado not in ['Recibido', 'Cancelado']:
        flash('Solo se pueden eliminar órdenes en estado "Recibido" o "Cancelado"', 'warning')
        return redirect(url_for('ordenes.index'))
    
    # Devolver piezas al stock, conservar movimientos y desvincular la orden
    # (con foreign_keys=ON un borrado directo rompería las FK).
    preparar_eliminacion_orden(orden)

    # Las fotos también se eliminan del disco (la BD lo hace por cascada).
    fotos_service.eliminar_archivos_orden(orden)

    db.session.delete(orden)
    db.session.commit()
    
    flash('Orden eliminada correctamente', 'info')
    return redirect(url_for('ordenes.index'))


@ordenes_bp.route('/imprimir/<int:id>')
@rol_requerido(['administrador', 'tecnico'])
def imprimir(id):
    """Vista para impresión de recibo/comprobante"""
    orden = _obtener_orden_accesible(id)
    
    # Obtener configuración del taller
    from models import Configuracion
    config = {}
    for c in Configuracion.query.all():
        config[c.clave] = c.valor
    
    return render_template('ordenes/imprimir.html', orden=orden, config=config,
                           historial_estados=obtener_historial_estados(orden.id))


@ordenes_bp.route('/descargar/<int:id>')
@rol_requerido(['administrador', 'tecnico'])
def descargar(id):
    """Descargar orden de reparación como PDF (servicio centralizado fpdf2)."""
    from services.pdf_service import pdf_service
    from models import Configuracion

    orden = _obtener_orden_accesible(id)

    # Configuración del taller para el membrete
    config = {}
    for c in Configuracion.query.all():
        config[c.clave] = c.valor

    historial_estados = obtener_historial_estados(orden.id)
    buffer = pdf_service.generar_recibo_orden(orden, config, historial_estados)
    if buffer is None:
        flash('No se pudo generar el PDF de la orden. Intente nuevamente.', 'danger')
        return redirect(url_for('ordenes.ver', id=id))

    nombre_archivo = f'recibo_{pdf_service.limpiar_nombre_archivo(orden.numero_orden)}.pdf'
    return send_file(
        buffer,
        mimetype='application/pdf',
        as_attachment=True,
        download_name=nombre_archivo
    )


@ordenes_bp.route('/api/dispositivos/<int:cliente_id>')
@rol_requerido(['administrador', 'tecnico', 'recepcion'])
def api_dispositivos(cliente_id):
    """API para obtener dispositivos de un cliente"""
    dispositivos = Dispositivo.query.filter_by(cliente_id=cliente_id).all()
    resultado = [{'id': d.id, 'texto': f'{d.marca} {d.modelo} - {d.tipo}'} for d in dispositivos]
    return jsonify(resultado)


@ordenes_bp.route('/api/piezas')
@rol_requerido(['administrador', 'tecnico'])
def api_piezas():
    """API para buscar piezas disponibles"""
    busqueda = request.args.get('q', '')
    query = Pieza.query.filter(Pieza.cantidad > 0)
    
    if busqueda:
        query = query.filter(Pieza.nombre.ilike(f'%{busqueda}%'))
    
    piezas = query.limit(50).all()
    
    resultado = [{
        'id': p.id,
        'texto': f'{p.nombre} (Stock: {p.cantidad} {p.unidad}) - ${p.precio_venta:.2f}',
        'precio': p.precio_venta,
        'unidad': p.unidad
    } for p in piezas]
    return jsonify(resultado)


@ordenes_bp.route('/api/ordenes/<int:orden_id>/piezas')
@rol_requerido(['administrador', 'tecnico'])
def api_orden_piezas(orden_id):
    # API para obtener las piezas de una orden
    orden = _obtener_orden_accesible(orden_id)
    resultado = [{
        'id': op.id,
        'pieza_id': op.pieza_id,
        'nombre': op.pieza_rel.nombre if op.pieza_rel else 'Pieza manual',
        'cantidad': op.cantidad,
        'costo_unitario': op.precio_unitario
    } for op in orden.piezas_usadas]
    return jsonify(resultado)




@ordenes_bp.route('/<int:id>/reingreso', methods=['GET', 'POST'])
@rol_requerido(['administrador', 'tecnico'])
def crear_reingreso(id):
    """Crear una nueva orden vinculada a una reparación con garantía vigente."""
    original = _obtener_orden_accesible(id)
    if original.estado != 'Entregado' or not original.garantia_vigente:
        flash('Solo se puede registrar un reingreso desde una orden entregada con garantía vigente.', 'warning')
        return redirect(url_for('ordenes.ver', id=original.id))
    if not original.dispositivo_id:
        flash('La orden original no tiene un dispositivo asociado; vincúlelo antes de crear el reingreso.', 'warning')
        return redirect(url_for('ordenes.editar', id=original.id))

    if request.method == 'POST':
        problema = (request.form.get('problema_reportado') or '').strip()
        if not problema:
            flash('Describa el problema por el que regresa el equipo.', 'warning')
            return redirect(url_for('ordenes.crear_reingreso', id=original.id))
        if len(problema) > 4000:
            flash('La descripción del problema es demasiado extensa.', 'warning')
            return redirect(url_for('ordenes.crear_reingreso', id=original.id))

        nueva = Orden(
            numero_orden=generar_numero_orden(),
            fecha_entrada=date.today(),
            cliente_id=original.cliente_id,
            dispositivo_id=original.dispositivo_id,
            problema_reportado=problema,
            estado='Recibido',
            orden_original_id=original.id,
            tecnico_id=original.tecnico_id,
            es_reingreso=1,
            tipo_orden='garantia',
            garantia_meses=0,
            notas_internas=(
                f'Reingreso vinculado a {original.numero_orden}. '
                'Cobertura de garantía pendiente de evaluación técnica.'
            ),
        )
        db.session.add(nueva)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            nueva.numero_orden = generar_numero_orden()
            db.session.add(nueva)
            db.session.commit()
        flash(
            f'Reingreso {nueva.numero_orden} creado. Evalúe si la falla está cubierta; '
            'el vínculo con la orden original no implica que el trabajo sea gratuito.',
            'success'
        )
        return redirect(url_for('ordenes.ver', id=nueva.id))

    return render_template('ordenes/reingreso.html', orden_original=original)


@ordenes_bp.route('/<int:id>/piezas/solicitar', methods=['POST'])
@rol_requerido(['administrador', 'tecnico'])
@modulo_requerido('reservas_piezas')
def solicitar_reserva_pieza(id):
    orden = _obtener_orden_accesible(id)
    try:
        reserva, stock = solicitar_pieza(
            orden, request.form.get('pieza_id', type=int),
            request.form.get('cantidad'), current_user.id,
            request.form.get('observacion'))
        db.session.commit()
        if reserva.estado == 'reservada':
            flash(f'{reserva.pieza.nombre}: {reserva.cantidad:g} reservada. El stock físico no se ha descontado.', 'success')
        else:
            flash(f'Solicitud pendiente: {reserva.pieza.nombre}. Disponible ahora: {stock["disponible"]:g}; solicitado: {reserva.cantidad:g}.', 'warning')
    except (ValueError, StockInsuficiente) as exc:
        db.session.rollback()
        flash(str(exc), 'danger')
    return redirect(url_for('ordenes.ver', id=orden.id) + '#piezas-reservadas')


@ordenes_bp.route('/reservas-piezas/<int:reserva_id>/<accion>', methods=['POST'])
@rol_requerido(['administrador', 'tecnico'])
@modulo_requerido('reservas_piezas')
def accion_reserva_pieza(reserva_id, accion):
    from models import ReservaPieza
    reserva = ReservaPieza.query.get_or_404(reserva_id)
    orden = _obtener_orden_accesible(reserva.orden_id)
    orden_id = orden.id
    try:
        if accion == 'reservar':
            reservar_solicitud(reserva, current_user.id)
            mensaje = f'{reserva.pieza.nombre}: solicitud convertida en reserva.'
        elif accion == 'consumir':
            consumir_reserva(reserva, current_user.id)
            mensaje = f'{reserva.pieza.nombre}: consumo confirmado y descontado del inventario.'
        elif accion == 'liberar':
            liberar_reserva(reserva, current_user.id, request.form.get('motivo'))
            mensaje = f'{reserva.pieza.nombre}: solicitud/reserva liberada.'
        else:
            raise ValueError('Acción de reserva no válida.')
        db.session.commit()
        flash(mensaje, 'success')
    except (ValueError, StockInsuficiente) as exc:
        db.session.rollback()
        flash(str(exc), 'warning')
    return redirect(url_for('ordenes.ver', id=orden_id) + '#piezas-reservadas')


@ordenes_bp.route('/<int:id>/presupuestos/nuevo', methods=['GET', 'POST'])
@rol_requerido(['administrador', 'tecnico'])
@modulo_requerido('presupuestos')
def presupuesto_nuevo(id):
    """Prepara y emite una nueva versión del presupuesto de una orden."""
    orden = _obtener_orden_accesible(id)
    if orden.estado in ('Entregado', 'Cancelado'):
        flash('No se puede emitir un presupuesto para una orden finalizada.', 'warning')
        return redirect(url_for('ordenes.ver', id=orden.id))

    if request.method == 'POST':
        moneda = request.form.get('moneda', 'CUP')
        if moneda not in ('CUP', 'USD', 'MLC'):
            flash('Moneda no permitida.', 'danger')
            return redirect(url_for('ordenes.presupuesto_nuevo', id=orden.id))
        try:
            descuento = dinero(request.form.get('descuento'), 'descuento')
            impuesto = request.form.get('impuesto_porcentaje') or '0'
            validez = parsear_fecha_form(request.form.get('validez_hasta'), tipo='date')
            if validez and validez < date.today():
                raise ValueError('La validez del presupuesto no puede estar en el pasado.')
            observaciones = (request.form.get('observaciones') or '').strip()
            if len(observaciones) > 2000:
                raise ValueError('Las observaciones no pueden superar 2000 caracteres.')
            presupuesto = crear_presupuesto(
                orden, current_user.id, moneda, descuento, impuesto,
                validez, observaciones)
        except ValueError as exc:
            flash(str(exc), 'danger')
            return redirect(url_for('ordenes.presupuesto_nuevo', id=orden.id))
        db.session.add(presupuesto)
        db.session.commit()
        flash(f'Presupuesto v{presupuesto.version} creado. Registra la respuesta del cliente cuando la recibas.', 'success')
        return redirect(url_for('ordenes.presupuesto_ver', presupuesto_id=presupuesto.id))

    items = items_desde_orden(orden)
    subtotal = sum((item['importe'] for item in items), start=Decimal('0.00'))
    return render_template('ordenes/presupuesto_nuevo.html', orden=orden,
                           items=items, subtotal=subtotal)


@ordenes_bp.route('/presupuestos/<int:presupuesto_id>')
@rol_requerido(['administrador', 'tecnico'])
@modulo_requerido('presupuestos')
def presupuesto_ver(presupuesto_id):
    presupuesto = Presupuesto.query.get_or_404(presupuesto_id)
    _obtener_orden_accesible(presupuesto.orden_id)
    return render_template('ordenes/presupuesto_ver.html', presupuesto=presupuesto)


@ordenes_bp.route('/presupuestos/<int:presupuesto_id>/respuesta', methods=['POST'])
@rol_requerido(['administrador', 'tecnico'])
@modulo_requerido('presupuestos')
def presupuesto_respuesta(presupuesto_id):
    """Registra la aceptación/rechazo comunicada por el cliente al taller."""
    presupuesto = Presupuesto.query.get_or_404(presupuesto_id)
    _obtener_orden_accesible(presupuesto.orden_id)
    if presupuesto.estado != 'pendiente':
        flash('Este presupuesto ya no admite una respuesta nueva.', 'warning')
        return redirect(url_for('ordenes.presupuesto_ver', presupuesto_id=presupuesto.id))
    decision = request.form.get('decision')
    nombre = (request.form.get('nombre_quien_responde') or '').strip()
    metodo = request.form.get('metodo_respuesta')
    evidencia = (request.form.get('evidencia_respuesta') or '').strip()
    if decision not in ('aprobado', 'rechazado'):
        flash('La decisión debe ser aprobación o rechazo.', 'danger')
    elif not nombre or len(nombre) > 120:
        flash('Indica el nombre de la persona que comunicó la decisión.', 'danger')
    elif metodo not in Presupuesto.METODOS_RESPUESTA:
        flash('Selecciona un medio de confirmación válido.', 'danger')
    elif len(evidencia) > 2000:
        flash('La evidencia no puede superar 2000 caracteres.', 'danger')
    elif decision == 'aprobado' and presupuesto.validez_hasta and date.today() > presupuesto.validez_hasta:
        flash('El presupuesto está vencido. Emite una nueva versión antes de registrar su aprobación.', 'warning')
    else:
        presupuesto.estado = decision
        presupuesto.nombre_quien_responde = nombre
        presupuesto.metodo_respuesta = metodo
        presupuesto.evidencia_respuesta = evidencia or None
        presupuesto.respondido_en = datetime.now()
        db.session.commit()
        etiqueta = 'aprobado' if decision == 'aprobado' else 'rechazado'
        flash(f'La respuesta del cliente quedó registrada: presupuesto {etiqueta}.', 'success')
    return redirect(url_for('ordenes.presupuesto_ver', presupuesto_id=presupuesto.id))


@ordenes_bp.route('/presupuestos/<int:presupuesto_id>/imprimir')
@rol_requerido(['administrador', 'tecnico'])
@modulo_requerido('presupuestos')
def presupuesto_imprimir(presupuesto_id):
    presupuesto = Presupuesto.query.get_or_404(presupuesto_id)
    _obtener_orden_accesible(presupuesto.orden_id)
    config = {c.clave: c.valor for c in Configuracion.query.all()}
    return render_template('ordenes/presupuesto_imprimir.html',
                           presupuesto=presupuesto, config=config)


@ordenes_bp.route('/api/ordenes/<int:orden_id>/historial')
@rol_requerido(['administrador', 'tecnico'])
def api_orden_historial(orden_id):
    """API de solo lectura con las transiciones auditadas de la orden."""
    _obtener_orden_accesible(orden_id)
    eventos = obtener_historial_estados(orden_id)
    return jsonify([{
        'estado': evento['estado'],
        'etiqueta': evento['etiqueta'],
        'estado_anterior': evento['estado_anterior'],
        'fecha': evento['fecha'].isoformat(sep=' ', timespec='seconds'),
        'usuario': evento['usuario'],
        'tipo': evento['tipo'],
    } for evento in eventos])


@ordenes_bp.route('/estadisticas')
@rol_requerido(['administrador'])
def estadisticas():
    """Reporte de estadísticas de órdenes"""
    from sqlalchemy import func
    
    # Órdenes por estado
    ordenes_por_estado = db.session.query(Orden.estado, func.count(Orden.id)).group_by(Orden.estado).all()
    
    # Órdenes por técnico
    ordenes_por_tecnico = db.session.query(Tecnico.nombre, func.count(Orden.id)).join(Orden, Orden.tecnico_id == Tecnico.id).group_by(Tecnico.nombre).all()
    
    # Ingresos por mes (últimos 6 meses)
    from datetime import datetime
    ahora = datetime.now()
    ingresos_mensuales = []
    for i in range(5, -1, -1):
        mes = ahora.month - i
        anio = ahora.year
        if mes <= 0:
            mes += 12
            anio -= 1
        inicio = f"{anio}-{mes:02d}-01"
        if mes == 12:
            fin = f"{anio+1}-01-01"
        else:
            fin = f"{anio}-{mes+1:02d}-01"
        ingreso = db.session.query(func.sum(Orden.costo_total)).filter(
            Orden.estado == 'Entregado',
            Orden.fecha_entrega >= inicio,
            Orden.fecha_entrega < fin
        ).scalar() or 0
        nombres_meses = ['Ene', 'Feb', 'Mar', 'Abr', 'May', 'Jun', 'Jul', 'Ago', 'Sep', 'Oct', 'Nov', 'Dic']
        ingresos_mensuales.append({'mes': nombres_meses[mes-1], 'ingreso': ingreso})
    
    return render_template('ordenes/estadisticas.html',
                         ordenes_por_estado=ordenes_por_estado,
                         ordenes_por_tecnico=ordenes_por_tecnico,
                         ingresos_mensuales=ingresos_mensuales)




@ordenes_bp.route('/mis-equipos')
@rol_requerido(['cliente'])
def mis_equipos():
    """Inventario privado de equipos registrados por la cuenta cliente."""
    if not current_user.cliente_id:
        abort(403)

    dispositivos = (Dispositivo.query
                    .filter_by(cliente_id=current_user.cliente_id)
                    .order_by(Dispositivo.marca, Dispositivo.modelo, Dispositivo.id)
                    .all())
    ordenes = (Orden.query
               .filter_by(cliente_id=current_user.cliente_id)
               .filter(Orden.dispositivo_id.isnot(None))
               .order_by(Orden.fecha_entrada.desc(), Orden.id.desc())
               .all())
    ultimo_por_dispositivo = {}
    for orden in ordenes:
        ultimo_por_dispositivo.setdefault(orden.dispositivo_id, orden)

    return render_template(
        'ordenes/portal_cliente_equipos.html',
        dispositivos=dispositivos,
        ultimo_por_dispositivo=ultimo_por_dispositivo,
    )


@ordenes_bp.route('/mis-equipos/registrar', methods=['GET', 'POST'])
@rol_requerido(['cliente'])
def registrar_mis_equipos():
    """Permite a una cuenta cliente registrar varios equipos propios de una vez.

    Registrar un equipo no crea una orden de reparación ni confirma su
    recepción física en el taller. La recepción sigue siendo un proceso aparte.
    """
    if not current_user.cliente_id:
        abort(403)

    tipos = ['Láser', 'Inyección de tinta', 'Matricial', 'Multifuncional']
    max_equipos = 20

    if request.method == 'POST':
        marcas = request.form.getlist('marca[]')
        modelos = request.form.getlist('modelo[]')
        tipos_enviados = request.form.getlist('tipo[]')
        series = request.form.getlist('numero_serie[]')
        problemas = request.form.getlist('problema_frecuente[]')
        observaciones = request.form.getlist('observaciones[]')
        total_filas = max(map(len, (
            marcas, modelos, tipos_enviados, series, problemas, observaciones
        )), default=0)

        filas = []
        errores = []
        nuevos = []
        series_vistas = set()

        if total_filas > max_equipos:
            errores.append(f'Puedes registrar hasta {max_equipos} equipos por operación.')
        else:
            for indice in range(total_filas):
                valores = [
                    lista[indice].strip() if indice < len(lista) else ''
                    for lista in (marcas, modelos, tipos_enviados, series,
                                  problemas, observaciones)
                ]
                marca, modelo, tipo, serie, problema, nota = valores
                if not any(valores):
                    continue
                filas.append({
                    'marca': marca, 'modelo': modelo, 'tipo': tipo,
                    'numero_serie': serie, 'problema_frecuente': problema,
                    'observaciones': nota,
                })
                if not marca:
                    errores.append(f'Equipo {indice + 1}: indica la marca.')
                if tipo not in tipos:
                    errores.append(f'Equipo {indice + 1}: selecciona un tipo válido.')
                if serie:
                    clave_serie = serie.casefold()
                    if clave_serie in series_vistas:
                        errores.append(f'El número de serie {serie} está repetido en este registro.')
                    series_vistas.add(clave_serie)
                nuevos.append((marca, modelo, tipo, serie, problema, nota))

            if not nuevos:
                errores.append('Añade al menos un equipo antes de guardar.')

        if not errores:
            series_consultadas = [fila[3] for fila in nuevos if fila[3]]
            if series_consultadas:
                existentes = (Dispositivo.query
                              .filter(db.func.lower(Dispositivo.numero_serie).in_(
                                  [serie.casefold() for serie in series_consultadas]
                              ))
                              .all())
                if existentes:
                    series_ocupadas = {d.numero_serie.casefold() for d in existentes}
                    for serie in series_consultadas:
                        if serie.casefold() in series_ocupadas:
                            errores.append(
                                f'El número de serie {serie} ya está registrado. '
                                'Comprueba los datos o contacta con recepción.'
                            )

        if errores:
            for error in errores:
                flash(error, 'warning')
            return render_template(
                'ordenes/portal_cliente_registrar_equipos.html',
                tipos=tipos,
                filas=filas or [{}],
                max_equipos=max_equipos,
            ), 400

        try:
            for marca, modelo, tipo, serie, problema, nota in nuevos:
                db.session.add(Dispositivo(
                    cliente_id=current_user.cliente_id,
                    marca=marca,
                    modelo=modelo or None,
                    tipo=tipo,
                    numero_serie=serie or None,
                    problema_frecuente=problema or None,
                    observaciones=nota or None,
                ))
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            flash('No se pudieron guardar los equipos. Revisa si algún número de serie ya está registrado.', 'danger')
            return render_template(
                'ordenes/portal_cliente_registrar_equipos.html',
                tipos=tipos,
                filas=filas,
                max_equipos=max_equipos,
            ), 409

        flash(f'Se registraron {len(nuevos)} equipo(s) en tu inventario.', 'success')
        return redirect(url_for('ordenes.mis_equipos'))

    return render_template(
        'ordenes/portal_cliente_registrar_equipos.html',
        tipos=tipos,
        filas=[{}],
        max_equipos=max_equipos,
    )


@ordenes_bp.route('/mis-ordenes')
@rol_requerido(['cliente'])
def mis_ordenes():
    """Portal de consulta: solo órdenes de la ficha vinculada a la cuenta."""
    if not current_user.cliente_id:
        abort(403)
    pagina = request.args.get('pagina', 1, type=int)
    estado = (request.args.get('estado') or '').strip()
    query = Orden.query.filter_by(cliente_id=current_user.cliente_id)
    if estado in ESTADOS_VALIDOS:
        query = query.filter_by(estado=estado)
    ordenes_pagina = query.order_by(Orden.fecha_entrada.desc(), Orden.id.desc()).paginate(
        page=max(pagina, 1), per_page=15, error_out=False)
    return render_template('ordenes/portal_cliente_lista.html',
                           ordenes=ordenes_pagina, estado_seleccionado=estado,
                           estados=ESTADOS_VALIDOS)


@ordenes_bp.route('/mis-ordenes/<int:id>')
@rol_requerido(['cliente'])
def detalle_cliente(id):
    """Detalle público seguro; nunca entrega notas ni importes internos."""
    if not current_user.cliente_id:
        abort(403)
    orden = Orden.query.filter_by(id=id, cliente_id=current_user.cliente_id).first_or_404()
    historial = obtener_historial_estados(orden.id)
    fotos = [foto for foto in orden.fotos if foto.tipo in ('recepcion', 'entrega')]
    return render_template('ordenes/portal_cliente_detalle.html',
                           orden=orden, historial=historial, fotos=fotos)


@ordenes_bp.route('/foto/<int:foto_id>')
@rol_requerido(['administrador', 'tecnico', 'recepcion', 'cliente'])
def foto_archivo(foto_id):
    """Sirve fotos privadas comprobando siempre la propiedad de la orden."""
    foto = OrdenFoto.query.get_or_404(foto_id)
    orden = db.session.get(Orden, foto.orden_id)
    if orden is None:
        abort(404)
    if current_user.rol == 'tecnico':
        if not current_user.tecnico_id or orden.tecnico_id != current_user.tecnico_id:
            abort(404)
    if current_user.rol == 'cliente':
        if not current_user.cliente_id or orden.cliente_id != current_user.cliente_id:
            abort(404)
    if current_user.rol == 'recepcion':
        if orden.estado != 'Listo para entregar' or foto.tipo != 'entrega':
            abort(404)
    from services import fotos_service
    archivo = fotos_service._ruta_absoluta_segura(foto.nombre_archivo)
    if not archivo or not os.path.isfile(archivo):
        abort(404)
    return send_file(archivo, as_attachment=False, conditional=True, max_age=0)
