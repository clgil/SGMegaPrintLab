"""
Rutas de reportes para el Sistema de Gestión de Taller de Impresoras
Adaptado a la realidad cubana - Junio 2026
"""
from flask import Blueprint, render_template, request, make_response, jsonify, redirect, url_for, flash, send_file
from flask_login import login_required, current_user
from models import db, Orden, Pieza, MovimientoInventario, Cliente, Gasto, Configuracion, parsear_fecha_form
from datetime import date, datetime
import csv
import io
from routes.decorators import rol_requerido

reportes_bp = Blueprint('reportes', __name__, template_folder='../templates')


def _rango_fechas_form(fecha_inicio_raw, fecha_fin_raw):
    """Convierte los inputs type=date de los reportes en objetos date nativos.

    SQLAlchemy serializa date -> ISO para comparar contra columnas db.Date.
    Lanza ValueError si el formato es inválido.
    """
    fi = parsear_fecha_form(fecha_inicio_raw, tipo='date')
    ff = parsear_fecha_form(fecha_fin_raw, tipo='date')
    return fi, ff


def _rango_desde_request():
    """Lee y valida fecha_inicio/fecha_fin de la query string (exportaciones)."""
    fi_raw = request.args.get('fecha_inicio')
    ff_raw = request.args.get('fecha_fin')
    if not fi_raw or not ff_raw:
        raise ValueError('Debe indicar fecha_inicio y fecha_fin')
    fi, ff = _rango_fechas_form(fi_raw, ff_raw)
    if fi is None or ff is None:
        raise ValueError('Rango de fechas incompleto')
    if ff < fi:
        fi, ff = ff, fi
    return fi, ff


def _csv_celda(valor):
    """Escapa valores que podrían ejecutarse como fórmula en Excel/LibreOffice."""
    texto = '' if valor is None else str(valor)
    if texto.startswith(('=', '+', '-', '@', chr(9), chr(13))):
        texto = "'" + texto
    return texto


def _respuesta_csv(encabezado, filas, nombre_archivo):
    """Construye una respuesta CSV correcta (comillas, BOM UTF-8, fórmulas)."""
    output = io.StringIO(newline='')
    writer = csv.writer(output)
    writer.writerow(encabezado)
    for fila in filas:
        writer.writerow([_csv_celda(v) for v in fila])
    contenido = (chr(0xFEFF) + output.getvalue()).encode('utf-8')
    response = make_response(contenido)
    response.headers['Content-Type'] = 'text/csv; charset=utf-8'
    response.headers['Content-Disposition'] = f'attachment; filename={nombre_archivo}'
    return response


@reportes_bp.route('/')
@rol_requerido(['administrador'])
def index():
    """Página principal de reportes"""
    return render_template('reportes/index.html')


@reportes_bp.route('/gastos', methods=['GET', 'POST'])
@rol_requerido(['administrador'])
def gastos():
    """Gestión de gastos operativos"""
    if request.method == 'POST':
        # Añadir nuevo gasto
        descripcion = request.form.get('descripcion')
        monto = float(request.form.get('monto', 0))
        # Input type=date -> objeto date nativo (columna db.Date); vacío = hoy
        try:
            fecha = parsear_fecha_form(
                request.form.get('fecha') or None, tipo='date') or date.today()
        except ValueError as e:
            flash(f'Fecha del gasto inválida: {e}', 'danger')
            return redirect(url_for('reportes.gastos'))
        
        if not descripcion or monto <= 0:
            flash('Descripción y monto válido son obligatorios', 'warning')
            return redirect(url_for('reportes.gastos'))
        
        nuevo_gasto = Gasto(descripcion=descripcion, monto=monto, fecha=fecha)
        db.session.add(nuevo_gasto)
        db.session.commit()
        
        flash('Gasto registrado correctamente', 'success')
        return redirect(url_for('reportes.gastos'))
    
    # Listar gastos (últimos 50) y total real de TODOS los gastos.
    gastos_lista = Gasto.query.order_by(Gasto.fecha.desc()).limit(50).all()
    total_gastos = db.session.query(db.func.sum(Gasto.monto)).scalar() or 0
    fecha_actual = date.today().isoformat()  # valor por defecto para <input type=date>
    
    return render_template('reportes/gastos.html', gastos=gastos_lista, total_gastos=total_gastos, fecha_actual=fecha_actual)


@reportes_bp.route('/gastos/eliminar/<int:id>', methods=['POST'])
@rol_requerido(['administrador'])
def eliminar_gasto(id):
    """Eliminar un gasto"""
    gasto = Gasto.query.get_or_404(id)
    db.session.delete(gasto)
    db.session.commit()
    flash('Gasto eliminado correctamente', 'info')
    return redirect(url_for('reportes.gastos'))


@reportes_bp.route('/finanzas/configuracion', methods=['GET', 'POST'])
@rol_requerido(['administrador'])
def configuracion_financiera():
    """Configuración de parámetros tributarios"""
    if request.method == 'POST':
        # Guardar configuración tributaria
        config_keys = [
            'regimen_fiscal', 'cuota_fija_mensual',
            'tasa_isip_1', 'tasa_isip_2', 'tasa_isip_3', 'tasa_isip_4', 'tasa_isip_5', 'tasa_isip_6',
            'limite_isip_1', 'limite_isip_2', 'limite_isip_3', 'limite_isip_4', 'limite_isip_5',
            'seguridad_social_porcentaje', 'seguridad_social_base'
        ]
        
        for clave in config_keys:
            valor = request.form.get(clave, '')
            if valor:
                config = Configuracion.query.filter_by(clave=clave).first()
                if config:
                    config.valor = valor
                else:
                    config = Configuracion(clave=clave, valor=valor)
                    db.session.add(config)
        
        db.session.commit()
        flash('Configuración tributaria guardada correctamente', 'success')
        return redirect(url_for('reportes.configuracion_financiera'))
    
    # Cargar configuración actual
    config = {}
    for c in Configuracion.query.all():
        config[c.clave] = c.valor
    
    return render_template('reportes/config_financiera.html', config=config)


@reportes_bp.route('/ingresos', methods=['GET', 'POST'])
@rol_requerido(['administrador'])
def ingresos():
    """Reporte de ingresos por rango de fechas"""
    if request.method == 'POST':
        fecha_inicio = request.form.get('fecha_inicio')
        fecha_fin = request.form.get('fecha_fin')
        
        if not fecha_inicio or not fecha_fin:
            flash('Ambas fechas son obligatorias', 'warning')
            return redirect(url_for('reportes.ingresos'))
        
        # Parsear inputs type=date a objetos date nativos (comparables con db.Date)
        try:
            fecha_inicio, fecha_fin = _rango_fechas_form(fecha_inicio, fecha_fin)
        except ValueError as e:
            flash(f'Rango de fechas inválido: {e}', 'danger')
            return redirect(url_for('reportes.ingresos'))

        # Consultar órdenes entregadas en el rango
        ordenes = Orden.query.filter(
            Orden.estado == 'Entregado',
            Orden.fecha_entrega >= fecha_inicio,
            Orden.fecha_entrega <= fecha_fin
        ).order_by(Orden.fecha_entrega.desc()).all()
        
        total_ingresos = sum(o.costo_total for o in ordenes)
        
        return render_template('reportes/ingresos.html', 
                             ordenes=ordenes, 
                             total_ingresos=total_ingresos,
                             fecha_inicio=fecha_inicio.isoformat(),
                             fecha_fin=fecha_fin.isoformat())
    
    return render_template('reportes/ingresos_form.html')


@reportes_bp.route('/ordenes_estado')
@rol_requerido(['administrador'])
def ordenes_estado():
    """Reporte de órdenes agrupadas por estado"""
    from sqlalchemy import func
    
    # Órdenes por estado
    resultados = db.session.query(Orden.estado, func.count(Orden.id)).group_by(Orden.estado).all()
    
    # Total de órdenes
    total = sum(r[1] for r in resultados)
    
    return render_template('reportes/ordenes_estado.html', 
                         resultados=resultados, 
                         total=total)


@reportes_bp.route('/piezas_utilizadas', methods=['GET', 'POST'])
@rol_requerido(['administrador'])
def piezas_utilizadas():
    """Reporte de piezas más utilizadas en un período"""
    if request.method == 'POST':
        fecha_inicio = request.form.get('fecha_inicio')
        fecha_fin = request.form.get('fecha_fin')
        
        if not fecha_inicio or not fecha_fin:
            flash('Ambas fechas son obligatorias', 'warning')
            return redirect(url_for('reportes.piezas_utilizadas'))
        
        # Parsear inputs type=date a objetos date nativos (comparables con db.Date)
        try:
            fecha_inicio, fecha_fin = _rango_fechas_form(fecha_inicio, fecha_fin)
        except ValueError as e:
            flash(f'Rango de fechas inválido: {e}', 'danger')
            return redirect(url_for('reportes.piezas_utilizadas'))

        # Consultar movimientos de salida en el rango
        from sqlalchemy import func
        
        resultados = db.session.query(
            Pieza.nombre,
            Pieza.unidad,
            func.sum(MovimientoInventario.cantidad).label('cantidad_total')
        ).join(MovimientoInventario).join(Orden).filter(
            MovimientoInventario.tipo == 'salida',
            Orden.fecha_entrega >= fecha_inicio,
            Orden.fecha_entrega <= fecha_fin
        ).group_by(Pieza.id).order_by(func.sum(MovimientoInventario.cantidad).desc()).limit(50).all()
        
        return render_template('reportes/piezas_utilizadas.html', 
                             resultados=resultados,
                             fecha_inicio=fecha_inicio.isoformat(),
                             fecha_fin=fecha_fin.isoformat())
    
    return render_template('reportes/piezas_utilizadas.html')


@reportes_bp.route('/clientes_activos')
@rol_requerido(['administrador'])
def clientes_activos():
    """Reporte de clientes con más órdenes"""
    from sqlalchemy import func
    
    resultados = db.session.query(
        Cliente.nombre,
        Cliente.telefono,
        func.count(Orden.id).label('total_ordenes')
    ).join(Orden).group_by(Cliente.id).order_by(func.count(Orden.id).desc()).limit(50).all()
    
    return render_template('reportes/clientes_activos.html', resultados=resultados)


@reportes_bp.route('/exportar_csv/<tipo>')
@rol_requerido(['administrador'])
def exportar_csv(tipo):
    """Exportar reporte a CSV (fechas validadas, CSV escapado y con BOM)."""
    from sqlalchemy import func

    if tipo == 'ingresos':
        try:
            fecha_inicio, fecha_fin = _rango_desde_request()
        except ValueError as e:
            flash('Rango de fechas inválido: ' + str(e), 'danger')
            return redirect(url_for('reportes.ingresos'))

        ordenes = Orden.query.filter(
            Orden.estado == 'Entregado',
            Orden.fecha_entrega >= fecha_inicio,
            Orden.fecha_entrega <= fecha_fin
        ).all()

        filas = [
            [o.numero_orden, o.fecha_entrega, o.cliente.nombre if o.cliente else '', f'{o.costo_total:.2f}']
            for o in ordenes
        ]
        nombre = f'ingresos_{fecha_inicio.isoformat()}_{fecha_fin.isoformat()}.csv'
        return _respuesta_csv(['Número Orden', 'Fecha', 'Cliente', 'Total'], filas, nombre)

    if tipo == 'piezas':
        try:
            fecha_inicio, fecha_fin = _rango_desde_request()
        except ValueError as e:
            flash('Rango de fechas inválido: ' + str(e), 'danger')
            return redirect(url_for('reportes.piezas_utilizadas'))

        resultados = db.session.query(
            Pieza.nombre,
            Pieza.unidad,
            func.sum(MovimientoInventario.cantidad).label('cantidad_total')
        ).join(MovimientoInventario).join(Orden).filter(
            MovimientoInventario.tipo == 'salida',
            Orden.fecha_entrega >= fecha_inicio,
            Orden.fecha_entrega <= fecha_fin
        ).group_by(Pieza.id).order_by(func.sum(MovimientoInventario.cantidad).desc()).all()

        filas = [[r.nombre, r.unidad, r.cantidad_total] for r in resultados]
        nombre = f'piezas_{fecha_inicio.isoformat()}_{fecha_fin.isoformat()}.csv'
        return _respuesta_csv(['Pieza', 'Unidad', 'Cantidad Total'], filas, nombre)

    flash('Tipo de reporte no válido', 'danger')
    return redirect(url_for('reportes.index'))


@reportes_bp.route('/exportar_pdf/<tipo>')
@rol_requerido(['administrador'])
def exportar_pdf(tipo):
    """Exportar reporte a PDF usando el servicio centralizado (fpdf2)."""
    from sqlalchemy import func
    from services.pdf_service import pdf_service

    if tipo == 'ingresos':
        try:
            fecha_inicio, fecha_fin = _rango_desde_request()
        except ValueError as e:
            flash('Rango de fechas inválido: ' + str(e), 'danger')
            return redirect(url_for('reportes.ingresos'))

        ordenes = Orden.query.filter(
            Orden.estado == 'Entregado',
            Orden.fecha_entrega >= fecha_inicio,
            Orden.fecha_entrega <= fecha_fin
        ).all()

        filas = []
        total_general = 0
        for o in ordenes:
            nombre_cliente = pdf_service.truncar(o.cliente.nombre if o.cliente else '', 35)
            filas.append([
                o.numero_orden,
                str(o.fecha_entrega),
                nombre_cliente,
                f'{o.costo_total:.2f}',
            ])
            total_general += o.costo_total

        buffer = pdf_service.generar_tabla(
            titulo='Reporte de Ingresos',
            subtitulo=f'Periodo: {fecha_inicio} a {fecha_fin}',
            encabezados=['Numero Orden', 'Fecha', 'Cliente', 'Total'],
            filas=filas,
            anchos=[40, 30, 80, 40],
            alineaciones=['L', 'C', 'L', 'R'],
            fila_total=('TOTAL GENERAL:', f'{total_general:.2f}'),
        )
        if buffer is None:
            flash('No se pudo generar el PDF del reporte de ingresos', 'danger')
            return redirect(url_for('reportes.index'))

        return send_file(
            buffer,
            mimetype='application/pdf',
            as_attachment=True,
            download_name=f'ingresos_{fecha_inicio}_{fecha_fin}.pdf'
        )

    elif tipo == 'piezas':
        try:
            fecha_inicio, fecha_fin = _rango_desde_request()
        except ValueError as e:
            flash('Rango de fechas inválido: ' + str(e), 'danger')
            return redirect(url_for('reportes.piezas_utilizadas'))

        resultados = db.session.query(
            Pieza.nombre,
            Pieza.unidad,
            func.sum(MovimientoInventario.cantidad).label('cantidad_total')
        ).join(MovimientoInventario).join(Orden).filter(
            MovimientoInventario.tipo == 'salida',
            Orden.fecha_entrega >= fecha_inicio,
            Orden.fecha_entrega <= fecha_fin
        ).group_by(Pieza.id).order_by(func.sum(MovimientoInventario.cantidad).desc()).all()

        filas = [
            [pdf_service.truncar(r.nombre, 45), r.unidad, str(r.cantidad_total)]
            for r in resultados
        ]

        buffer = pdf_service.generar_tabla(
            titulo='Reporte de Piezas Utilizadas',
            subtitulo=f'Periodo: {fecha_inicio} a {fecha_fin}',
            encabezados=['Pieza', 'Unidad', 'Cantidad Total'],
            filas=filas,
            anchos=[100, 50, 40],
            alineaciones=['L', 'L', 'C'],
        )
        if buffer is None:
            flash('No se pudo generar el PDF del reporte de piezas', 'danger')
            return redirect(url_for('reportes.index'))

        return send_file(
            buffer,
            mimetype='application/pdf',
            as_attachment=True,
            download_name=f'piezas_{fecha_inicio}_{fecha_fin}.pdf'
        )

    elif tipo == 'clientes':
        # Clientes más activos
        resultados = db.session.query(
            Cliente.id,
            Cliente.nombre,
            Cliente.telefono,
            func.count(Orden.id).label('total_ordenes')
        ).join(Orden).group_by(Cliente.id).order_by(func.count(Orden.id).desc()).limit(50).all()

        filas = [
            [
                str(i),
                pdf_service.truncar(r.nombre, 35),
                r.telefono or '',
                str(r.total_ordenes),
            ]
            for i, r in enumerate(resultados, 1)
        ]

        buffer = pdf_service.generar_tabla(
            titulo='Reporte de Clientes Activos',
            subtitulo='Top 50 clientes por número de órdenes',
            encabezados=['#', 'Cliente', 'Telefono', 'Total Ordenes'],
            filas=filas,
            anchos=[15, 90, 50, 35],
            alineaciones=['C', 'L', 'L', 'C'],
        )
        if buffer is None:
            flash('No se pudo generar el PDF del reporte de clientes', 'danger')
            return redirect(url_for('reportes.index'))

        return send_file(
            buffer,
            mimetype='application/pdf',
            as_attachment=True,
            download_name='clientes_activos.pdf'
        )

    flash('Tipo de reporte no válido', 'danger')
    return redirect(url_for('reportes.index'))
