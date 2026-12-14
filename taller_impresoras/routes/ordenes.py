"""
Rutas de gestión de órdenes de reparación para el Sistema de Gestión de Taller de Impresoras
Adaptado a la realidad cubana - Junio 2026

Este es el módulo principal del sistema, maneja el ciclo completo de las órdenes
"""
from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify, send_file
from flask_login import current_user
from models import db, Orden, OrdenFoto, Cliente, Dispositivo, Tecnico, Pieza
from models import parsear_fecha_form, fecha_input, datetime_input
from datetime import date, datetime
from routes.decorators import rol_requerido
import json
from sqlalchemy.exc import IntegrityError
from services import fotos_service
from services.inventario_service import (consumir_piezas_orden,
                                         devolver_piezas_orden,
                                         preparar_eliminacion_orden,
                                         StockInsuficiente)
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
@rol_requerido(['administrador', 'tecnico'])
def nuevo():
    """Crear nueva orden de reparación"""
    if request.method == 'POST':
        cliente_id = request.form.get('cliente_id', type=int)
        dispositivo_id = request.form.get('dispositivo_id', type=int)
        problema_reportado = request.form.get('problema_reportado')
        tecnico_id = request.form.get('tecnico_id', type=int)
        notas_cliente = request.form.get('notas_cliente')
        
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

        # Fotos del estado en que se recibe el equipo (el «antes»).
        _guardar_fotos_subidas(orden, request.files.getlist('fotos_recepcion'),
                               'recepcion')

        flash(f'Orden {numero_orden} creada correctamente', 'success')
        return redirect(url_for('ordenes.editar', id=orden.id))
    
    clientes = Cliente.query.filter_by(activo=1).order_by(Cliente.nombre).all()
    tecnicos = Tecnico.query.filter_by(activo=1).order_by(Tecnico.nombre).all()
    
    return render_template('ordenes/formulario.html', 
                         orden=None, 
                         clientes=clientes,
                         tecnicos=tecnicos,
                         fecha_input=fecha_input,
                         accion='Crear')


@ordenes_bp.route('/ver/<int:id>')
@rol_requerido(['administrador', 'tecnico'])
def ver(id):
    """Ver detalle completo de una orden"""
    orden = Orden.query.get_or_404(id)
    return render_template('ordenes/detalle.html', orden=orden,
                           fecha_input=fecha_input,
                           datetime_input=datetime_input)


@ordenes_bp.route('/<int:id>/fotos', methods=['POST'])
@rol_requerido(['administrador', 'tecnico'])
def subir_fotos(id):
    """Sube fotos de recepción o entrega desde el detalle de la orden."""
    orden = Orden.query.get_or_404(id)
    tipo = request.form.get('tipo', 'recepcion')
    if tipo not in OrdenFoto.TIPOS_VALIDOS:
        flash('Tipo de foto no válido.', 'danger')
        return redirect(url_for('ordenes.ver', id=orden.id) + '#fotos')

    _guardar_fotos_subidas(orden, request.files.getlist('fotos'), tipo)
    return redirect(url_for('ordenes.ver', id=orden.id) + '#fotos')


@ordenes_bp.route('/fotos/<int:foto_id>/eliminar', methods=['POST'])
@rol_requerido(['administrador', 'tecnico'])
def eliminar_foto(foto_id):
    """Elimina una foto de la orden y su archivo en disco."""
    foto = OrdenFoto.query.get_or_404(foto_id)
    orden_id = foto.orden_id
    fotos_service.eliminar_archivo(foto)
    db.session.delete(foto)
    db.session.commit()
    flash('Foto eliminada.', 'info')
    return redirect(url_for('ordenes.ver', id=orden_id) + '#fotos')


@ordenes_bp.route('/<int:id>/presentacion')
@rol_requerido(['administrador', 'tecnico'])
def presentacion(id):
    """Vista limpia «antes / después» para preparar contenido de redes."""
    orden = Orden.query.get_or_404(id)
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
    orden = Orden.query.get_or_404(id)
    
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

        dispositivo_id = request.form.get('dispositivo_id', type=int)
        if dispositivo_id:
            dispositivo = db.session.get(Dispositivo, dispositivo_id)
            if not dispositivo or dispositivo.cliente_id != cliente_id:
                flash('El dispositivo seleccionado no pertenece al cliente', 'danger')
                return redirect(url_for('ordenes.editar', id=orden.id))

        tecnico_id = request.form.get('tecnico_id', type=int)
        if tecnico_id and db.session.get(Tecnico, tecnico_id) is None:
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

        if orden.estado == 'Entregado' and not orden.fecha_entrega:
            orden.fecha_entrega = date.today()
        if orden.estado == 'En reparacion' and not orden.fecha_inicio_reparacion:
            orden.fecha_inicio_reparacion = datetime.now()
        if orden.estado in ('Listo para entregar', 'Entregado') and not orden.fecha_fin_reparacion:
            orden.fecha_fin_reparacion = datetime.now()
        if orden.estado == 'Entregado' and orden.garantia_meses and not orden.fecha_fin_garantia:
            orden.activar_garantia_desde_entrega()

        # PASO 5: Devolver al stock las piezas anteriores (una sola vez).
        devolver_piezas_orden(orden, 'Devolucion por edicion')

        # PASO 6: Si la orden queda cancelada, NO se re-descuentan piezas.
        total_piezas = 0.0
        if nuevo_estado != 'Cancelado':
            try:
                # Valida stock DESPUÉS de haber devuelto las piezas anteriores
                # y descuenta/registra movimientos de forma atómica.
                total_piezas = consumir_piezas_orden(orden, piezas_norm)
            except StockInsuficiente as exc:
                db.session.rollback()
                flash('No hay suficiente stock: ' + '; '.join(exc.errores), 'danger')
                return redirect(url_for('ordenes.editar', id=orden.id))
            except ValueError as exc:
                db.session.rollback()
                flash('Piezas inválidas: ' + str(exc), 'danger')
                return redirect(url_for('ordenes.editar', id=orden.id))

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
    orden = Orden.query.get_or_404(id)
    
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
    orden = Orden.query.get_or_404(id)
    
    # Obtener configuración del taller
    from models import Configuracion
    config = {}
    for c in Configuracion.query.all():
        config[c.clave] = c.valor
    
    return render_template('ordenes/imprimir.html', orden=orden, config=config)


@ordenes_bp.route('/descargar/<int:id>')
@rol_requerido(['administrador', 'tecnico'])
def descargar(id):
    """Descargar orden de reparación como PDF (servicio centralizado fpdf2)."""
    from services.pdf_service import pdf_service
    from models import Configuracion

    orden = Orden.query.get_or_404(id)

    # Configuración del taller para el membrete
    config = {}
    for c in Configuracion.query.all():
        config[c.clave] = c.valor

    buffer = pdf_service.generar_recibo_orden(orden, config)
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
@rol_requerido(['administrador', 'tecnico'])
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
    orden = Orden.query.get_or_404(orden_id)
    resultado = [{
        'id': op.id,
        'pieza_id': op.pieza_id,
        'nombre': op.pieza_rel.nombre if op.pieza_rel else 'Pieza manual',
        'cantidad': op.cantidad,
        'costo_unitario': op.precio_unitario
    } for op in orden.piezas_usadas]
    return jsonify(resultado)


@ordenes_bp.route('/api/ordenes/<int:orden_id>/historial')
@rol_requerido(['administrador', 'tecnico'])
def api_orden_historial(orden_id):
    """API para obtener el historial de estados de una orden
    
    NOTA: El modelo HistorialOrden no existe en models.py
    Se devuelve un array vacío como fallback
    """
    return jsonify([])


@ordenes_bp.route('/estadisticas')
@rol_requerido(['administrador', 'tecnico'])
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
