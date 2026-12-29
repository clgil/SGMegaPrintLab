"""
Rutas de gestión de usuarios para el Sistema de Gestión de Taller de Impresoras
Adaptado a la realidad cubana - Junio 2026

Módulo exclusivo para administradores
"""
from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify, current_app
from models import db, Usuario, Cliente, Tecnico
from routes.decorators import rol_requerido

usuarios_bp = Blueprint('usuarios', __name__, template_folder='../templates')


@usuarios_bp.route('/')
@rol_requerido(['administrador'])
def index():
    """Listado de todos los usuarios con paginación y búsqueda"""
    pagina = request.args.get('pagina', 1, type=int)
    busqueda = request.args.get('busqueda', '')
    
    query = Usuario.query
    
    if busqueda:
        # Búsqueda por nombre o usuario
        query = query.filter(
            (Usuario.nombre.ilike(f'%{busqueda}%')) | 
            (Usuario.usuario.ilike(f'%{busqueda}%'))
        )
    
    # Paginación de 20 registros
    usuarios_pagina = query.order_by(Usuario.usuario).paginate(page=pagina, per_page=20, error_out=False)
    
    return render_template('usuarios/index.html', 
                         usuarios=usuarios_pagina, 
                         busqueda=busqueda,
                         pagina_actual=pagina)


@usuarios_bp.route('/nuevo', methods=['GET', 'POST'])
@rol_requerido(['administrador'])
def nuevo():
    """Crear nuevo usuario"""
    if request.method == 'POST':
        nombre = request.form.get('nombre')
        usuario_nombre = request.form.get('usuario')
        password = request.form.get('password')
        rol = request.form.get('rol')
        cliente_id = request.form.get('cliente_id', type=int)
        tecnico_id = request.form.get('tecnico_id', type=int)
        activo = 1 if request.form.get('activo') else 0
        
        # Validaciones
        if not nombre or not usuario_nombre or not password or not rol:
            flash('Todos los campos obligatorios deben ser completados', 'warning')
            return redirect(url_for('usuarios.nuevo'))
        
        if rol not in Usuario.ROLES_VALIDOS:
            flash('El rol seleccionado no es válido', 'warning')
            return redirect(url_for('usuarios.nuevo'))
        
        # Verificar que el nombre de usuario sea único
        if Usuario.query.filter_by(usuario=usuario_nombre).first():
            flash('El nombre de usuario ya está en uso', 'warning')
            return redirect(url_for('usuarios.nuevo'))
        
        # Cada cuenta técnica debe quedar vinculada a su ficha de técnico.
        if rol == 'cliente' and not cliente_id:
            flash('Para un usuario tipo cliente, debe seleccionar un cliente existente', 'warning')
            return redirect(url_for('usuarios.nuevo'))
        if rol == 'tecnico' and (not tecnico_id or not Tecnico.query.filter_by(id=tecnico_id, activo=1).first()):
            flash('Para un usuario técnico, seleccione una ficha de técnico activa.', 'warning')
            return redirect(url_for('usuarios.nuevo'))
        
        usuario = Usuario(
            nombre=nombre,
            usuario=usuario_nombre,
            rol=rol,
            activo=activo,
            cliente_id=cliente_id if rol == 'cliente' else None,
            tecnico_id=tecnico_id if rol == 'tecnico' else None
        )
        usuario.set_password(password)
        
        db.session.add(usuario)
        db.session.commit()
        
        flash('Usuario creado correctamente', 'success')
        return redirect(url_for('usuarios.index'))
    
    clientes = Cliente.query.filter_by(activo=1).order_by(Cliente.nombre).all()
    tecnicos = Tecnico.query.filter_by(activo=1).order_by(Tecnico.nombre).all()
    return render_template('usuarios/formulario.html', 
                         usuario=None, accion='Crear', clientes=clientes, tecnicos=tecnicos)


@usuarios_bp.route('/editar/<int:id>', methods=['GET', 'POST'])
@rol_requerido(['administrador'])
def editar(id):
    """Editar usuario existente"""
    usuario = Usuario.query.get_or_404(id)
    
    if request.method == 'POST':
        nombre = request.form.get('nombre')
        usuario_nombre = request.form.get('usuario')
        password = request.form.get('password')
        rol = request.form.get('rol')
        cliente_id = request.form.get('cliente_id', type=int)
        tecnico_id = request.form.get('tecnico_id', type=int)
        activo = 1 if request.form.get('activo') else 0
        
        # Validaciones
        if not nombre or not usuario_nombre or not rol:
            flash('Todos los campos obligatorios deben ser completados', 'warning')
            return redirect(url_for('usuarios.editar', id=id))
        
        if rol not in Usuario.ROLES_VALIDOS:
            flash('El rol seleccionado no es válido', 'warning')
            return redirect(url_for('usuarios.editar', id=id))
        
        # Verificar que el nombre de usuario sea único (excepto para el usuario actual)
        usuario_existente = Usuario.query.filter_by(usuario=usuario_nombre).first()
        if usuario_existente and usuario_existente.id != id:
            flash('El nombre de usuario ya está en uso por otro usuario', 'warning')
            return redirect(url_for('usuarios.editar', id=id))
        
        if rol == 'cliente' and not cliente_id:
            flash('Para un usuario tipo cliente, debe seleccionar un cliente existente', 'warning')
            return redirect(url_for('usuarios.editar', id=id))
        if rol == 'tecnico' and (not tecnico_id or not Tecnico.query.filter_by(id=tecnico_id, activo=1).first()):
            flash('Para un usuario técnico, seleccione una ficha de técnico activa.', 'warning')
            return redirect(url_for('usuarios.editar', id=id))

        # Actualizar datos
        usuario.nombre = nombre
        usuario.usuario = usuario_nombre
        usuario.rol = rol
        usuario.activo = activo
        
        # Si hay contraseña nueva, actualizarla
        if password:
            usuario.set_password(password)
        
        # Manejar cliente_id según el rol
        if rol == 'cliente':
            usuario.cliente_id = cliente_id
        else:
            usuario.cliente_id = None
        usuario.tecnico_id = tecnico_id if rol == 'tecnico' else None
        
        db.session.commit()
        
        flash('Usuario actualizado correctamente', 'success')
        return redirect(url_for('usuarios.index'))
    
    clientes = Cliente.query.filter_by(activo=1).order_by(Cliente.nombre).all()
    tecnicos = Tecnico.query.filter_by(activo=1).order_by(Tecnico.nombre).all()
    return render_template('usuarios/formulario.html', 
                         usuario=usuario, accion='Editar', clientes=clientes, tecnicos=tecnicos)


@usuarios_bp.route('/eliminar/<int:id>', methods=['POST'])
@rol_requerido(['administrador'])
def eliminar(id):
    """Eliminación lógica de usuario (desactivar)"""
    usuario = Usuario.query.get_or_404(id)
    
    # No permitir desactivar el último administrador
    if usuario.rol == 'administrador':
        admins_activos = Usuario.query.filter_by(rol='administrador', activo=1).all()
        if len(admins_activos) <= 1:
            flash('No se puede desactivar el último administrador del sistema', 'error')
            return redirect(url_for('usuarios.index'))
    
    usuario.activo = 0
    db.session.commit()
    
    flash('Usuario desactivado correctamente', 'info')
    return redirect(url_for('usuarios.index'))


@usuarios_bp.route('/cambiar_estado/<int:id>', methods=['POST'])
@rol_requerido(['administrador'])
def cambiar_estado(id):
    """Activar/desactivar usuario"""
    usuario = Usuario.query.get_or_404(id)
    
    # No permitir desactivar el último administrador
    if usuario.activo == 1 and usuario.rol == 'administrador':
        admins_activos = Usuario.query.filter_by(rol='administrador', activo=1).all()
        if len(admins_activos) <= 1:
            flash('No se puede desactivar el último administrador del sistema', 'error')
            return redirect(url_for('usuarios.index'))
    
    usuario.activo = 0 if usuario.activo == 1 else 1
    db.session.commit()
    
    estado = 'activado' if usuario.activo == 1 else 'desactivado'
    flash(f'Usuario {estado} correctamente', 'success')
    return redirect(url_for('usuarios.index'))


@usuarios_bp.route('/api/verificar_usuario')
@rol_requerido(['administrador'])
def api_verificar_usuario():
    """API para verificar si un nombre de usuario ya existe"""
    usuario_nombre = request.args.get('usuario', '')
    excluir_id = request.args.get('excluir_id', type=int)
    
    query = Usuario.query.filter_by(usuario=usuario_nombre)
    
    if excluir_id:
        query = query.filter(Usuario.id != excluir_id)
    
    existe = query.first() is not None
    
    return jsonify({'existe': existe})


@usuarios_bp.route('/solicitudes')
@rol_requerido(['administrador'])
def solicitudes():
    """Solicitudes de acceso de clientes pendientes de vinculación."""
    pendientes = (Usuario.query.filter_by(rol='cliente', activo=0, cliente_id=None)
                  .filter(Usuario.solicitud_nombre.isnot(None))
                  .order_by(Usuario.id.asc()).all())
    clientes = Cliente.query.filter_by(activo=1).order_by(Cliente.nombre).all()
    return render_template('usuarios/solicitudes.html', pendientes=pendientes, clientes=clientes)


@usuarios_bp.route('/solicitudes/<int:id>/aprobar', methods=['POST'])
@rol_requerido(['administrador'])
def aprobar_solicitud(id):
    """Vincula una solicitud a una ficha existente o crea una ficha nueva."""
    usuario = Usuario.query.filter_by(id=id, rol='cliente', activo=0, cliente_id=None).first_or_404()
    cliente_id = request.form.get('cliente_id', type=int)
    crear_nuevo = request.form.get('crear_nuevo') == '1'
    try:
        if crear_nuevo:
            if not usuario.solicitud_nombre:
                raise ValueError('La solicitud no contiene un nombre válido.')
            cliente = Cliente(
                nombre=usuario.solicitud_nombre.strip(),
                telefono=(usuario.solicitud_telefono or '').strip(),
                direccion=(usuario.solicitud_direccion or '').strip(),
                tipo_cliente=usuario.solicitud_tipo_cliente
                    if Cliente.es_tipo_valido(usuario.solicitud_tipo_cliente) else 'Persona natural',
                activo=1,
            )
            db.session.add(cliente)
            db.session.flush()
        else:
            cliente = db.session.get(Cliente, cliente_id) if cliente_id else None
            if cliente is None or cliente.activo != 1:
                raise ValueError('Selecciona una ficha de cliente activa o elige crear una nueva.')
        # Una ficha no debe quedar vinculada a varias cuentas públicas sin una
        # decisión explícita del administrador.
        otra_cuenta = Usuario.query.filter(Usuario.cliente_id == cliente.id, Usuario.id != usuario.id, Usuario.rol == 'cliente', Usuario.activo == 1).first()
        if otra_cuenta:
            raise ValueError('Esta ficha ya tiene una cuenta de portal activa.')
        usuario.cliente_id = cliente.id
        usuario.activo = 1
        usuario.nombre = usuario.solicitud_nombre or usuario.nombre
        usuario.solicitud_nombre = None
        usuario.solicitud_telefono = None
        usuario.solicitud_direccion = None
        usuario.solicitud_tipo_cliente = None
        db.session.commit()
        flash(f'Cuenta {usuario.usuario} aprobada y vinculada a {cliente.nombre}.', 'success')
    except ValueError as exc:
        db.session.rollback()
        flash(str(exc), 'warning')
    except Exception:
        db.session.rollback()
        current_app.logger.exception('Error al aprobar solicitud de usuario %s', id)
        flash('No se pudo aprobar la solicitud. No se realizaron cambios.', 'danger')
    return redirect(url_for('usuarios.solicitudes'))


@usuarios_bp.route('/solicitudes/<int:id>/rechazar', methods=['POST'])
@rol_requerido(['administrador'])
def rechazar_solicitud(id):
    """Elimina la cuenta pendiente solicitada; no modifica clientes existentes."""
    usuario = Usuario.query.filter_by(id=id, rol='cliente', activo=0, cliente_id=None).first_or_404()
    db.session.delete(usuario)
    db.session.commit()
    flash('Solicitud rechazada. No se modificó ninguna ficha de cliente.', 'info')
    return redirect(url_for('usuarios.solicitudes'))
