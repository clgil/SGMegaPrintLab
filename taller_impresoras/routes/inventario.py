"""
Rutas de gestión de inventario para el Sistema de Gestión de Taller de Impresoras
Adaptado a la realidad cubana - Junio 2026
"""
from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify, abort
from flask_login import current_user
from sqlalchemy.orm import joinedload
from models import db, Pieza, CategoriaPieza, MovimientoInventario, ReservaPieza, Orden
from routes.decorators import rol_requerido
from services.inventario_service import (ajustar_cantidad, registrar_entrada,
                                         StockInsuficiente)

inventario_bp = Blueprint('inventario', __name__, template_folder='../templates')


@inventario_bp.route('/solicitudes')
@rol_requerido(['administrador'])
def solicitudes():
    """Panel central de solicitudes y reservas activas de piezas."""
    from services.modulos_service import modulo_habilitado
    if not modulo_habilitado('reservas_piezas'):
        abort(404)

    estado = request.args.get('estado', 'activas')
    if estado not in ('activas', 'solicitada', 'reservada', 'todas'):
        estado = 'activas'

    query = ReservaPieza.query.join(Orden).join(Pieza).options(
        joinedload(ReservaPieza.orden).joinedload(Orden.cliente),
        joinedload(ReservaPieza.orden).joinedload(Orden.dispositivo),
        joinedload(ReservaPieza.pieza),
        joinedload(ReservaPieza.solicitante),
    )
    if estado == 'activas':
        query = query.filter(ReservaPieza.estado.in_(('solicitada', 'reservada')))
    elif estado != 'todas':
        query = query.filter(ReservaPieza.estado == estado)

    solicitudes_pendientes = ReservaPieza.query.filter_by(estado='solicitada').count()
    reservas_activas = ReservaPieza.query.filter_by(estado='reservada').count()
    registros = query.order_by(
        ReservaPieza.solicitado_en.desc(), ReservaPieza.id.desc()
    ).limit(300).all()

    from services.reservas_service import disponibilidad_pieza
    piezas_unicas = {reserva.pieza_id: reserva.pieza for reserva in registros}
    stock_por_pieza = {
        pieza_id: disponibilidad_pieza(pieza)
        for pieza_id, pieza in piezas_unicas.items()
    }
    return render_template(
        'inventario/solicitudes.html',
        registros=registros,
        stock_por_pieza=stock_por_pieza,
        estado_seleccionado=estado,
        solicitudes_pendientes=solicitudes_pendientes,
        reservas_activas=reservas_activas,
    )


@inventario_bp.route('/solicitudes/<int:reserva_id>/reservar', methods=['POST'])
@rol_requerido(['administrador'])
def solicitud_reservar(reserva_id):
    """Intenta convertir una solicitud pendiente en reserva, sin consumir stock."""
    from services.modulos_service import modulo_habilitado
    from services.reservas_service import reservar_solicitud
    from services.inventario_service import StockInsuficiente
    if not modulo_habilitado('reservas_piezas'):
        abort(404)

    reserva = ReservaPieza.query.get_or_404(reserva_id)
    try:
        reservar_solicitud(reserva, current_user.id)
        db.session.commit()
        flash(
            f'Se reservó {reserva.cantidad:g} {reserva.pieza.unidad}(s) de '
            f'{reserva.pieza.nombre} para la orden {reserva.orden.numero_orden}. '
            'El stock físico no se ha descontado.',
            'success',
        )
    except (ValueError, StockInsuficiente) as exc:
        db.session.rollback()
        flash(str(exc), 'warning')
    return redirect(url_for('inventario.solicitudes', estado='solicitada'))


def _numero_form(valor, defecto=0.0):
    try:
        return float(valor if valor not in (None, '') else defecto)
    except (TypeError, ValueError):
        raise ValueError('Los valores numéricos no son válidos')


@inventario_bp.route('/')
@rol_requerido(['administrador', 'tecnico'])
def index():
    """Listado de piezas con filtro por categoría, stock bajo y búsqueda por nombre"""
    pagina = request.args.get('pagina', 1, type=int)
    categoria_id = request.args.get('categoria_id', type=int)
    mostrar_stock_bajo = request.args.get('stock_bajo', '')
    busqueda_nombre = request.args.get('busqueda', '')
    
    query = Pieza.query
    
    if categoria_id:
        query = query.filter_by(categoria_id=categoria_id)
    
    if mostrar_stock_bajo:
        # Mostrar solo piezas con stock bajo
        query = query.filter(Pieza.cantidad <= Pieza.cantidad_minima)
    
    if busqueda_nombre:
        # Filtrar por nombre de pieza
        query = query.filter(Pieza.nombre.ilike(f'%{busqueda_nombre}%'))
    
    # Paginación de 20 registros
    piezas_pagina = query.order_by(Pieza.nombre).paginate(page=pagina, per_page=20, error_out=False)
    
    categorias = CategoriaPieza.query.order_by(CategoriaPieza.nombre).all()
    from services.reservas_service import disponibilidad_pieza
    stock_por_pieza = {pieza.id: disponibilidad_pieza(pieza) for pieza in piezas_pagina.items}
    
    return render_template('inventario/index.html', 
                         piezas=piezas_pagina, 
                         categorias=categorias,
                         stock_por_pieza=stock_por_pieza,
                         categoria_seleccionada=categoria_id,
                         mostrar_stock_bajo=mostrar_stock_bajo,
                         busqueda_nombre=busqueda_nombre,
                         pagina_actual=pagina)


@inventario_bp.route('/nuevo', methods=['GET', 'POST'])
@rol_requerido(['administrador'])
def nuevo():
    """Crear nueva pieza"""
    if request.method == 'POST':
        nombre = (request.form.get('nombre') or '').strip()
        categoria_id = request.form.get('categoria_id')
        codigo_interno = request.form.get('codigo_interno')
        modelos_compatibles = request.form.get('modelos_compatibles')
        unidad = request.form.get('unidad')
        proveedor = request.form.get('proveedor')

        if not nombre:
            flash('El nombre es obligatorio', 'warning')
            return redirect(url_for('inventario.nuevo'))

        try:
            cantidad = _numero_form(request.form.get('cantidad'))
            cantidad_minima = _numero_form(request.form.get('cantidad_minima'), 1)
            precio_costo = _numero_form(request.form.get('precio_costo'))
            precio_venta = _numero_form(request.form.get('precio_venta'))
        except ValueError as exc:
            flash(str(exc), 'danger')
            return redirect(url_for('inventario.nuevo'))

        if min(cantidad, cantidad_minima, precio_costo, precio_venta) < 0:
            flash('Cantidades y precios no pueden ser negativos', 'warning')
            return redirect(url_for('inventario.nuevo'))

        pieza = Pieza(
            nombre=nombre,
            categoria_id=categoria_id if categoria_id else None,
            codigo_interno=codigo_interno,
            modelos_compatibles=modelos_compatibles,
            cantidad=0,  # el stock inicial se aplica vía el servicio
            cantidad_minima=cantidad_minima,
            unidad=unidad or 'unidad',
            precio_costo=precio_costo,
            precio_venta=precio_venta,
            proveedor=proveedor
        )

        db.session.add(pieza)
        # El servicio hace flush para obtener el PK antes del movimiento.
        if cantidad > 0:
            registrar_entrada(pieza, cantidad, 'Stock inicial')
        db.session.commit()

        flash('Pieza registrada correctamente', 'success')
        return redirect(url_for('inventario.index'))
    
    categorias = CategoriaPieza.query.order_by(CategoriaPieza.nombre).all()
    unidades = ['unidad', 'juego', 'ml', 'metro', 'caja']
    
    return render_template('inventario/formulario.html', 
                         pieza=None, 
                         categorias=categorias,
                         unidades=unidades,
                         accion='Crear')


@inventario_bp.route('/editar/<int:id>', methods=['GET', 'POST'])
@rol_requerido(['administrador'])
def editar(id):
    """Editar pieza existente"""
    pieza = Pieza.query.get_or_404(id)
    
    if request.method == 'POST':
        nombre = (request.form.get('nombre') or '').strip()
        if not nombre:
            flash('El nombre es obligatorio', 'warning')
            return redirect(url_for('inventario.editar', id=id))

        try:
            cantidad = _numero_form(request.form.get('cantidad'))
            cantidad_minima = _numero_form(request.form.get('cantidad_minima'), 1)
            precio_costo = _numero_form(request.form.get('precio_costo'))
            precio_venta = _numero_form(request.form.get('precio_venta'))
        except ValueError as exc:
            flash(str(exc), 'danger')
            return redirect(url_for('inventario.editar', id=id))

        if min(cantidad, cantidad_minima, precio_costo, precio_venta) < 0:
            flash('Cantidades y precios no pueden ser negativos', 'warning')
            return redirect(url_for('inventario.editar', id=id))

        from services.reservas_service import cantidad_reservada
        reservado = cantidad_reservada(pieza.id)
        if cantidad < reservado:
            flash(f'No puedes fijar el stock físico en {cantidad:g}: hay {reservado:g} unidades reservadas para órdenes.', 'warning')
            return redirect(url_for('inventario.editar', id=id))

        pieza.nombre = nombre
        pieza.categoria_id = request.form.get('categoria_id') if request.form.get('categoria_id') else None
        pieza.codigo_interno = request.form.get('codigo_interno')
        pieza.modelos_compatibles = request.form.get('modelos_compatibles')
        pieza.cantidad_minima = cantidad_minima
        pieza.unidad = request.form.get('unidad')
        pieza.precio_costo = precio_costo
        pieza.precio_venta = precio_venta
        pieza.proveedor = request.form.get('proveedor')

        # Cambiar la cantidad a mano también debe dejar movimiento: de lo
        # contrario sería la vía perfecta para descuadrar el inventario.
        try:
            ajustar_cantidad(
                pieza, cantidad,
                'Ajuste manual por edicion de pieza',
            )
        except (ValueError, StockInsuficiente) as exc:
            db.session.rollback()
            flash(str(exc), 'danger')
            return redirect(url_for('inventario.editar', id=id))

        db.session.commit()

        flash('Pieza actualizada correctamente', 'success')
        return redirect(url_for('inventario.index'))
    
    categorias = CategoriaPieza.query.order_by(CategoriaPieza.nombre).all()
    unidades = ['unidad', 'juego', 'ml', 'metro', 'caja']
    
    return render_template('inventario/formulario.html', 
                         pieza=pieza, 
                         categorias=categorias,
                         unidades=unidades,
                         accion='Editar')


@inventario_bp.route('/eliminar/<int:id>', methods=['POST'])
@rol_requerido(['administrador'])
def eliminar(id):
    """Eliminar pieza (solo si no tiene movimientos)"""
    pieza = Pieza.query.get_or_404(id)
    
    if pieza.movimientos or pieza.reservas:
        flash('No se puede eliminar: la pieza tiene movimientos o solicitudes/reservas vinculadas.', 'danger')
        return redirect(url_for('inventario.index'))
    
    db.session.delete(pieza)
    db.session.commit()
    
    flash('Pieza eliminada correctamente', 'info')
    return redirect(url_for('inventario.index'))


@inventario_bp.route('/entrada/<int:id>', methods=['GET', 'POST'])
@rol_requerido(['administrador'])
def entrada(id):
    """Registrar entrada de pieza al inventario"""
    pieza = Pieza.query.get_or_404(id)
    
    if request.method == 'POST':
        try:
            cantidad = _numero_form(request.form.get('cantidad'))
            costo_unitario = _numero_form(request.form.get('costo_unitario'),
                                          pieza.precio_costo or 0)
        except ValueError as exc:
            flash(str(exc), 'danger')
            return redirect(url_for('inventario.entrada', id=id))
        proveedor = request.form.get('proveedor')
        concepto = request.form.get('concepto', 'Compra')

        if cantidad <= 0:
            flash('La cantidad debe ser mayor a 0', 'warning')
            return redirect(url_for('inventario.entrada', id=id))
        if costo_unitario < 0:
            flash('El costo unitario no puede ser negativo', 'warning')
            return redirect(url_for('inventario.entrada', id=id))

        try:
            registrar_entrada(
                pieza, cantidad,
                f'{concepto} - {proveedor}' if proveedor else str(concepto),
                proveedor_id=None,
            )
        except (ValueError, StockInsuficiente) as exc:
            db.session.rollback()
            flash(str(exc), 'danger')
            return redirect(url_for('inventario.entrada', id=id))

        pieza.precio_costo = costo_unitario
        pieza.proveedor = proveedor
        db.session.commit()
        
        flash(f'Entrada de {cantidad} {pieza.unidad}(s) registrada correctamente', 'success')
        return redirect(url_for('inventario.ver', id=id))
    
    return render_template('inventario/entrada.html', pieza=pieza)


@inventario_bp.route('/ver/<int:id>')
@rol_requerido(['administrador', 'tecnico'])
def ver(id):
    """Ver detalle de una pieza con su historial de movimientos"""
    pieza = Pieza.query.get_or_404(id)
    movimientos = MovimientoInventario.query.filter_by(pieza_id=id).order_by(MovimientoInventario.fecha.desc()).all()
    
    from services.reservas_service import disponibilidad_pieza
    return render_template('inventario/detalle.html', pieza=pieza, movimientos=movimientos,
                           stock=disponibilidad_pieza(pieza))


@inventario_bp.route('/api/lista')
@rol_requerido(['administrador', 'tecnico'])
def api_lista():
    """API para obtener lista de piezas (usada en selects dinámicos de órdenes)"""
    busqueda = request.args.get('q', '')
    query = Pieza.query
    
    if busqueda:
        query = query.filter(Pieza.nombre.ilike(f'%{busqueda}%'))
    
    piezas = query.limit(50).all()
    
    from services.reservas_service import disponibilidad_pieza
    resultado = []
    for pieza in piezas:
        stock = disponibilidad_pieza(pieza)
        resultado.append({
            'id': pieza.id, 'nombre': pieza.nombre,
            'cantidad': stock['fisico'], 'reservado': stock['reservado'],
            'disponible': stock['disponible'], 'precio_venta': pieza.precio_venta,
            'unidad': pieza.unidad,
            'texto': f"{pieza.nombre} ({pieza.unidad}) - Disponible: {stock['disponible']:g}",
        })
    return jsonify(resultado)


@inventario_bp.route('/api/piezas')
@rol_requerido(['administrador', 'tecnico'])
def api_piezas():
    """API para buscar piezas por nombre (usada en formulario de órdenes)"""
    busqueda = request.args.get('q', '')
    query = Pieza.query
    
    if busqueda:
        query = query.filter(Pieza.nombre.ilike(f'%{busqueda}%'))
    
    piezas = query.limit(50).all()
    
    from services.reservas_service import disponibilidad_pieza
    resultado = []
    for pieza in piezas:
        stock = disponibilidad_pieza(pieza)
        resultado.append({
            'id': pieza.id,
            'texto': f"{pieza.nombre} ({pieza.unidad}) - Disponible: {stock['disponible']:g}",
            'precio': pieza.precio_venta,
            'unidad': pieza.unidad,
            'stock': stock['fisico'],
            'reservado': stock['reservado'],
            'disponible': stock['disponible'],
            'stock_bajo': stock['disponible'] <= float(pieza.cantidad_minima or 0),
        })
    return jsonify(resultado)


@inventario_bp.route('/categorias')
@rol_requerido(['administrador'])
def categorias():
    """Gestión de categorías de piezas"""
    categorias = CategoriaPieza.query.order_by(CategoriaPieza.nombre).all()
    return render_template('inventario/categorias.html', categorias=categorias)


@inventario_bp.route('/categorias/nuevo', methods=['POST'])
@rol_requerido(['administrador'])
def categorias_nuevo():
    """Crear nueva categoría"""
    nombre = request.form.get('nombre')
    
    if not nombre:
        flash('El nombre es obligatorio', 'warning')
        return redirect(url_for('inventario.categorias'))
    
    categoria = CategoriaPieza(nombre=nombre)
    db.session.add(categoria)
    db.session.commit()
    
    flash('Categoría creada correctamente', 'success')
    return redirect(url_for('inventario.categorias'))


@inventario_bp.route('/categorias/eliminar/<int:id>', methods=['POST'])
@rol_requerido(['administrador'])
def categorias_eliminar(id):
    """Eliminar categoría"""
    categoria = CategoriaPieza.query.get_or_404(id)
    
    # Verificar si tiene piezas asociadas
    if categoria.piezas:
        flash('No se puede eliminar: la categoría tiene piezas asociadas', 'danger')
        return redirect(url_for('inventario.categorias'))
    
    db.session.delete(categoria)
    db.session.commit()
    
    flash('Categoría eliminada correctamente', 'info')
    return redirect(url_for('inventario.categorias'))
