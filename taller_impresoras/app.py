"""
Sistema de Gestión para Taller de Reparación y Mantenimiento de Impresoras
Adaptado a la realidad cubana - Junio 2026

Punto de entrada de la aplicación Flask
"""
import os
import secrets
import click
from flask import (Flask, g, jsonify, render_template, request)
from flask_login import login_required, current_user
from datetime import date, datetime

# Importar configuración
from config import config
from services.extensions import db, login_manager, init_extensions
from flask_wtf.csrf import CSRFError

# Importar modelos después de inicializar db
from models import Usuario, Dispositivo, Tecnico, Pieza, Orden, Configuracion, AuditLog

# Re-exportar el parser desde models para mantener una única implementación


def create_app(config_name=None):
    """Factory function para crear la aplicación Flask"""
    
    if config_name is None:
        config_name = os.getenv('FLASK_ENV', 'development')
    
    app = Flask(__name__)

    # Cargar configuración. Si el nombre es inválido, usar development.
    config_cls = config.get(config_name, config['default'])
    app.config.from_object(config_cls)

    # Validaciones específicas del entorno. ProductionConfig.init_app() aborta
    # el arranque si SECRET_KEY falta o es la clave de ejemplo.
    init_app = getattr(config_cls, 'init_app', None)
    if callable(init_app):
        init_app(app)

    # Inicializar extensiones (SQLAlchemy, Flask-Login y Flask-Migrate/Alembic).
    # migrate.init_app() se ejecuta dentro de init_extensions: los comandos
    # `flask db init | migrate | upgrade | downgrade` quedan disponibles.
    init_extensions(app)

    # Logging operativo (consola + archivo rotativo + una línea por petición).
    from utils.logging_config import configurar_logging
    configurar_logging(app)
    
    # Registrar blueprints
    from routes import register_blueprints
    register_blueprints(app)
    
    # Configurar carga de usuario para Flask-Login
    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(Usuario, int(user_id))
    
    # Registrar rutas principales
    register_main_routes(app)
    
    # Registrar comandos CLI
    register_cli_commands(app)
    
    # Registrar context processor para configuración del taller
    @app.context_processor
    def inject_configuracion_taller():
        """Inyecta la configuración del taller en todas las plantillas"""
        config = {}
        try:
            for c in Configuracion.query.all():
                config[c.clave] = c.valor
        except Exception as exc:
            # La configuración es opcional: nunca debe romper el render.
            app.logger.warning('No se pudo cargar la configuración: %s', exc)
        from services.modulos_service import obtener_modulos
        modulos = obtener_modulos()
        reservas_pendientes_nav = 0
        if current_user.is_authenticated and current_user.rol == 'administrador' and modulos.get('reservas_piezas'):
            try:
                from models import ReservaPieza
                reservas_pendientes_nav = ReservaPieza.query.filter_by(estado='solicitada').count()
            except Exception as exc:
                app.logger.warning('No se pudo contar solicitudes pendientes: %s', exc)
        return {
            'config_taller': config,
            'modulos': modulos,
            'reservas_pendientes_nav': reservas_pendientes_nav,
        }

    # Helpers de fechas disponibles en TODAS las plantillas sin pasarlos por render_template
    from models import fecha_input, datetime_input, fmt_fecha, fmt_fecha_hora

    @app.context_processor
    def inject_fecha_helpers():
        """Expone serializadores/formateadores de fecha a nivel de plantilla."""
        return {
            'fecha_input': fecha_input,       # date -> 'YYYY-MM-DD' (<input type=date>)
            'datetime_input': datetime_input, # datetime -> 'YYYY-MM-DDTHH:MM' (datetime-local)
            'fmt_fecha': fmt_fecha,           # visualización DD/MM/YYYY
            'fmt_fecha_hora': fmt_fecha_hora, # visualización DD/MM/YYYY HH:MM
        }

    app.template_filter('fecha')(fmt_fecha)
    app.template_filter('fecha_hora')(fmt_fecha_hora)
    # Alias con prefijo fmt_ (usado por templates/auditoria/*.html): sin este
    # registro el uso como filtro {{ x | fmt_fecha_hora }} lanza
    # TemplateAssertionError: No filter named 'fmt_fecha_hora'.
    app.template_filter('fmt_fecha')(fmt_fecha)
    app.template_filter('fmt_fecha_hora')(fmt_fecha_hora)
    app.template_filter('fecha_input')(fecha_input)
    app.template_filter('datetime_input')(datetime_input)

    # Detrás de un proxy inverso (Nginx, Caddy) hay que confiar en las
    # cabeceras X-Forwarded-* para obtener IP/esquema reales. Desactivado por
    # defecto para que nadie pueda falsear la IP desde Internet.
    if app.config.get('TRUST_PROXY'):
        from werkzeug.middleware.proxy_fix import ProxyFix
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

    # Nonce por petición para autorizar únicamente nuestros <script> inline.
    # Así la CSP puede prescindir de 'unsafe-inline' en scripts (los estilos
    # inline se mantienen permitidos; su riesgo de XSS es mucho menor).
    @app.before_request
    def _generar_nonce_csp():
        g.csp_nonce = secrets.token_urlsafe(16)

    @app.context_processor
    def inject_csp_nonce():
        return {'csp_nonce': getattr(g, 'csp_nonce', '')}

    @app.after_request
    def _cabeceras_seguridad(response):
        nonce = getattr(g, 'csp_nonce', '')
        csp = (
            "default-src 'self'; "
            "img-src 'self' data: blob:; "
            "style-src 'self' 'unsafe-inline'; "
            f"script-src 'self' 'nonce-{nonce}'; "
            "font-src 'self' data:; "
            "connect-src 'self'; "
            "object-src 'none'; "
            "base-uri 'self'; "
            "form-action 'self'; "
            "frame-ancestors 'none'"
        )
        response.headers.setdefault('X-Content-Type-Options', 'nosniff')
        response.headers.setdefault('X-Frame-Options', 'DENY')
        response.headers.setdefault('Referrer-Policy', 'same-origin')
        response.headers.setdefault('Permissions-Policy', 'geolocation=(), microphone=()')
        response.headers.setdefault('Content-Security-Policy', csp)

        # El HTML autenticado nunca debe quedar en cachés compartidas ni en
        # el Service Worker (evita mostrar datos de otro usuario al cerrar
        # sesión). Los estáticos conservan su caché normal.
        if request.endpoint != 'static' and \
                'text/html' in response.headers.get('Content-Type', ''):
            response.headers['Cache-Control'] = 'no-store, private'
            response.headers['Pragma'] = 'no-cache'
        return response

    return app


def register_main_routes(app):
    """Registra las rutas principales de la aplicación"""
    
    @app.route('/')
    @login_required
    def dashboard():
        """Panel de control con indicadores básicos y financieros - Filtrado por rol"""
        from services.dashboard_service import DashboardService
        
        # Obtener parámetros de filtro temporal
        filtro_periodo = request.args.get('periodo', 'este_mes')
        fecha_inicio = request.args.get('fecha_inicio', '')
        fecha_fin = request.args.get('fecha_fin', '')
        
        # Calcular fechas según el período seleccionado
        fechas = DashboardService.calcular_fechas_periodo(filtro_periodo, fecha_inicio, fecha_fin)
        filtro_periodo = fechas['filtro_periodo']
        fecha_inicio = fechas['fecha_inicio']
        fecha_fin = fechas['fecha_fin']
        fecha_inicio_dt = fechas['fecha_inicio_dt']
        fecha_fin_dt = fechas['fecha_fin_dt']
        
        # ==========================================
        # ESTADÍSTICAS SEGÚN ROL DEL USUARIO
        # ==========================================
        rol = current_user.rol
        if rol == 'recepcion':
            from flask import redirect, url_for
            return redirect(url_for('recepcion.index'))
        
        # Inicializar contexto base
        context = {
            'filtro_periodo': filtro_periodo,
            'fecha_inicio': fecha_inicio,
            'fecha_fin': fecha_fin,
            'total_ordenes_activas': 0,
            'ordenes_pendientes_diagnostico': 0,
            'ordenes_listas_entregar': 0,
            'piezas_stock_bajo': 0,
            'total_usuarios': 0,
            'usuarios_por_rol': {},
            'ingresos_brutos': 0,
            'inversion_piezas': 0,
            'valor_inventario': 0,
            'ganancia_neta': 0,
            'gastos_operativos': 0,
            'isip_calculado': 0,
            'seguridad_social': 0,
            'total_tributos': 0,
            'ganancia_acumulada_anio': 0,
            'regimen_fiscal': 'general',
            'ingresos_mensuales': [],
            'ultimas_ordenes': [],
            'reingresos_garantia_mes': 0,
            'ordenes_estancadas': [],
            'garantias_por_vencer': [],
            'mantenimientos_por_vencer': [],
            'total_clientes': 0,
            'total_dispositivos': 0,
            'total_tecnicos': 0,
            'total_piezas': 0,
            'mis_ordenes': [],
            'total_ordenes_cliente': 0,
            'total_dispositivos_cliente': 0,
            'ordenes_pendientes_cliente': 0,
            'ordenes_reparacion_cliente': 0,
            'ordenes_completadas_cliente': 0,
        }
        
        if rol == 'administrador':
            # ===== ADMINISTRADOR: Todo sin restricciones =====
            stats = DashboardService.obtener_estadisticas_administrador(
                fecha_inicio, fecha_fin, fecha_inicio_dt, fecha_fin_dt
            )
            
            context.update(stats)
            context['ingresos_mensuales'] = DashboardService.obtener_ingresos_mensuales()
            
            alertas = DashboardService.obtener_indicadores_alertas()
            context.update(alertas)
            
            context['ultimas_ordenes'] = Orden.query.order_by(Orden.fecha_entrada.desc()).limit(5).all()
            context['reingresos_garantia_mes'] = Orden.query.filter(
                Orden.es_reingreso == 1,
                Orden.tipo_orden == 'garantia',
                Orden.fecha_entrada >= fecha_inicio,
                Orden.fecha_entrada <= fecha_fin
            ).count()
            
            # Calcular tributos
            config_data = context.get('config', {})
            regimen_fiscal = context.get('regimen_fiscal', 'general')
            
            if regimen_fiscal == 'simplificado':
                cuota_fija = float(config_data.get('cuota_fija_mensual', 0))
                dias_periodo = (fecha_fin_dt - fecha_inicio_dt).days + 1
                meses_periodo = max(1, dias_periodo / 30)
                context['isip_calculado'] = cuota_fija * meses_periodo
            else:
                # Cálculo ISIP progresivo
                tasas = [
                    (float(config_data.get('limite_isip_1', 10000)), float(config_data.get('tasa_isip_1', 5))),
                    (float(config_data.get('limite_isip_2', 20000)), float(config_data.get('tasa_isip_2', 10))),
                    (float(config_data.get('limite_isip_3', 30000)), float(config_data.get('tasa_isip_3', 15))),
                    (float(config_data.get('limite_isip_4', 40000)), float(config_data.get('tasa_isip_4', 20))),
                    (float(config_data.get('limite_isip_5', 50000)), float(config_data.get('tasa_isip_5', 25))),
                    (float('inf'), float(config_data.get('tasa_isip_6', 30)))
                ]
                
                ganancia_restante = context['ganancia_acumulada_anio']
                limite_anterior = 0
                
                for limite, tasa in tasas:
                    if ganancia_restante <= 0:
                        break
                    tramo = min(ganancia_restante, limite - limite_anterior)
                    if tramo > 0:
                        context['isip_calculado'] += tramo * (tasa / 100)
                    ganancia_restante -= tramo
                    limite_anterior = limite
            
            # Seguridad social
            ss_porcentaje = float(config_data.get('seguridad_social_porcentaje', 5))
            ss_base = config_data.get('seguridad_social_base', 'ganancia')
            base_ss = context['ganancia_neta'] if ss_base == 'ganancia' else context['ingresos_brutos']
            context['seguridad_social'] = base_ss * (ss_porcentaje / 100) if base_ss > 0 else 0
            context['total_tributos'] = context['isip_calculado'] + context['seguridad_social']
        
        elif rol == 'tecnico':
            # El panel y los listados se limitan a la ficha técnica vinculada a la cuenta.
            if current_user.tecnico_id:
                propias = Orden.query.filter_by(tecnico_id=current_user.tecnico_id)
                context['fecha_hoy'] = date.today()
                context['mis_ordenes_tecnico'] = propias.order_by(
                    Orden.fecha_prevista.is_(None), Orden.fecha_prevista.asc(),
                    Orden.fecha_entrada.asc(), Orden.id.asc()).limit(30).all()
                context['total_ordenes_activas'] = propias.filter(Orden.estado.in_(['Recibido', 'En diagnostico', 'Esperando piezas', 'En reparacion', 'Listo para entregar'])).count()
                context['ordenes_pendientes_diagnostico'] = propias.filter_by(estado='En diagnostico').count()
                context['ordenes_esperando_piezas'] = propias.filter_by(estado='Esperando piezas').count()
                context['ordenes_en_reparacion'] = propias.filter_by(estado='En reparacion').count()
                context['ordenes_listas_entregar'] = propias.filter_by(estado='Listo para entregar').count()
                estados_activos_tecnico = ['Recibido', 'En diagnostico', 'Esperando piezas', 'En reparacion', 'Listo para entregar']
                context['ordenes_vencidas_tecnico'] = propias.filter(
                    Orden.fecha_prevista.isnot(None), Orden.fecha_prevista < date.today(),
                    Orden.estado.in_(estados_activos_tecnico)
                ).count()
                context['ordenes_hoy_tecnico'] = propias.filter(
                    Orden.fecha_prevista == date.today(), Orden.estado.in_(estados_activos_tecnico)
                ).count()
            else:
                context['mis_ordenes_tecnico'] = []
                context['tecnico_sin_vincular'] = True
        
        elif rol == 'proveedor':
            # ===== PROVEEDOR: Solo inventario =====
            context['total_piezas'] = Pieza.query.count()
            context['piezas_stock_bajo'] = Pieza.query.filter(Pieza.cantidad <= Pieza.cantidad_minima).count()
            context['valor_inventario'] = sum(p.cantidad * p.precio_costo for p in Pieza.query.all()) or 0
        
        elif rol == 'cliente':
            # ===== CLIENTE: EXCLUSIVAMENTE sus propios datos =====
            if current_user.cliente_id:
                context['mis_ordenes'] = Orden.query.filter_by(cliente_id=current_user.cliente_id).order_by(Orden.fecha_entrada.desc()).limit(5).all()
                context['total_ordenes_cliente'] = Orden.query.filter_by(cliente_id=current_user.cliente_id).count()
                context['total_dispositivos_cliente'] = Dispositivo.query.filter_by(cliente_id=current_user.cliente_id).count()
                context['ordenes_pendientes_cliente'] = Orden.query.filter(
                    Orden.cliente_id == current_user.cliente_id,
                    Orden.estado.in_(['Recibido', 'En diagnostico', 'Esperando piezas'])
                ).count()
                context['ordenes_reparacion_cliente'] = Orden.query.filter(
                    Orden.cliente_id == current_user.cliente_id,
                    Orden.estado.in_(['En reparacion', 'Listo para entregar'])
                ).count()
                context['ordenes_completadas_cliente'] = Orden.query.filter_by(cliente_id=current_user.cliente_id, estado='Entregado').count()
                context['total_ordenes_activas'] = Orden.query.filter_by(cliente_id=current_user.cliente_id).filter(Orden.estado.in_(['Recibido', 'En diagnostico', 'Esperando piezas', 'En reparacion', 'Listo para entregar'])).count()
        
        return render_template('dashboard.html', **context)
    
    # ------------------------------------------------------------
    # PWA: Service Worker servido desde la RAÍZ (/sw.js)
    # El archivo físico sigue estando en static/sw.js (Flask lo sirve
    # desde ahí con send_static_file). Al exponerlo en '/', el navegador
    # permite registrar el SW con scope '/' gracias al header
    # 'Service-Worker-Allowed'. Sin esto se lanza:
    #   SecurityError: ... max scope allowed ('/static/')
    # ------------------------------------------------------------
    @app.route('/sw.js')
    def service_worker():
        """Sirve static/sw.js desde la raíz con permisos de scope '/'.
        Público (sin login): el SW debe poder bajarse antes de autenticar."""
        response = app.send_static_file('sw.js')
        response.headers['Service-Worker-Allowed'] = '/'
        response.headers['Content-Type'] = 'application/javascript'
        response.headers['Cache-Control'] = 'no-cache'
        return response

    @app.route('/healthz')
    def healthz():
        """Chequeo de salud para monitoreo local (sin autenticación).

        Solo devuelve estado y números agregados: no expone rutas, usuarios
        ni detalles internos. Responde 503 si la base o el disco fallan.
        """
        from services.health_service import estado_salud
        estado = estado_salud()
        codigo = 200 if estado['ok'] else 503
        return jsonify({
            'status': 'ok' if estado['ok'] else 'error',
            'checks': estado['checks'],
            'disco_libre_mb': estado['disco_libre_mb'],
            'respaldo_dias': estado['respaldo_dias'],
        }), codigo

    # Ruta de error 404
    @app.errorhandler(404)
    def not_found(error):
        return render_template(
            'error.html', codigo=404, titulo='Página no encontrada',
            error='La página que busca no existe o fue movida.'), 404

    # Ruta de error 500
    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        # Flask ya registra la traza con app.logger.error(..., exc_info=...)
        # y el logging configurado la envía a consola/archivo una sola vez.
        return render_template(
            'error.html', codigo=500, titulo='Error interno del servidor',
            error='Ocurrió un problema inesperado. Intente de nuevo en unos '
                  'segundos.'), 500

    # Token CSRF ausente/expirado: mensaje claro en lugar de un 400 críptico.
    @app.errorhandler(CSRFError)
    def csrf_error(error):
        return render_template(
            'error.html',
            codigo=400, titulo='Solicitud no válida',
            error='El formulario expiró o el token de seguridad no es válido. '
                  'Recargue la página e intente de nuevo.'
        ), 400


def register_cli_commands(app):
    """Registra los comandos CLI de la aplicación"""
    
    @app.cli.command('init-db')
    def init_db_command():
        """Crea los datos iniciales: usuario admin y configuraciones por defecto.

        NOTA IMPORTANTE: este comando YA NO llama a db.create_all().
        La estructura (esquema) de la base de datos se gestiona de forma
        exclusiva con Flask-Migrate/Alembic mediante `flask db upgrade`, para
        que las futuras versiones del software puedan evolucionar el esquema
        SIN perder los datos existentes de los talleres.
        """
        from models import db, Usuario
        
        # Verificar que el esquema ya fue creado por las migraciones
        from sqlalchemy import inspect
        tablas = set(inspect(db.engine).get_table_names())
        if 'usuarios' not in tablas or 'configuracion' not in tablas:
            print("✗ La base de datos aún no tiene esquema (tablas inexistentes).")
            print("  Ejecute primero:  flask db upgrade")
            print("  (init-db solo crea datos iniciales, ya NO crea tablas)")
            return

        # Crear administrador por defecto si no existe.
        # NUNCA usar una contraseña fija conocida. Se toma de ADMIN_PASSWORD
        # si está definida; en caso contrario se genera una aleatoria que se
        # muestra UNA sola vez por consola y debe cambiarse al primer acceso.
        import secrets
        admin = Usuario.query.filter_by(usuario='admin').first()
        if not admin:
            admin = Usuario(
                nombre='Administrador',
                usuario='admin',
                rol='administrador',
                activo=1
            )
            password_inicial = os.getenv('ADMIN_PASSWORD') or secrets.token_urlsafe(9)
            admin.set_password(password_inicial)
            db.session.add(admin)
            print("✓ Usuario administrador creado (usuario: admin)")
            if os.getenv('ADMIN_PASSWORD'):
                print("  Contraseña tomada de la variable de entorno ADMIN_PASSWORD.")
            else:
                print(f"  Contraseña inicial generada: {password_inicial}")
                print("  ⚠️  Guárdela ahora: no se volverá a mostrar. Cámbiela al entrar.")
        
        # Crear configuraciones por defecto
        config_vals = {
            'regimen_fiscal': 'general',
            'cuota_fija_mensual': '0',
            'tasa_isip_1': '5',
            'tasa_isip_2': '10',
            'tasa_isip_3': '15',
            'tasa_isip_4': '20',
            'tasa_isip_5': '25',
            'tasa_isip_6': '30',
            'limite_isip_1': '10000',
            'limite_isip_2': '20000',
            'limite_isip_3': '30000',
            'limite_isip_4': '40000',
            'limite_isip_5': '50000',
            'seguridad_social_porcentaje': '5',
            'seguridad_social_base': 'ganancia'
        }
        
        for clave, valor in config_vals.items():
            config = Configuracion.query.filter_by(clave=clave).first()
            if not config:
                config = Configuracion(clave=clave, valor=valor)
                db.session.add(config)
        
        # Crear técnico por defecto
        tecnico = Tecnico.query.filter_by(nombre='Técnico General').first()
        if not tecnico:
            tecnico = Tecnico(nombre='Técnico General', especialidad='General', activo=1)
            db.session.add(tecnico)
            print("✓ Técnico por defecto creado")
        
        db.session.commit()
        print("✓ Base de datos inicializada correctamente.")
    
    @app.cli.command('purge-audit-log')
    @click.option('--dias', default=365, type=int,
                  help='Conservar solo los registros de auditoría de los últimos N días (defecto: 365)')
    @click.option('--si', is_flag=True, default=False,
                  help='Omitir la confirmación interactiva (uso en cron/automatización)')
    def purge_audit_log_command(dias, si):
        """Purga la bitácora de auditoría (mantenimiento por retención).

        ÚNICA vía autorizada para eliminar AuditLog: línea de comandos del
        servidor, fuera del alcance de cualquier rol desde la interfaz web.
        Así un administrador malintencionado no puede borrar sus propios
        rastros por HTTP; necesitaría acceso al sistema de archivos/servidor.
        """
        from datetime import timedelta
        corte = datetime.now() - timedelta(days=dias)
        antiguos = AuditLog.query.filter(AuditLog.timestamp < corte).count()
        if antiguos == 0:
            click.echo(f'No hay registros de auditoría anteriores a {dias} días.')
            return
        if not si and not click.confirm(
                f'¿Eliminar DEFINITIVAMENTE {antiguos} registro(s) de auditoría '
                f'más antiguos a {corte:%d/%m/%Y %H:%M}?'):
            click.echo('Operación cancelada. La bitácora NO se modificó.')
            return
        AuditLog.query.filter(AuditLog.timestamp < corte).delete()
        db.session.commit()
        click.echo(f'✓ Purga completa: {antiguos} registro(s) eliminados (retención {dias} días).')

    @app.cli.command('purge-login-intentos')
    @click.option('--dias', default=2, type=int,
                  help='Eliminar intentos de login más antiguos que N días (defecto: 2)')
    def purge_login_intentos_command(dias):
        """Purga la tabla de intentos de login (mantenimiento)."""
        from services.rate_limit_service import purgar_antiguos
        eliminados = purgar_antiguos(dias)
        click.echo(f'✓ Intentos de login eliminados: {eliminados} (retención {dias} días).')

    @app.cli.command('backup-auto')
    @click.option('--retener', default=30, type=click.IntRange(min=1),
                  show_default=True,
                  help='Cantidad de respaldos automáticos a conservar')
    @click.option('--directorio', default=None,
                  help='Directorio destino (por defecto taller_impresoras/backup)')
    def backup_auto_command(retener, directorio):
        """Crea un respaldo verificado y rota los antiguos (cron/systemd).

        Pensado para ejecutarse desatendido: valida la copia con
        ``PRAGMA integrity_check`` y elimina los respaldos automáticos más
        antiguos. No toca los respaldos manuales creados desde la interfaz.
        """
        from services.backup_service import (PREFIJO_AUTO, crear_backup,
                                             purgar_backups)
        database = db.engine.url.database
        if not database or database == ':memory:':
            raise click.ClickException(
                'backup-auto requiere una base SQLite en archivo.')
        db_path = os.path.abspath(database)
        destino = (os.path.abspath(directorio) if directorio
                   else os.path.join(app.root_path, 'backup'))
        try:
            ruta = crear_backup(db_path, destino, prefijo=PREFIJO_AUTO)
            eliminados = purgar_backups(
                destino, retener, prefijos=(PREFIJO_AUTO,))
        except (ValueError, RuntimeError, OSError) as exc:
            raise click.ClickException(str(exc))
        click.echo(f'✓ Respaldo verificado: {ruta}')
        click.echo(
            f'✓ Retención {retener}: {len(eliminados)} respaldo(s) '
            'automático(s) antiguo(s) eliminado(s).')

    @app.cli.command('restaurar')
    @click.argument('archivo', type=click.Path(exists=True, dir_okay=False))
    @click.option('--si', 'confirmar', is_flag=True,
                  help='No pedir confirmación (para scripts)')
    def restaurar_command(archivo, confirmar):
        """Restaura la base desde un respaldo .db validado.

        Crea un respaldo automático de la base actual antes de sobrescribirla
        y revierte si la copia restaurada no supera la verificación.
        """
        from services.backup_service import restaurar_backup

        database = db.engine.url.database
        if not database or database == ':memory:':
            raise click.ClickException(
                'restaurar requiere una base SQLite en archivo.')
        db_path = os.path.abspath(database)
        if not os.path.isfile(db_path):
            raise click.ClickException(
                f'No se encontró la base activa: {db_path}')

        archivo = os.path.abspath(archivo)
        if not confirmar:
            click.confirm(
                f'Se reemplazará {db_path} con {archivo}. '
                'Se creará un respaldo antes. ¿Continuar?', abort=True)

        destino = os.path.join(app.root_path, 'backup')
        try:
            seguridad = restaurar_backup(
                db_path, archivo, destino,
                desconectar=lambda: (db.session.remove(),
                                     db.engine.dispose()))
        except (ValueError, RuntimeError, OSError) as exc:
            raise click.ClickException(str(exc))

        click.echo(f'✓ Base restaurada y verificada desde {archivo}')
        click.echo('✓ Respaldo de seguridad: ' + os.path.basename(seguridad))
        click.echo(
            'Reinicie la aplicación para descartar conexiones en caché.')

    @app.cli.command('diagnostico')
    @click.option('--json', 'como_json', is_flag=True,
                  help='Salida en JSON para monitoreo')
    def diagnostico_command(como_json):
        """Comprueba base de datos, disco y último respaldo.

        Código de salida 0 si todo está bien; 1 si hay un fallo crítico
        (base de datos o disco). Las advertencias (respaldo viejo) no
        tumban el chequeo.
        """
        import json
        from services.health_service import estado_salud

        estado = estado_salud()
        if como_json:
            click.echo(json.dumps(estado, ensure_ascii=False, indent=2))
        else:
            for nombre, ok in estado['checks'].items():
                icono = '✓' if ok else '✗'
                click.echo(f'{icono} {nombre}: {"ok" if ok else "fallo"}')
            if estado['disco_libre_mb'] is not None:
                click.echo(f'  Disco libre: {estado["disco_libre_mb"]} MB')
            if estado['respaldo_dias'] is not None:
                click.echo(f'  Último respaldo: hace {estado["respaldo_dias"]} días')
            for aviso in estado['advertencias']:
                click.echo(click.style('⚠ ' + aviso, fg='yellow'))
            for error in estado['errores']:
                click.echo(click.style('✗ ' + error, fg='red'))
            click.echo('Estado: ' + ('OK' if estado['ok'] else 'ERROR'))
        if not estado['ok']:
            raise SystemExit(1)

    @app.cli.command('alertas')
    @click.option('--dias-contrato', default=30, type=click.IntRange(min=1),
                  show_default=True,
                  help='Días de antelación para avisar de contratos')
    @click.option('--json', 'como_json', is_flag=True,
                  help='Salida en JSON para monitoreo')
    def alertas_command(dias_contrato, como_json):
        """Muestra stock bajo, contratos próximos y respaldo vencido.

        Pensado para cron: código de salida 1 si hay alguna alerta.
        """
        import json
        from services.health_service import alertas_operativas, hay_alertas

        datos = alertas_operativas(dias_contrato)
        if como_json:
            click.echo(json.dumps(datos, ensure_ascii=False, indent=2))
        else:
            if datos['stock_bajo']:
                click.echo(click.style('Stock bajo:', fg='yellow'))
                for p in datos['stock_bajo']:
                    click.echo(
                        f"  - {p['nombre']}: {p['cantidad']} {p['unidad']} "
                        f"(mínimo {p['minima']})")
            if datos['contratos']:
                click.echo(click.style('Contratos por vencer:', fg='yellow'))
                for c in datos['contratos']:
                    click.echo(
                        f"  - {c['cliente']}: próxima visita "
                        f"{c['proxima_visita']} ({c['frecuencia']})")
            if datos['respaldo_vencido']:
                dias = datos['respaldo_dias']
                detalle = ('sin respaldos' if dias is None
                           else f'hace {dias} días')
                click.echo(click.style(
                    f'Respaldo: {detalle} (recomendado <= 7 días)', fg='red'))
            if not hay_alertas(datos):
                click.echo('Sin alertas operativas.')
        if hay_alertas(datos):
            raise SystemExit(1)

    @app.cli.command('crear-usuario')
    @click.option('--nombre', prompt='Nombre del usuario', help='Nombre completo del usuario')
    @click.option('--usuario', prompt='Nombre de usuario (login)', help='Nombre de usuario para iniciar sesión')
    @click.option('--password', prompt='Contraseña', hide_input=True, confirmation_prompt=True, help='Contraseña del usuario')
    @click.option('--rol', default='tecnico', type=click.Choice(['administrador', 'tecnico', 'proveedor', 'cliente']), help='Rol del usuario')
    @click.option('--activo', default=True, type=bool, help='Estado activo del usuario')
    def crear_usuario_command(nombre, usuario, password, rol, activo):
        """Crea un nuevo usuario desde la línea de comandos."""
        # Verificar si el usuario ya existe
        existing = Usuario.query.filter_by(usuario=usuario).first()
        if existing:
            click.echo(click.style(f'Error: El usuario "{usuario}" ya existe.', fg='red'))
            return
        
        # Crear el nuevo usuario
        nuevo_usuario = Usuario(
            nombre=nombre,
            usuario=usuario,
            rol=rol,
            activo=1 if activo else 0
        )
        nuevo_usuario.set_password(password)
        
        db.session.add(nuevo_usuario)
        db.session.commit()
        
        click.echo(click.style(f'Usuario "{usuario}" creado exitosamente con rol "{rol}".', fg='green'))

    # ------------------------------------------------------------------
    # MIGRACIÓN DE DATOS: db.Text -> db.Date / db.DateTime
    # ------------------------------------------------------------------
    # Tabla -> {columna: 'date' | 'datetime'}
    COLUMNAS_FECHA = {
        'ordenes': {
            'fecha_entrada': 'date',
            'fecha_prevista': 'date',
            'fecha_entrega': 'date',
            'fecha_fin_garantia': 'date',
            'fecha_inicio_reparacion': 'datetime',
            'fecha_fin_reparacion': 'datetime',
        },
        'movimientos_inventario': {'fecha': 'date'},
        'gastos': {'fecha': 'date'},
        'proveedores': {'fecha_creacion': 'date'},
        'contratos': {
            'fecha_inicio': 'date',
            'fecha_fin': 'date',
            'ultima_visita': 'date',
        },
        'orden_notas': {'fecha_hora': 'datetime'},
    }

    @app.cli.command('fix-dates')
    @click.option('--dry-run', is_flag=True, default=False,
                  help='Solo muestra qué se convertiría, sin escribir en la BD.')
    def fix_dates_command(dry_run):
        """Convierte los strings de fecha/hora históricos a date/datetime nativos.

        SQLite almacena db.Date/db.DateTime como TEXT en formato ISO, por lo que
        NO se necesita ALTER TABLE (migración "in-place"): este comando reescribe
        cada fila para que SQLAlchemy pueda deserializarlas como objetos date y
        datetime. Es idempotente: puede ejecutarse varias veces sin dañar datos.
        """
        from sqlalchemy import inspect, text

        def _parse(valor, tipo):
            """Acepta los formatos legados observados en producción."""
            if valor is None:
                return None
            if isinstance(valor, (date, datetime)):  # ya migrada
                return valor
            s = str(valor).strip()
            if not s or s.upper() in ('NONE', 'NULL'):
                return None
            candidatos = (
                '%Y-%m-%d %H:%M:%S', '%Y-%m-%dT%H:%M:%S', '%Y-%m-%d %H:%M',
                '%Y-%m-%dT%H:%M', '%Y-%m-%d', '%d/%m/%Y', '%d-%m-%Y', '%Y-%m',
            )
            for f in candidatos:
                try:
                    dt = datetime.strptime(s, f)
                    return dt.date() if tipo == 'date' else dt
                except ValueError:
                    continue
            try:  # último recurso: ISO con microsegundos/timezone-less
                dt = datetime.fromisoformat(s)
                return dt.date() if tipo == 'date' and not s.count(':') else dt
            except ValueError:
                raise ValueError(f"Valor no convertible: '{valor}'")

        def _serializar(v):
            """Cómo queda el valor en SQLite tras la migración."""
            if v is None:
                return None
            if isinstance(v, datetime):
                return v.isoformat(sep=' ', timespec='seconds')
            return v.isoformat()  # date -> 'YYYY-MM-DD'

        engine = db.engine
        # SQLAlchemy 2.x: Engine.execute() fue eliminado. Usamos una conexión
        # explícita; en modo real abrimos una transacción que se confirma al
        # final, y en dry-run solo leemos.
        conn = engine.connect()
        trans = None if dry_run else conn.begin()
        tablas_existentes = set(inspect(engine).get_table_names())
        total_actualizados, total_validos, total_invalidos = 0, 0, 0
        estilo = click.style

        for tabla, columnas in COLUMNAS_FECHA.items():
            if tabla not in tablas_existentes:
                click.echo(estilo(f'– Tabla "{tabla}" no existe, se omite.', fg='yellow'))
                continue

            # Solo columnas que realmente sean TEXT en el esquema legado
            cols_reales = {c['name']: c for c in inspect(engine).get_columns(tabla)}
            col_pk = next((c['name'] for c in cols_reales.values() if c['primary_key']), 'id')

            a_convertir = {}
            for col, tipo in columnas.items():
                if col not in cols_reales:
                    click.echo(estilo(f'– {tabla}.{col} no existe, se omite.', fg='yellow'))
                    continue
                tipo_sql = type(cols_reales[col]['type']).__name__.upper()
                if tipo_sql in ('DATE', 'DATETIME', 'TIMESTAMP'):
                    click.echo(estilo(f'✓ {tabla}.{col} ya está tipada ({tipo_sql}).', fg='green'))
                    total_validos += 1
                    continue
                a_convertir[col] = tipo

            if not a_convertir:
                continue

            filas = conn.execute(text(f'SELECT * FROM "{tabla}"')).mappings().all()
            click.echo(f'\n→ Migrando tabla "{tabla}" ({len(filas)} filas, '
                       f'columnas: {", ".join(a_convertir)})')

            for fila in filas:
                cambios = {}
                for col, tipo in a_convertir.items():
                    try:
                        convertido = _parse(fila[col], tipo)
                    except ValueError as e:
                        total_invalidos += 1
                        click.echo(estilo(
                            f'  ✗ {tabla}#{fila[col_pk]}.{col}: {e} (se conserva el valor original)',
                            fg='red'))
                        continue
                    original = fila[col]
                    if isinstance(original, (date, datetime)) or original == _serializar(convertido):
                        continue  # ya tiene forma ISO correcta
                    cambios[col] = _serializar(convertido)

                if cambios:
                    total_actualizados += 1
                    if dry_run:
                        click.echo(f'  [dry-run] #{fila[col_pk]} -> '
                                   + ', '.join(f'{k}={v}' for k, v in cambios.items()))
                    else:
                        sets = ', '.join(f'"{c}" = :{c}' for c in cambios)
                        params = dict(cambios)
                        params['_pk'] = fila[col_pk]
                        conn.execute(
                            text(f'UPDATE "{tabla}" SET {sets} WHERE "{col_pk}" = :_pk'),
                            params)

        if dry_run:
            click.echo(estilo(f'\n[dry-run] Sin cambios escritos. Filas que se '
                              f'actualizarían: {total_actualizados}', fg='cyan'))
        else:
            trans.commit()
            click.echo(estilo(f'\n✓ Migración fix-dates completada: '
                              f'{total_actualizados} filas actualizadas, '
                              f'{total_validos} columnas ya tipadas, '
                              f'{total_invalidos} valores ilegibles conservados.',
                              fg='green'))
            click.echo('Nota: verifique que el modelo use db.Date/db.DateTime y '
                       'ejecute `flask db upgrade` si adopta Flask-Migrate.')
        conn.close()


# Crear instancia de la aplicación
app = create_app()


if __name__ == '__main__':
    # El esquema de la BD se gestiona con Flask-Migrate (`flask db upgrade`).
    # Ya NO se llama a db.create_all() aquí: crear tablas "a mano" rompería
    # el control de versiones de Alembic y ocultaría migraciones pendientes.
    from sqlalchemy import inspect
    with app.app_context():
        if 'alembic_version' not in set(inspect(db.engine).get_table_names()):
            print("⚠  ADVERTENCIA: la base de datos no parece estar migrada.")
            print("   Ejecute:  flask db upgrade   (ver install.sh / install.bat)")

    # Por defecto escuchar SOLO en localhost. Para exponerlo en la red local
    # (Termux/Android, LAN del taller) hay que optar explícitamente por ello:
    #   FLASK_HOST=0.0.0.0 python app.py
    # En producción real use Gunicorn detrás de Nginx (ver DESPLEGAR.md).
    app.run(host=os.getenv('FLASK_HOST', '127.0.0.1'), port=int(os.getenv('FLASK_PORT', '5000')), debug=False)
