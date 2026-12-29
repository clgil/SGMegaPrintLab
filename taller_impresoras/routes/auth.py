"""
Rutas de autenticación para el Sistema de Gestión de Taller de Impresoras
Adaptado a la realidad cubana - Junio 2026
"""
import re
import logging
from urllib.parse import urlsplit

from flask import (Blueprint, current_app, flash, redirect, render_template,
                   request, url_for)
from flask_login import login_user, logout_user, login_required, current_user
from models import db, Usuario, Cliente
from routes.validators import PasswordValidator, UsernameValidator
from services.rate_limit_service import (
    esta_bloqueado as _esta_bloqueado,
    registrar_fallo as _registrar_fallo,
    limpiar_intentos as _limpiar_intentos,
)

logger = logging.getLogger(__name__)


auth_bp = Blueprint('auth', __name__, template_folder='../templates')


# ---------------------------------------------------------------------------
# Protección anti fuerza bruta persistente (tabla login_intentos).
# Funciona entre varios workers; si la tabla no existe cae a memoria.
# ---------------------------------------------------------------------------


def _clave_intento():
    # No leer X-Forwarded-For directamente: un atacante podría rotarla en cada
    # intento y saltarse el límite. Si hay proxy, ProxyFix (TRUST_PROXY=1) ya
    # reescribe remote_addr con la IP real.
    ip = request.remote_addr or 'desconocida'
    return f'{ip}|{(request.form.get("usuario") or "").strip().lower()}'


def _destino_local(target):
    """True solo para rutas relativas internas ('/algo'), nunca URLs externas.

    Bloquea open redirects: '//evil.com', 'https://evil.com',
    '\\\\evil.com' y variantes.
    """
    if not target:
        return False
    partes = urlsplit(target)
    if partes.scheme or partes.netloc:
        return False
    return target.startswith('/') and not target.startswith('//') and not target.startswith('/\\')



@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """Formulario de inicio de sesión con mensajes de error detallados"""
    if request.method == 'POST':
        usuario = (request.form.get('usuario') or '').strip()
        password = request.form.get('password') or ''
        clave = _clave_intento()

        if _esta_bloqueado(clave):
            current_app.logger.warning(
                'Login bloqueado por rate limit usuario=%s ip=%s',
                usuario or '-', request.remote_addr or '-')
            flash('Demasiados intentos fallidos. Espere unos minutos e intente de nuevo.', 'danger')
            return render_template('login.html'), 429

        if not usuario or not password:
            flash('Usuario y contraseña son obligatorios', 'warning')
            return render_template('login.html')

        user = Usuario.query.filter_by(usuario=usuario).first()

        # Mensaje genérico: NO revelar si el usuario existe, si está
        # desactivado o si la contraseña es incorrecta (evita enumeración).
        credenciales_ok = bool(user and user.activo == 1 and user.check_password(password))
        if not credenciales_ok:
            _registrar_fallo(clave)
            current_app.logger.warning(
                'Login fallido usuario=%s ip=%s',
                usuario or '-', request.remote_addr or '-')
            flash('Usuario o contraseña incorrectos, o cuenta no disponible.', 'danger')
            return render_template('login.html')

        # Login exitoso
        _limpiar_intentos(clave)
        login_user(user)
        current_app.logger.info(
            'Login correcto usuario=%s ip=%s',
            user.usuario, request.remote_addr or '-')
        from flask import session
        session['user_rol'] = user.rol

        # Advertencia para cambiar contraseña si es usuario por defecto
        if user.usuario == 'admin' and user.check_password('admin123'):
            flash('⚠️ La contraseña del administrador es la antigua por defecto. Cámbiela ahora.', 'warning')

        next_page = request.args.get('next')
        flash('¡Bienvenido!', 'success')
        if not _destino_local(next_page):
            next_page = url_for('dashboard')
        return redirect(next_page)

    return render_template('login.html')


@auth_bp.route('/registro', methods=['GET', 'POST'])
def registro():
    """Formulario de solicitud de acceso para nuevos clientes."""
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    if request.method == 'POST':
        usuario_nombre = request.form.get('usuario')
        password = request.form.get('password')
        password_confirm = request.form.get('password_confirm')
        nombre_completo = request.form.get('nombre_completo')
        telefono = request.form.get('telefono')
        direccion = request.form.get('direccion')
        tipo_cliente = request.form.get('tipo_cliente') or 'Persona natural'
        if not Cliente.es_tipo_valido(tipo_cliente):
            flash('El tipo de cliente seleccionado no es válido.', 'warning')
            return redirect(url_for('auth.registro'))
        
        # Validar nombre de usuario
        valido_usuario, msg_usuario = UsernameValidator.validar(usuario_nombre)
        if not valido_usuario:
            flash(msg_usuario, 'warning')
            return redirect(url_for('auth.registro'))
        
        # Validar contraseña
        if not password:
            flash('La contraseña es obligatoria', 'warning')
            return redirect(url_for('auth.registro'))
        
        if password != password_confirm:
            flash('Las contraseñas no coinciden', 'danger')
            return redirect(url_for('auth.registro'))
        
        valido_pwd, msg_pwd = PasswordValidator.validar(password)
        if not valido_pwd:
            flash(f'Contraseña débil: {msg_pwd}', 'warning')
            return redirect(url_for('auth.registro'))
        
        # Validar nombre completo
        if not nombre_completo or len(nombre_completo) < 3:
            flash('El nombre completo es obligatorio (mínimo 3 caracteres)', 'warning')
            return redirect(url_for('auth.registro'))
        
        # Validar teléfono (el formulario de registro NO pide email).
        # Se permiten dígitos, '+', espacios, guiones y paréntesis.
        if telefono:
            solo_digitos = re.sub(r'[^\d]', '', telefono)
            if len(solo_digitos) < 6 or not re.fullmatch(r'[\d+\s().-]{6,30}', telefono.strip()):
                flash('El teléfono no es válido. Use solo números, espacios, +, guiones o paréntesis.', 'warning')
                return redirect(url_for('auth.registro'))
        
        # Verificar que el usuario no exista
        usuario_existente = Usuario.query.filter_by(usuario=usuario_nombre).first()
        if usuario_existente:
            flash('El nombre de usuario ya está en uso. Por favor, elija otro.', 'danger')
            return redirect(url_for('auth.registro'))
        
        try:
            # La cuenta queda pendiente: nunca se crea ni se vincula automáticamente
            # una ficha de cliente a partir de datos autodeclarados. El taller
            # aprobará y vinculará la cuenta desde el panel de solicitudes.
            nuevo_usuario = Usuario(
                nombre=nombre_completo,
                usuario=usuario_nombre,
                rol='cliente',
                activo=0,
                cliente_id=None,
                solicitud_nombre=nombre_completo.strip(),
                solicitud_telefono=(telefono or '').strip(),
                solicitud_direccion=(direccion or '').strip(),
                solicitud_tipo_cliente=tipo_cliente,
            )
            nuevo_usuario.set_password(password)
            db.session.add(nuevo_usuario)
            db.session.commit()

            flash('Solicitud recibida. El taller revisará tus datos y activará el acceso cuando vincule tu cuenta con su ficha de cliente.', 'success')
            return redirect(url_for('auth.login'))
        except Exception:
            db.session.rollback()
            logger.exception('Error interno durante el registro de un usuario')
            flash('No se pudo enviar la solicitud. Revise los datos e inténtelo nuevamente.', 'danger')
            return redirect(url_for('auth.registro'))
    
    password_requirements = PasswordValidator.get_requirements()
    return render_template('auth/registro.html', password_requirements=password_requirements)


@auth_bp.route('/logout', methods=['POST'])
@login_required
def logout():
    """Cerrar sesión (POST + CSRF para evitar cierre de sesión por terceros)."""
    logout_user()
    flash('Sesión cerrada correctamente', 'info')
    return redirect(url_for('auth.login'))


@auth_bp.route('/cambiar_password', methods=['GET', 'POST'])
@login_required
def cambiar_password():
    """Cambiar contraseña del usuario actual con validación fuerte"""
    if request.method == 'POST':
        password_actual = request.form.get('password_actual')
        password_nuevo = request.form.get('password_nuevo')
        password_confirm = request.form.get('password_confirm')
        
        if not current_user.check_password(password_actual):
            flash('La contraseña actual es incorrecta', 'danger')
            return redirect(url_for('auth.cambiar_password'))
        
        if password_nuevo != password_confirm:
            flash('Las contraseñas nuevas no coinciden', 'danger')
            return redirect(url_for('auth.cambiar_password'))
        
        # Validar que la nueva contraseña sea fuerte
        valido, mensaje = PasswordValidator.validar(password_nuevo)
        if not valido:
            flash(f'La nueva contraseña no cumple los requisitos: {mensaje}', 'warning')
            return redirect(url_for('auth.cambiar_password'))
        
        # Evitar reutilizar la misma contraseña
        if current_user.check_password(password_nuevo):
            flash('La nueva contraseña no puede ser igual a la anterior', 'warning')
            return redirect(url_for('auth.cambiar_password'))
        
        try:
            current_user.set_password(password_nuevo)
            db.session.commit()
            flash('✓ Contraseña cambiada correctamente', 'success')
            return redirect(url_for('dashboard'))
        except Exception:
            db.session.rollback()
            logger.exception('Error interno al cambiar la contraseña del usuario %s', current_user.get_id())
            flash('No se pudo cambiar la contraseña. Inténtelo nuevamente.', 'danger')
            return redirect(url_for('auth.cambiar_password'))
    
    password_requirements = PasswordValidator.get_requirements()
    return render_template('auth/cambiar_password.html', password_requirements=password_requirements)
