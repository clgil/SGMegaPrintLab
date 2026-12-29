"""
Modelos de base de datos para el Sistema de Gestión de Taller de Impresoras
Adaptado a la realidad cubana - Junio 2026

Define todas las tablas según el esquema SQLite especificado en el PRD

Seguridad (anti-fraude interno): al final de este módulo se registran los
eventos `after_insert` / `after_update` / `after_delete` de SQLAlchemy sobre
los modelos críticos (Orden, Pieza, MovimientoInventario, ...) que escriben
automáticamente cada cambio en la tabla inmutable `audit_log`.
"""
import json
from datetime import date, datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy import event
from sqlalchemy.orm import object_session

# Importar la instancia db única desde extensions para evitar múltiples instancias
from services.extensions import db


def _add_months(ref: datetime, meses: int) -> datetime:
    """Suma N meses a una fecha preservando el día (ajusta al último día del mes)."""
    total = (ref.month - 1) + meses
    anio, mes = ref.year + total // 12, total % 12 + 1
    dia = min(ref.day, [31, 29 if anio % 4 == 0 and (anio % 100 != 0 or anio % 400 == 0)
                        else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][mes - 1])
    return ref.replace(year=anio, month=mes, day=dia)


# ----------------------------------------------------------------------
# Utilidades de fechas para formularios (parseo string HTML -> date/datetime)
# ----------------------------------------------------------------------
def parsear_fecha_form(valor, tipo='date'):
    """Convierte el valor crudo de un input HTML en date/datetime nativo.

    - <input type="date">     -> 'YYYY-MM-DD'
    - <input type="datetime"> -> 'YYYY-MM-DDTHH:MM[:SS]'
    Devuelve None si viene vacío; lanza ValueError si el formato es inválido,
    para que la ruta rechace el submit y NO guarde basura en SQLite.
    """
    if valor is None:
        return None
    if isinstance(valor, datetime):
        return valor.date() if tipo == 'date' else valor
    if isinstance(valor, date):
        return valor if tipo == 'date' else datetime(valor.year, valor.month, valor.day)

    valor = str(valor).strip()
    if not valor:
        return None

    formatos_fecha = ('%Y-%m-%d', '%d/%m/%Y', '%d-%m-%Y')
    formatos_datetime = ('%Y-%m-%dT%H:%M', '%Y-%m-%dT%H:%M:%S',
                         '%Y-%m-%d %H:%M', '%Y-%m-%d %H:%M:%S')

    if tipo == 'date':
        for f in formatos_fecha:
            try:
                return datetime.strptime(valor, f).date()
            except ValueError:
                continue
    else:
        for f in formatos_datetime + formatos_fecha:
            try:
                return datetime.strptime(valor, f)
            except ValueError:
                continue
        try:
            return datetime.fromisoformat(valor)
        except ValueError:
            pass

    raise ValueError(f"Formato de fecha inválido: '{valor}'")


def fecha_input(value):
    """Serializa date/datetime -> 'YYYY-MM-DD' para <input type=date> en Jinja."""
    if value is None:
        return ''
    if isinstance(value, datetime):
        return value.strftime('%Y-%m-%d')
    if isinstance(value, date):
        return value.isoformat()
    return str(value)


def datetime_input(value):
    """Serializa datetime -> 'YYYY-MM-DDTHH:MM' para <input type=datetime-local>."""
    if value is None:
        return ''
    if isinstance(value, (datetime, date)):
        return value.strftime('%Y-%m-%dT%H:%M') if isinstance(value, datetime) \
            else value.isoformat()
    return str(value)


def fmt_fecha(value):
    """Formatea date/datetime/str legada -> 'DD/MM/YYYY' para mostrar en plantillas."""
    if value is None:
        return ''
    if isinstance(value, (datetime, date)):
        return value.strftime('%d/%m/%Y')
    try:  # datos históricos sin normalizar (strings)
        return parsear_fecha_form(value, tipo='date').strftime('%d/%m/%Y')
    except ValueError:
        return str(value)


def fmt_fecha_hora(value):
    """Formatea datetime/date/str legada -> 'DD/MM/YYYY HH:MM' para mostrar en plantillas."""
    if value is None:
        return ''
    if isinstance(value, datetime):
        return value.strftime('%d/%m/%Y %H:%M')
    if isinstance(value, date):
        return value.strftime('%d/%m/%Y') + ' 00:00'
    try:  # datos históricos sin normalizar (strings)
        return parsear_fecha_form(value, tipo='datetime').strftime('%d/%m/%Y %H:%M')
    except ValueError:
        return str(value)

class Usuario(UserMixin, db.Model):
    """Tabla de usuarios con roles y autenticación"""
    __tablename__ = 'usuarios'
    
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.Text, nullable=False)
    usuario = db.Column(db.Text, unique=True, nullable=False)
    password_hash = db.Column(db.Text, nullable=False)
    rol = db.column_property(
        db.Column(db.Text, default='administrador'), active_history=True)
    activo = db.column_property(
        db.Column(db.Integer, default=1), active_history=True)
    cliente_id = db.Column(db.Integer, db.ForeignKey('clientes.id'), nullable=True)
    tecnico_id = db.Column(db.Integer, nullable=True, index=True)
    # Datos temporales de solicitud pública; se conservan hasta aprobación.
    solicitud_nombre = db.Column(db.Text)
    solicitud_telefono = db.Column(db.Text)
    solicitud_direccion = db.Column(db.Text)
    solicitud_tipo_cliente = db.Column(db.Text)
    
    # Relación con Cliente (solo para usuarios con rol 'cliente')
    cliente = db.relationship('Cliente', backref='usuario')
    tecnico_asociado = db.relationship(
        'Tecnico', primaryjoin='Usuario.tecnico_id == Tecnico.id',
        foreign_keys=[tecnico_id], viewonly=True, uselist=False)
    
    # Roles válidos en el sistema
    ROLES_VALIDOS = ['administrador', 'tecnico', 'recepcion', 'proveedor', 'cliente']
    
    # Mapeo de roles a permisos
    PERMISOS_POR_ROL = {
        'administrador': ['ver_dashboard', 'gestionar_ordenes', 'gestionar_clientes', 
                          'gestionar_inventario', 'gestionar_tecnicos', 'gestionar_proveedores',
                          'gestionar_contratos', 'ver_reportes', 'gestionar_usuarios',
                          'gestionar_configuracion', 'gestionar_backup'],
        'tecnico': ['ver_dashboard', 'gestionar_ordenes', 'ver_clientes', 
                    'ver_inventario', 'ver_reportes'],
        'recepcion': ['ver_dashboard', 'gestionar_ordenes', 'ver_clientes', 'ver_dispositivos'],
        'proveedor': ['ver_dashboard', 'ver_ordenes', 'gestionar_productos'],
        'cliente': ['ver_dashboard', 'ver_ordenes_propias', 'ver_dispositivos_propios']
    }
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
        
    def tiene_permiso(self, permiso):
        """Verifica si el usuario tiene un permiso específico según su rol."""
        if not self.rol or self.rol not in self.PERMISOS_POR_ROL:
            return False
        permisos_usuario = self.PERMISOS_POR_ROL.get(self.rol, [])
        return permiso in permisos_usuario
    
    def es_administrador(self):
        """Verifica si el usuario tiene rol de administrador"""
        return self.rol == 'administrador'


class IntentoLogin(db.Model):
    """Registro persistente de intentos de inicio de sesión fallidos.

    Se usa para limitar la fuerza bruta de forma consistente entre varios
    procesos/workers (a diferencia del contador en memoria de la Fase 1).
    Nunca almacena contraseñas ni hashes: solo la clave IP+usuario y la fecha.
    """
    __tablename__ = 'login_intentos'

    id = db.Column(db.Integer, primary_key=True)
    clave = db.Column(db.Text, nullable=False, index=True)
    exito = db.Column(db.Integer, nullable=False, default=0)
    fecha = db.Column(db.DateTime, nullable=False, default=datetime.now,
                      index=True)

    def __repr__(self):
        return f'<IntentoLogin {self.clave} {self.fecha}>'


class Cliente(db.Model):
    """Tabla de clientes del taller"""
    __tablename__ = 'clientes'
    
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.Text, nullable=False)
    telefono = db.Column(db.Text)
    direccion = db.Column(db.Text)
    tipo_cliente = db.Column(db.Text, nullable=False, default='Persona natural')
    activo = db.Column(db.Integer, default=1)
    
    # Valores válidos para tipo_cliente
    TIPOS_CLIENTE_VALIDOS = ['TCP', 'Mypyme', 'PDL', 'Empresa Estatal', 'CNA', 'CPA', 'Persona natural']

    # Etiquetas legibles para mostrar en formularios y ayuda.
    # El valor almacenado en la base de datos no cambia.
    ETIQUETAS_TIPO_CLIENTE = {
        'TCP': 'TCP — Trabajador por Cuenta Propia',
        'Mypyme': 'Mipyme — Micro, pequeña y mediana empresa',
        'PDL': 'PDL — Proyecto de Desarrollo Local',
        'Empresa Estatal': 'Empresa Estatal',
        'CNA': 'CNA — Cooperativa No Agropecuaria',
        'CPA': 'CPA — Cooperativa de Producción Agropecuaria',
        'Persona natural': 'Persona natural',
    }
    
    # Relaciones
    dispositivos = db.relationship('Dispositivo', backref='cliente', lazy=True)
    ordenes = db.relationship('Orden', backref='cliente', lazy=True)
    
    def __repr__(self):
        return f'<Cliente {self.nombre}>'
    
    @classmethod
    def es_tipo_valido(cls, tipo):
        """Verifica si un tipo de cliente es válido"""
        return tipo in cls.TIPOS_CLIENTE_VALIDOS


class Dispositivo(db.Model):
    """Tabla de dispositivos (impresoras) de los clientes"""
    __tablename__ = 'dispositivos'
    
    id = db.Column(db.Integer, primary_key=True)
    cliente_id = db.Column(db.Integer, db.ForeignKey('clientes.id'),
                           nullable=False, index=True)
    marca = db.Column(db.Text)
    modelo = db.Column(db.Text)
    numero_serie = db.Column(db.Text)
    tipo = db.Column(db.Text)  # Láser, Inyección de tinta, Matricial, Multifuncional
    problema_frecuente = db.Column(db.Text)
    observaciones = db.Column(db.Text)
    
    # Relaciones
    ordenes = db.relationship('Orden', backref='dispositivo', lazy=True)
    
    def __repr__(self):
        return f'<Dispositivo {self.marca} {self.modelo}>'


class Tecnico(db.Model):
    """Tabla de técnicos del taller"""
    __tablename__ = 'tecnicos'
    
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.Text, nullable=False)
    especialidad = db.Column(db.Text)
    activo = db.Column(db.Integer, default=1)
    costo_hora = db.Column(db.Float, default=0)  # Costo por hora para cálculo de productividad
    
    # Relaciones
    ordenes = db.relationship('Orden', backref='tecnico', lazy=True)
    
    def __repr__(self):
        return f'<Técnico {self.nombre}>'


class CategoriaPieza(db.Model):
    """Tabla de categorías de piezas"""
    __tablename__ = 'categorias_piezas'
    
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.Text, nullable=False)
    
    # Relaciones
    piezas = db.relationship('Pieza', backref='categoria', lazy=True)
    
    def __repr__(self):
        return f'<Categoría {self.nombre}>'


class Pieza(db.Model):
    """Tabla de piezas y consumibles del inventario"""
    __tablename__ = 'piezas'
    
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.Text, nullable=False)
    categoria_id = db.Column(db.Integer, db.ForeignKey('categorias_piezas.id'))
    codigo_interno = db.Column(db.Text)
    modelos_compatibles = db.Column(db.Text)
    # active_history=True conserva el valor anterior en la AttributeHistory
    # incluso si el objeto estaba expirado: la auditoría puede registrar
    # old_values fiables en stock y precios (campos sensibles a fraude).
    cantidad = db.column_property(
        db.Column(db.Float, default=0), active_history=True)
    cantidad_minima = db.Column(db.Float, default=1)
    unidad = db.Column(db.Text, default='unidad')
    precio_costo = db.column_property(
        db.Column(db.Float, default=0), active_history=True)
    precio_venta = db.column_property(
        db.Column(db.Float, default=0), active_history=True)
    proveedor = db.Column(db.Text)  # Campo de texto legacy (respaldo)
    proveedor_id = db.Column(db.Integer, db.ForeignKey('proveedores.id'))  # Nueva relación
    
    # Relaciones
    movimientos = db.relationship('MovimientoInventario', backref='pieza', lazy=True)
    orden_piezas = db.relationship('OrdenPieza', back_populates='pieza_rel', lazy=True)
    reservas = db.relationship('ReservaPieza', back_populates='pieza', lazy=True)
    
    def __repr__(self):
        return f'<Pieza {self.nombre}>'
    
    @property
    def stock_bajo(self):
        """Indica si la pieza está por debajo del stock mínimo"""
        return self.cantidad <= self.cantidad_minima
    
    @property
    def proveedor_nombre(self):
        """Obtiene el nombre del proveedor (de la relación o del campo texto)"""
        if self.proveedor_rel:
            return self.proveedor_rel.nombre
        return self.proveedor or 'N/A'


class Orden(db.Model):
    """Tabla de órdenes de reparación"""
    __tablename__ = 'ordenes'
    
    id = db.Column(db.Integer, primary_key=True)
    numero_orden = db.Column(db.Text, unique=True, nullable=False)
    # Fechas tipadas: db.Date para fechas puras y db.DateTime para marcas de tiempo.
    # SQLAlchemy serializa/deserializa automáticamente contra el TEXT nativo de SQLite.
    fecha_entrada = db.Column(db.Date, nullable=False, default=date.today,
                              index=True)
    fecha_prevista = db.Column(db.Date)
    fecha_entrega = db.Column(db.Date, index=True)
    cliente_id = db.Column(db.Integer, db.ForeignKey('clientes.id'),
                           nullable=False, index=True)
    dispositivo_id = db.Column(db.Integer, db.ForeignKey('dispositivos.id'),
                               index=True)
    problema_reportado = db.Column(db.Text)
    diagnostico = db.Column(db.Text)
    estado = db.column_property(
        db.Column(db.Text, default='Recibido', index=True),
        active_history=True)
    tecnico_id = db.Column(db.Integer, db.ForeignKey('tecnicos.id'),
                           index=True)
    mano_obra_desc = db.Column(db.Text)
    mano_obra_costo = db.column_property(
        db.Column(db.Float, default=0), active_history=True)
    costo_total = db.column_property(
        db.Column(db.Float, default=0), active_history=True)
    notas_internas = db.Column(db.Text)
    notas_cliente = db.Column(db.Text)
    
    # Campos de garantía
    garantia_meses = db.Column(db.Integer, default=0)  # Duración de garantía en meses
    fecha_fin_garantia = db.Column(db.Date, index=True)  # Fecha calculada de fin de garantía
    orden_original_id = db.Column(db.Integer, db.ForeignKey('ordenes.id'))  # Para reingresos
    es_reingreso = db.Column(db.Integer, default=0)  # Indica si es reingreso por garantía
    tipo_orden = db.Column(db.Text, default='reparacion')  # reparacion, mantenimiento, garantia
    
    # Campos de tiempo de reparación (marcas de tiempo completas)
    fecha_inicio_reparacion = db.Column(db.DateTime)  # Cuando pasa a "En reparación"
    fecha_fin_reparacion = db.Column(db.DateTime)  # Cuando pasa a "Listo para entregar" o "Entregado"
    
    # Relaciones
    piezas_usadas = db.relationship('OrdenPieza', backref='orden', lazy=True, cascade='all, delete-orphan')
    notas = db.relationship('OrdenNota', backref='orden', lazy=True, order_by='OrdenNota.fecha_hora.desc()', cascade='all, delete-orphan')
    presupuestos = db.relationship('Presupuesto', back_populates='orden', lazy=True,
                                    cascade='all, delete-orphan',
                                    order_by='Presupuesto.version.desc()')
    fotos = db.relationship('OrdenFoto', back_populates='orden', lazy=True,
                            order_by='OrdenFoto.fecha_subida',
                            cascade='all, delete-orphan')
    reservas_piezas = db.relationship('ReservaPieza', back_populates='orden', lazy=True,
                                      order_by='ReservaPieza.solicitado_en.desc()',
                                      cascade='all, delete-orphan')
    orden_original = db.relationship('Orden', remote_side=[id], backref='reingresos')
    
    def __repr__(self):
        return f'<Orden {self.numero_orden}>'
    
    def calcular_total(self):
        """Calcula el costo total de la orden"""
        total_piezas = sum(op.cantidad * op.precio_unitario for op in self.piezas_usadas)
        self.costo_total = total_piezas + (self.mano_obra_costo or 0)
        return self.costo_total
    
    @property
    def tiempo_reparacion_horas(self):
        """Calcula el tiempo de reparación en horas (decimal).

        Trabaja directamente con objetos datetime nativos: SQLAlchemy ya
        convierte la columna db.DateTime al deserializar el registro.
        """
        inicio = self.fecha_inicio_reparacion
        fin = self.fecha_fin_reparacion
        if not isinstance(inicio, datetime) or not isinstance(fin, datetime):
            return None
        return round((fin - inicio).total_seconds() / 3600, 2)
    
    @property
    def garantia_vigente(self):
        """Verifica si la orden tiene garantía vigente.

        Compara date.today() contra la columna db.Date fecha_fin_garantia,
        sin necesidad de strptime ni bloques try/except.
        """
        fin_garantia = self.fecha_fin_garantia
        if not isinstance(fin_garantia, date):
            return False
        # La garantía cubre todo el día de vencimiento
        return date.today() <= fin_garantia
    
    def activar_garantia_desde_entrega(self):
        """Calcula fecha_fin_garantia a partir de la entrega y garantia_meses."""
        if self.fecha_entrega and self.garantia_meses:
            ref = self.fecha_entrega
            if isinstance(ref, datetime):
                ref = ref.date()
            self.fecha_fin_garantia = _add_months(datetime(ref.year, ref.month, ref.day),
                                                  self.garantia_meses).date()

    @property
    def fotos_recepcion(self):
        """Fotos del estado en que se recibió el equipo (el «antes»)."""
        return [foto for foto in self.fotos if foto.tipo == 'recepcion']

    @property
    def fotos_entrega(self):
        """Fotos del estado final al entregar el equipo (el «después»)."""
        return [foto for foto in self.fotos if foto.tipo == 'entrega']


class PagoOrden(db.Model):
    """Cobro recibido por una orden; los anulados se conservan como historial."""
    __tablename__ = 'pagos_orden'

    METODOS = ('efectivo', 'transferencia', 'tarjeta', 'otro')
    ESTADOS = ('activo', 'anulado')

    id = db.Column(db.Integer, primary_key=True)
    orden_id = db.Column(db.Integer, db.ForeignKey('ordenes.id'), nullable=False, index=True)
    presupuesto_id = db.Column(db.Integer, db.ForeignKey('presupuestos.id'), index=True)
    monto = db.Column(db.Numeric(12, 2), nullable=False)
    moneda = db.Column(db.Text, nullable=False)
    metodo = db.Column(db.Text, nullable=False)
    referencia = db.Column(db.Text)
    recibido_en = db.Column(db.DateTime, nullable=False, default=datetime.now, index=True)
    recibido_por_id = db.Column(db.Integer, db.ForeignKey('usuarios.id'))
    estado = db.Column(db.Text, nullable=False, default='activo', index=True)
    anulado_en = db.Column(db.DateTime)
    anulado_por_id = db.Column(db.Integer, db.ForeignKey('usuarios.id'))
    motivo_anulacion = db.Column(db.Text)

    orden = db.relationship('Orden', backref=db.backref('pagos', lazy=True,
                                order_by='PagoOrden.recibido_en.desc()'))
    presupuesto = db.relationship('Presupuesto')
    receptor = db.relationship('Usuario', foreign_keys=[recibido_por_id])
    anulador = db.relationship('Usuario', foreign_keys=[anulado_por_id])

    def __repr__(self):
        return f'<PagoOrden {self.id} {self.moneda} {self.monto} {self.estado}>'


class Presupuesto(db.Model):
    """Versión inmutable de presupuesto y evidencia de decisión del cliente."""
    __tablename__ = 'presupuestos'

    ESTADOS = ('pendiente', 'aprobado', 'rechazado', 'sustituido')
    METODOS_RESPUESTA = ('presencial', 'telefono', 'whatsapp', 'correo', 'otro')

    id = db.Column(db.Integer, primary_key=True)
    orden_id = db.Column(db.Integer, db.ForeignKey('ordenes.id'), nullable=False,
                         index=True)
    version = db.Column(db.Integer, nullable=False)
    estado = db.Column(db.Text, nullable=False, default='pendiente', index=True)
    moneda = db.Column(db.Text, nullable=False, default='CUP')
    subtotal = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    descuento = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    impuesto_porcentaje = db.Column(db.Numeric(5, 2), nullable=False, default=0)
    impuesto_monto = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    total = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    validez_hasta = db.Column(db.Date)
    observaciones = db.Column(db.Text)
    creado_en = db.Column(db.DateTime, nullable=False, default=datetime.now)
    creado_por_id = db.Column(db.Integer, db.ForeignKey('usuarios.id'))
    respondido_en = db.Column(db.DateTime)
    nombre_quien_responde = db.Column(db.Text)
    metodo_respuesta = db.Column(db.Text)
    evidencia_respuesta = db.Column(db.Text)

    orden = db.relationship('Orden', back_populates='presupuestos')
    creador = db.relationship('Usuario', foreign_keys=[creado_por_id])
    items = db.relationship('PresupuestoItem', back_populates='presupuesto',
                            cascade='all, delete-orphan', order_by='PresupuestoItem.id')

    __table_args__ = (
        db.UniqueConstraint('orden_id', 'version', name='uq_presupuesto_orden_version'),
    )


class PresupuestoItem(db.Model):
    """Línea de presupuesto: conserva descripción y precio aunque cambie inventario."""
    __tablename__ = 'presupuesto_items'

    id = db.Column(db.Integer, primary_key=True)
    presupuesto_id = db.Column(db.Integer, db.ForeignKey('presupuestos.id'),
                               nullable=False, index=True)
    tipo = db.Column(db.Text, nullable=False, default='servicio')
    descripcion = db.Column(db.Text, nullable=False)
    cantidad = db.Column(db.Numeric(12, 3), nullable=False, default=1)
    precio_unitario = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    importe = db.Column(db.Numeric(12, 2), nullable=False, default=0)

    presupuesto = db.relationship('Presupuesto', back_populates='items')


class OrdenPieza(db.Model):
    """Tabla intermedia: piezas usadas en una orden"""
    __tablename__ = 'orden_piezas'
    
    id = db.Column(db.Integer, primary_key=True)
    orden_id = db.Column(db.Integer, db.ForeignKey('ordenes.id'),
                         nullable=False, index=True)
    pieza_id = db.Column(db.Integer, db.ForeignKey('piezas.id'),
                         nullable=True, index=True)  # Nullable para piezas manuales
    cantidad = db.Column(db.Float, nullable=False, default=1)
    precio_unitario = db.Column(db.Float, nullable=False)
    
    # Relación con Pieza (puede ser None para piezas manuales)
    pieza_rel = db.relationship('Pieza', back_populates='orden_piezas', foreign_keys=[pieza_id])
    
    def __repr__(self):
        return f'<OrdenPieza Orden:{self.orden_id} Pieza:{self.pieza_id}>'


class OrdenFoto(db.Model):
    """Fotos del equipo asociadas a una orden (recepción y entrega).

    Permiten documentar el «antes» (cómo llega el equipo) y el «después»
    (cómo se entrega) para historial interno y contenido de redes sociales.
    El archivo se guarda fuera de ``static/`` en ``instance/uploads/ordenes/<orden_id>/``
    y aquí solo se conserva la ruta relativa al almacenamiento privado.
    """
    __tablename__ = 'orden_fotos'

    TIPOS_VALIDOS = ('recepcion', 'entrega')

    id = db.Column(db.Integer, primary_key=True)
    orden_id = db.Column(db.Integer, db.ForeignKey('ordenes.id'),
                         nullable=False, index=True)
    tipo = db.Column(db.Text, nullable=False, default='recepcion')
    nombre_archivo = db.Column(db.Text, nullable=False)
    descripcion = db.Column(db.Text)
    fecha_subida = db.Column(db.DateTime, nullable=False, default=datetime.now)
    usuario_id = db.Column(db.Integer, db.ForeignKey('usuarios.id'))

    orden = db.relationship('Orden', back_populates='fotos')
    usuario = db.relationship('Usuario')

    @property
    def es_recepcion(self):
        return self.tipo == 'recepcion'

    @property
    def es_entrega(self):
        return self.tipo == 'entrega'

    def __repr__(self):
        return f'<OrdenFoto Orden:{self.orden_id} tipo:{self.tipo}>'


class ReservaPieza(db.Model):
    """Solicitud/reserva de una pieza para una orden sin descontar stock al reservar."""
    __tablename__ = 'reservas_piezas'

    ESTADOS = ('solicitada', 'reservada', 'consumida', 'liberada')

    id = db.Column(db.Integer, primary_key=True)
    orden_id = db.Column(db.Integer, db.ForeignKey('ordenes.id'), nullable=False, index=True)
    pieza_id = db.Column(db.Integer, db.ForeignKey('piezas.id'), nullable=False, index=True)
    cantidad = db.Column(db.Float, nullable=False)
    estado = db.Column(db.Text, nullable=False, default='solicitada', index=True)
    observacion = db.Column(db.Text)
    solicitado_en = db.Column(db.DateTime, nullable=False, default=datetime.now, index=True)
    solicitado_por_id = db.Column(db.Integer, db.ForeignKey('usuarios.id'))
    reservado_en = db.Column(db.DateTime)
    consumido_en = db.Column(db.DateTime)
    liberado_en = db.Column(db.DateTime)
    actualizado_por_id = db.Column(db.Integer, db.ForeignKey('usuarios.id'))

    orden = db.relationship('Orden', back_populates='reservas_piezas')
    pieza = db.relationship('Pieza', back_populates='reservas')
    solicitante = db.relationship('Usuario', foreign_keys=[solicitado_por_id])
    actualizador = db.relationship('Usuario', foreign_keys=[actualizado_por_id])

    def __repr__(self):
        return f'<ReservaPieza {self.id} pieza={self.pieza_id} x {self.cantidad} {self.estado}>'


class MovimientoInventario(db.Model):
    """Tabla de movimientos de inventario (entradas y salidas)"""
    __tablename__ = 'movimientos_inventario'
    
    id = db.Column(db.Integer, primary_key=True)
    pieza_id = db.Column(db.Integer, db.ForeignKey('piezas.id'),
                         nullable=False, index=True)
    tipo = db.Column(db.Text, nullable=False)
    cantidad = db.Column(db.Float, nullable=False)
    fecha = db.Column(db.Date, nullable=False, default=date.today, index=True)
    concepto = db.Column(db.Text)
    orden_id = db.Column(db.Integer, db.ForeignKey('ordenes.id'), index=True)
    proveedor_id = db.Column(db.Integer, db.ForeignKey('proveedores.id'))  # Proveedor de la entrada
    
    def __repr__(self):
        return f'<Movimiento {self.tipo} {self.cantidad} {self.pieza_id}>'


class Configuracion(db.Model):
    """Tabla de configuración del taller"""
    __tablename__ = 'configuracion'
    
    clave = db.Column(db.Text, primary_key=True)
    valor = db.Column(db.Text)
    
    def __repr__(self):
        return f'<Configuración {self.clave}={self.valor}>'


class Gasto(db.Model):
    """Tabla de gastos operativos del taller (agua, electricidad, alquiler, etc.)"""
    __tablename__ = 'gastos'
    
    id = db.Column(db.Integer, primary_key=True)
    descripcion = db.Column(db.Text, nullable=False)
    monto = db.Column(db.Float, nullable=False)
    fecha = db.Column(db.Date, nullable=False, default=date.today, index=True)
    
    def __repr__(self):
        return f'<Gasto {self.descripcion} - ${self.monto}>'


class Proveedor(db.Model):
    """Tabla de proveedores de piezas y consumibles"""
    __tablename__ = 'proveedores'
    
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.Text, nullable=False)
    contacto = db.Column(db.Text)
    telefono = db.Column(db.Text)
    tipo = db.Column(db.Text, default='informal', server_default='informal')  # formal o informal
    activo = db.Column(db.Integer, default=1)
    fecha_creacion = db.Column(db.Date, default=date.today)
    
    # Relaciones
    piezas = db.relationship('Pieza', backref='proveedor_rel', lazy=True)
    movimientos = db.relationship('MovimientoInventario', backref='proveedor_rel', lazy=True)
    
    def __repr__(self):
        return f'<Proveedor {self.nombre}>'


FRECUENCIAS_CONTRATO = (
    'semanal',
    'quincenal',
    'mensual',
    'trimestral',
    'semestral',
    'anual',
)


class Contrato(db.Model):
    """Tabla de contratos de mantenimiento periódico con clientes"""
    __tablename__ = 'contratos'
    
    id = db.Column(db.Integer, primary_key=True)
    cliente_id = db.Column(db.Integer, db.ForeignKey('clientes.id'), nullable=False)
    descripcion = db.Column(db.Text)
    frecuencia = db.Column(db.Text, nullable=False)  # semanal, quincenal, mensual, trimestral, semestral, anual
    fecha_inicio = db.Column(db.Date, nullable=False)
    fecha_fin = db.Column(db.Date)
    activo = db.column_property(
        db.Column(db.Integer, default=1), active_history=True)
    precio_mantenimiento = db.Column(db.Float, default=0)
    dispositivos_cubiertos = db.Column(db.Integer, default=1)
    ultima_visita = db.column_property(
        db.Column(db.Date), active_history=True)
    
    # Relación con cliente
    cliente = db.relationship('Cliente', backref='contratos')
    
    def __repr__(self):
        return f'<Contrato Cliente:{self.cliente_id} Frecuencia:{self.frecuencia}>'
    
    def calcular_proxima_visita(self):
        """Calcula la fecha de la próxima visita según la frecuencia.

        Opera con objetos date nativos (columnas db.Date), sin strptime.
        Devuelve un objeto date o ``None`` si el contrato no está activo,
        ya venció o no tiene fecha de inicio válida.

        Para frecuencias mensuales/trimestrales/... se usan meses de
        calendario (no bloques de 30 días), que es lo que espera el taller.
        """
        from datetime import timedelta
        if not self.activo:
            return None
        if not isinstance(self.fecha_inicio, date):
            return None
        if isinstance(self.fecha_fin, date) and self.fecha_fin < date.today():
            return None

        # Hasta la primera visita, la referencia es el inicio del contrato.
        if not isinstance(self.ultima_visita, date):
            proxima = self.fecha_inicio
        else:
            meses = {
                'mensual': 1,
                'trimestral': 3,
                'semestral': 6,
                'anual': 12,
            }.get(self.frecuencia)
            if meses:
                ref = datetime(self.ultima_visita.year,
                               self.ultima_visita.month,
                               self.ultima_visita.day)
                proxima = _add_months(ref, meses).date()
            else:
                dias = {
                    'semanal': 7,
                    'quincenal': 15,
                }.get(self.frecuencia)
                if not dias:
                    # Frecuencia desconocida: no inventar una fecha.
                    return None
                proxima = self.ultima_visita + timedelta(days=dias)

        # No programar visitas más allá del fin del contrato.
        if isinstance(self.fecha_fin, date) and proxima > self.fecha_fin:
            return None
        return proxima


class OrdenNota(db.Model):
    """Tabla de notas internas en órdenes de reparación"""
    __tablename__ = 'orden_notas'
    
    id = db.Column(db.Integer, primary_key=True)
    orden_id = db.Column(db.Integer, db.ForeignKey('ordenes.id'), nullable=False)
    texto = db.Column(db.Text, nullable=False)
    fecha_hora = db.Column(db.DateTime, nullable=False, default=datetime.now)
    usuario_id = db.Column(db.Integer, db.ForeignKey('usuarios.id'))
    
    # Relación con usuario
    usuario = db.relationship('Usuario', backref='notas')
    
    def __repr__(self):
        return f'<Nota Orden:{self.orden_id} {self.fecha_hora}>'


# ======================================================================
# AUDITORÍA (anti-fraude interno) — bitácora inmutable append-only
# ======================================================================
class AuditLog(db.Model):
    """Registro inmutable de auditoría (append-only).

    Cada creación, actualización o eliminación sobre un modelo crítico
    (Orden, Pieza, MovimientoInventario, ...) genera automáticamente una
    fila aquí mediante los eventos ORM `after_insert` / `after_update` /
    `after_delete` registrados más abajo (con la fotografía previa del
    evento `before_flush` para poder reconstruir `old_values`).

    SEGURIDAD:
    - La clase NO define ningún método de edición ni eliminación: la
      bitácora es solo lectura. El blueprint `/admin/auditoria` únicamente
      consulta; no existe ninguna vista POST/PUT/DELETE para alterar logs.
    - `username` se guarda desnormalizado: sobrevive aunque borren la
      cuenta del usuario auditado.
    - `old_values` / `new_values` se serializan como String JSON.
    """
    __tablename__ = 'audit_log'

    ACCIONES_VALIDAS = ['CREATE', 'UPDATE', 'DELETE']

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('usuarios.id'), nullable=True)
    username = db.Column(db.Text, index=True)        # copia del login al momento del cambio
    action = db.Column(db.Text, nullable=False)      # CREATE | UPDATE | DELETE
    table_name = db.Column(db.Text, nullable=False, index=True)  # tabla afectada (p.ej. 'ordenes')
    record_id = db.Column(db.Text)                   # PK del registro (texto: soporta PK compuestas)
    old_values = db.Column(db.Text)                  # JSON valores anteriores (UPDATE/DELETE)
    new_values = db.Column(db.Text)                  # JSON valores nuevos (CREATE/UPDATE)
    timestamp = db.Column(db.DateTime, nullable=False, default=datetime.now, index=True)
    ip_address = db.Column(db.Text)

    def __repr__(self):
        return f'<AuditLog {self.action} {self.table_name}:{self.record_id} por {self.username}>'

    # --- Utilidades de SOLO LECTURA para la vista ---------------------
    def valores_antiguos(self):
        """Decodifica old_values (JSON -> dict)."""
        try:
            return json.loads(self.old_values) if self.old_values else {}
        except (ValueError, TypeError):
            return {}

    def valores_nuevos(self):
        """Decodifica new_values (JSON -> dict)."""
        try:
            return json.loads(self.new_values) if self.new_values else {}
        except (ValueError, TypeError):
            return {}

    def resumen_cambios(self):
        """[(campo, valor_antes, valor_despues)] para mostrar en la tabla."""
        if self.action == 'CREATE':
            return [(k, None, v) for k, v in sorted(self.valores_nuevos().items())]
        if self.action == 'DELETE':
            return [(k, v, None) for k, v in sorted(self.valores_antiguos().items())]
        antes, despues = self.valores_antiguos(), self.valores_nuevos()
        return [(k, antes.get(k), despues.get(k))
                for k in sorted(set(antes) | set(despues))
                if antes.get(k) != despues.get(k)]


# ----------------------------------------------------------------------
# Hooks de SQLAlchemy: captura automática de cambios en modelos críticos
# ----------------------------------------------------------------------
# Modelos cuyas mutaciones deben quedar registradas (fraude interno:
# borrar órdenes, manipular stock, alterar facturación, etc.).
MODELOS_AUDITADOS = (
    'Orden', 'Pieza', 'MovimientoInventario', 'OrdenPieza', 'Gasto',
    'Proveedor', 'Cliente', 'Dispositivo', 'Tecnico', 'Contrato',
    'Configuracion', 'Usuario', 'OrdenNota', 'Presupuesto', 'PresupuestoItem', 'PagoOrden', 'ReservaPieza',
)

# Campos que NUNCA se copian al log (material de autenticación).
CAMPOS_SENSIBLES = {'password_hash'}


def _valor_serializable(valor):
    """Convierte un valor de columna a algo JSON-serializable."""
    if isinstance(valor, datetime):
        return valor.isoformat(sep=' ', timespec='seconds')
    if isinstance(valor, date):
        return valor.isoformat()
    if isinstance(valor, (int, float, str, bool)) or valor is None:
        return valor
    return str(valor)


def _valores_actuales(mapper, target):
    """Fotografía los valores corrientes de todas las columnas del objeto."""
    vals = {}
    for prop in mapper.column_attrs:
        clave = prop.key
        if clave in CAMPOS_SENSIBLES:
            continue
        try:
            raw = getattr(target, clave, None)
        except Exception:
            raw = None
        vals[clave] = _valor_serializable(raw)
    return vals


def _contexto_usuario():
    """Identifica al usuario/IP responsables del cambio.

    Devuelve (user_id, username, ip). Fuera de contexto de request (CLI,
    scripts de migración) registra 'sistema'.
    """
    user_id, username, ip = None, 'sistema', None
    try:
        from flask import has_request_context, request
        from flask_login import current_user
        if has_request_context():
            ip = request.headers.get('X-Forwarded-For', request.remote_addr)
            if ip:
                ip = ip.split(',')[0].strip()
            try:
                if current_user.is_authenticated:
                    user_id = current_user.id
                    username = current_user.usuario
            except Exception:
                pass
    except Exception:
        pass
    return user_id, username, ip


def _record_id_de(mapper, target):
    """PK del registro como texto (soporta claves primarias compuestas)."""
    try:
        partes = []
        for col in mapper.primary_key:
            # resolver la columna -> atributo ORM por su nombre de columna;
            # si no hay atributo directo, leer el valor desde la identidad.
            attr = None
            for a in mapper.attrs:
                if getattr(a, 'key', None) == col.key or getattr(a, 'key', None) == col.name:
                    attr = a
                    break
            if attr is not None:
                valor = getattr(target, attr.key, None)
            else:
                valor = getattr(target, col.key, None)
            partes.append('' if valor is None else str(valor))
        return ','.join(partes)
    except Exception:
        return ''


def _historial_update(mapper, target):
    """Reconstruye (old, new) de un UPDATE desde la historia de atributos.

    Los hooks after_* se ejecutan DESPUÉS de que SQLAlchemy aplicó los
    cambios en la BD y limpió la historia; por eso `before_flush` guarda
    una copia del historial por clave primaria (ver `_auditar_before_flush`).
    Si no hay copia (p.ej. flush sin paso previo), se degrada con gracia:
    `new_values` = estado actual y `old_values` = None.
    """
    state_key = None
    try:
        ident = db.inspect(target).identity
        if ident is not None:
            rid = ','.join(str(v) for v in (ident if isinstance(ident, tuple) else (ident,)))
            # Clave compuesta por tabla + PK: dos modelos con id=1 en el mismo
            # flush NO deben colisionar en el diccionario de instantáneas.
            state_key = (mapper.local_table.name, rid)
    except Exception:
        state_key = None
    snapshot = _SNAPSHOTS_UPDATE.pop(state_key, None) if state_key else None
    if snapshot:
        return snapshot
    # Fallback: solo valores nuevos (no poderemos saber los antiguos)
    return None, _valores_actuales(mapper, target)


# Copia temporal del historial de atributos tomada en before_flush:
#   {record_id: (old_values_dict, new_values_dict)}
# Se consume en after_update (mismo flush) y se descarta si hay rollback.
_SNAPSHOTS_UPDATE = {}


@event.listens_for(db.session, 'before_flush')
def _auditar_before_flush(session, flush_context, instances):
    """Fotografía ANTES del flush el historial old/new de cada objeto dirty.

    Necesario porque after_update corre después de que SQLAlchemy limpia
    la `AttributeHistory`; sin esta copia no podríamos llenar old_values.
    """
    _SNAPSHOTS_UPDATE.clear()
    for obj in list(session.dirty):
        if not session.is_modified(obj, include_collections=False):
            continue
        mapper = db.inspect(type(obj))
        if mapper.class_.__name__ not in MODELOS_AUDITADOS:
            continue
        state = db.inspect(obj)
        ident = state.identity
        if ident is None:
            continue

        # Si algún atributo cambió pero SQLAlchemy ya no conserva el valor
        # anterior (objeto expirado / recargado), se recupera la fila
        # pre-flush directamente de la base de datos.
        necesita_bd = False
        for prop in mapper.column_attrs:
            if prop.key in CAMPOS_SENSIBLES:
                continue
            hist = state.attrs[prop.key].history
            if hist.has_changes() and not hist.deleted:
                necesita_bd = True
                break

        old_row = None
        if necesita_bd:
            try:
                valores = ident if isinstance(ident, tuple) else (ident,)
                condiciones = [col == v for col, v in zip(mapper.primary_key, valores)]
                old_row = session.connection().execute(
                    mapper.local_table.select().where(*condiciones)
                ).mappings().first()
            except Exception:
                old_row = None

        old, new = {}, {}
        for prop in mapper.column_attrs:
            clave = prop.key
            if clave in CAMPOS_SENSIBLES:
                continue
            hist = state.attrs[clave].history
            if not hist.has_changes():
                continue
            if hist.deleted:
                antes = hist.deleted[0]
            elif old_row is not None:
                antes = old_row.get(prop.columns[0].name)
            else:
                antes = None
            despues = hist.added[0] if hist.added else None
            old[clave] = _valor_serializable(antes)
            new[clave] = _valor_serializable(despues)

        if old or new:
            rid = ','.join(str(v) for v in (ident if isinstance(ident, tuple) else (ident,)))
            _SNAPSHOTS_UPDATE[(mapper.local_table.name, rid)] = (old, new)


@event.listens_for(db.session, 'after_rollback')
def _auditar_tras_rollback(session):
    """Si el cambio auditado se revirtió, descartamos su instantánea."""
    _SNAPSHOTS_UPDATE.clear()


_TABLA_AUDITORIA_VERIFICADA = False


def _asegurar_tabla_auditoria(conn):
    """Crea `audit_log` si falta (idempotente).

    El esquema se gestiona con Flask-Migrate (`flask db upgrade`), pero las
    bases de datos que se crearon ANTES de la migración b7c31d92e4a1 no
    tienen la tabla. Como los hooks de auditoría se ejecutan dentro del
    commit del cambio auditado, su fallo convertía cualquier alta (p. ej.
    POST /ordenes/nuevo) en un error 500 "no such table: audit_log".

    Esta comprobación garantiza que la bitácora exista aunque el taller no
    haya aplicado la migración todavía; la creación es segura porque la
    tabla es append-only y no interfiere con Alembic (que detectará la
    tabla ya existente o puede gestionarse con `flask db stamp`).
    """
    global _TABLA_AUDITORIA_VERIFICADA
    if _TABLA_AUDITORIA_VERIFICADA:
        return
    try:
        AuditLog.__table__.create(bind=conn, checkfirst=True)
        _TABLA_AUDITORIA_VERIFICADA = True
    except Exception:
        # Si aun así no se puede crear, no dejemos abortar la operación de
        # negocio: la auditoría es valiosa, pero no debe tumbar la app.
        pass


def _escribir_log(action, target, mapper, old=None, new=None):
    """Inserta la fila de auditoría en la MISMA transacción del cambio.

    Usa connection.execute() con un INSERT de nivel Core (no ORM) para:
    1) mantener el log atómicamente unido al cambio auditado (si el commit
       falla, el log tampoco existe; si alguien borra el dato, la prueba
       queda escrita en el mismo COMMIT), y
    2) evitar recursión sobre los propios listeners de AuditLog.
    """
    user_id, username, ip = _contexto_usuario()
    session = object_session(target) or db.session
    conn = session.connection()
    _asegurar_tabla_auditoria(conn)
    stmt = AuditLog.__table__.insert().values(
        user_id=user_id,
        username=username,
        action=action,
        table_name=mapper.local_table.name,
        record_id=_record_id_de(mapper, target),
        old_values=json.dumps(old, ensure_ascii=False, default=str) if old is not None else None,
        new_values=json.dumps(new, ensure_ascii=False, default=str) if new is not None else None,
        timestamp=datetime.now(),
        ip_address=ip,
    )
    conn.execute(stmt)


# --- Hooks por modelo crítico -----------------------------------------
# Un listener por evento se registra sobre la CLASE BASE (db.Model) y se
# filtra por nombre de modelo: así cubrimos Orden, Pieza,
# MovimientoInventario y el resto de MODELOS_AUDITADOS con un solo juego
# de eventos, tal como exige la política anti-fraude.

@event.listens_for(db.Model, 'after_insert', propagate=True)
def _audit_after_insert(mapper, connection, target):
    """CREATE: guarda la fotografía completa del registro nuevo."""
    if type(target).__name__ in MODELOS_AUDITADOS:
        _escribir_log('CREATE', target, mapper, old=None,
                      new=_valores_actuales(mapper, target))


@event.listens_for(db.Model, 'after_update', propagate=True)
def _audit_after_update(mapper, connection, target):
    """UPDATE: guarda SOLO los campos que cambiaron (old -> new)."""
    if type(target).__name__ not in MODELOS_AUDITADOS:
        return
    old, new = _historial_update(mapper, target)
    if old is None and new is None:
        return
    _escribir_log('UPDATE', target, mapper, old=old, new=new)


@event.listens_for(db.Model, 'after_delete', propagate=True)
def _audit_after_delete(mapper, connection, target):
    """DELETE: conserva el contenido íntegro del registro borrado.

    Clave contra el fraude interno (ej. técnico que elimina una orden):
    incluso si el borrado es físico, la bitácora permite reconstruirlo.
    """
    if type(target).__name__ in MODELOS_AUDITADOS:
        _escribir_log('DELETE', target, mapper,
                      old=_valores_actuales(mapper, target), new=None)
