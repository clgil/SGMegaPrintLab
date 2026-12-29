# Sistema de Gestión para Taller de Reparación y Mantenimiento de Impresoras

**Adaptado a la realidad cubana - Junio 2026**

> 📘 **Guía vigente:** la instalación completa, el despliegue en hosting/VPS,
> las variables de entorno, los respaldos y la seguridad se documentan en el
> [`README.md` de la raíz](../README.md). Este documento es un resumen del
> módulo y puede quedar desactualizado en detalles operativos.

## Garantías y reingresos

En la edición de una orden se puede definir una garantía de 0 a 60 meses (0 = sin garantía). El plazo comienza en la fecha en que el equipo se marca como entregado; si se modifica la duración después de la entrega, la fecha de vencimiento se recalcula desde esa entrega.

Mientras la garantía esté vigente, la orden original esté entregada y tenga un dispositivo asociado, el detalle permite registrar un reingreso. El sistema crea una nueva orden vinculada a la original, conserva el cliente y el equipo, y la muestra en el historial del dispositivo. El vínculo identifica el antecedente, pero no determina automáticamente que la avería esté cubierta ni que la reparación sea gratuita: el técnico debe evaluar la causa y las condiciones de garantía. Si corresponde cobrar, se debe emitir y documentar el presupuesto de la nueva orden.

## Descripción

Sistema informático offline para automatizar la gestión de un taller independiente de reparación y mantenimiento de impresoras. Diseñado específicamente para las condiciones operativas, económicas y logísticas de Cuba.

## Presupuestos y aprobación del cliente

Desde el detalle de una orden se puede emitir una versión de presupuesto. El documento conserva una instantánea de las piezas/materiales y la mano de obra, además de moneda (CUP, USD o MLC), descuento, impuesto configurable, total, validez y observaciones. Las versiones anteriores se conservan; una nueva versión sustituye únicamente la anterior que siga pendiente.

Cuando el cliente comunique su decisión, el personal autorizado registra aprobación o rechazo, nombre de quien responde, medio de comunicación y referencia/evidencia. Este registro interno no representa una firma electrónica ni sustituye la conservación del mensaje o documento original. Si cambian piezas o mano de obra después de emitir/aprobar, la versión anterior queda sustituida y debe emitirse otra. Una orden con presupuesto emitido no puede pasar a reparación, listo o entrega hasta que la última versión esté aprobada; las órdenes antiguas sin presupuesto mantienen su flujo anterior.

La nueva estructura se incorpora con las migraciones Alembic `9a2f7c1d4e60` y `a7c4e92b1f60`. CUP es la moneda predeterminada; no se realiza conversión automática entre monedas. Antes de actualizar una instalación existente, crear y verificar un respaldo integral que incluya la base SQLite y `static/uploads`; después ejecutar `flask db upgrade` y comprobar `flask db current`.

## Características Principales

- ✅ **100% Offline**: No requiere conexión a Internet
- ✅ **Bajos recursos**: Funciona en equipos con 1-4 GB RAM
- ✅ **SQLite**: Base de datos ligera y portable
- ✅ **Interfaz simple**: Botones grandes, navegación clara
- ✅ **Moneda CUP**: Precios en pesos cubanos
- ✅ **Respaldo USB**: Copia de seguridad sencilla

## Requisitos del Sistema

### Hardware
- PC de escritorio o portátil
- RAM: 1 GB mínimo (recomendado 2 GB)
- Almacenamiento: 500 MB libres
- Resolución: 1024x768 o superior

### Software
- Python 3.10 o superior
- Windows 10/11 o Linux (Ubuntu, Debian o similar)

## Instalación

### En Windows

1. Abra una terminal (CMD o PowerShell) en la carpeta del proyecto
2. Ejecute el script de instalación:
   ```batch
   install.bat
   ```
3. El script hará lo siguiente:
   - Verificará que Python esté instalado
   - Creará un entorno virtual
   - Instalará las dependencias
   - Aplicará las migraciones (`flask db upgrade`)
   - Creará los datos iniciales (`flask init-db`)

4. Inicie el servidor manualmente:
   ```batch
   venv\Scripts\activate
   python app.py
   ```

### En Linux

1. Abra una terminal en la carpeta del proyecto
2. Ejecute el script de instalación:
   ```bash
   chmod +x install.sh
   ./install.sh
   ```
3. Active el entorno e inicie:
   ```bash
   source venv/bin/activate
   python app.py
   ```

### Instalación Manual

Si prefiere instalar manualmente:

```bash
# Crear y activar el entorno virtual
python -m venv venv
# Windows:
venv\Scripts\activate
# Linux:
source venv/bin/activate

# Instalar dependencias
pip install -r requirements.txt

# Crear .env a partir de la plantilla y definir SECRET_KEY
cp ../.env.example ../.env

# Esquema primero, datos después
flask --app app db upgrade
flask --app app init-db

# Iniciar la aplicación
python app.py
```

> **Orden obligatorio:** `flask db upgrade` crea o actualiza las tablas;
> `flask init-db` solo inserta datos iniciales y no crea tablas.

> **Nota:** `pip install -r requirements.txt` ya **no requiere dependencias del
> sistema operativo** (ni libpango, ni cairo, ni libharfbuzz). La generación de
> PDFs usa únicamente **fpdf2**, una librería 100% Python puro, pensada para
> despliegues offline tanto en Linux como en Windows.

### Dependencias de PDF y fuentes Unicode

Toda la renderización de PDFs (recibos de órdenes de reparación y reportes
administrativos) está centralizada en `services/pdf_service.py` y se basa
exclusivamente en **fpdf2**:

- **Sin dependencias nativas**: no es necesario instalar paquetes del sistema
  como los que exigiría WeasyPrint (`libpango1.0-dev`, `libharfbuzz-dev`,
  `libffi-dev`), lo que simplifica el despliegue offline.
- **Fuentes Unicode**: para soportar correctamente los caracteres del español
  (á, é, í, ó, ú, ñ, ¿, ¡) el servicio registra las fuentes **DejaVu Sans**
  incluidas en el proyecto dentro de `static/fonts/` (`DejaVuSans.ttf` y
  `DejaVuSans-Bold.ttf`). No se requiere ninguna instalación adicional; si
  esas fuentes no estuvieran disponibles, el servicio busca alternativas del
  sistema y, en último caso, recurre a Helvetica con sanitización de texto.

## Uso del Sistema

### Acceso Inicial

1. Abra su navegador web
2. Navegue a: `http://localhost:5000`
3. Inicie sesión con:
   - **Usuario**: `admin`
   - **Contraseña**: la definida en `ADMIN_PASSWORD` o la que `flask init-db`
     generó y mostró **una sola vez** durante la instalación.

> 🔒 Cambie esta contraseña inmediatamente después del primer acceso (menú lateral → **Cambiar Clave**). No existe una contraseña fija conocida: si la perdió, restablézcala desde la consola como se indica más abajo.

### Módulos Disponibles

#### 📊 Panel de Control
- Vista general de órdenes activas
- Alertas de stock bajo
- Ingresos del mes
- Gráfico de ingresos mensuales

#### 📋 Órdenes de Reparación
- Crear nuevas órdenes con número automático (OT-AA-0001)
- Asignar técnicos
- Registrar piezas utilizadas
- Calcular costos automáticamente
- Cambiar estados: Recibido → Diagnóstico → Reparación → Listo → Entregado
- Imprimir recibos

#### 👥 Clientes
- Registrar clientes (Particular, Empresa estatal, Cuentapropista)
- Buscar por nombre o teléfono
- Historial de dispositivos y órdenes

#### 🖨️ Dispositivos
- Registrar impresoras por cliente
- Tipos: Láser, Inyección, Matricial, Multifuncional
- Historial de problemas frecuentes

#### 📦 Inventario
- Catálogo de piezas y consumibles
- Control de stock con alertas de mínimo
- Entradas y salidas automáticas
- Categorías personalizables
- Historial de movimientos

#### 🔧 Técnicos
- Registro de técnicos del taller
- Asignación a órdenes

#### 📈 Reportes
- Ingresos por período (exportable a CSV y PDF)
- Órdenes por estado
- Piezas más utilizadas
- Clientes activos
- Gastos operativos y configuración financiera (tributos cubanos)

#### 💾 Respaldo
- Crear copia de seguridad de la base de datos
- Restaurar desde respaldo
- Configurar datos del taller para impresiones

#### 📝 Auditoría (solo administradores)
- Bitácora anti-fraude en `/admin/auditoria` (tabla `audit_log`)
- Registro automático de altas, ediciones y bajas por tabla
- Solo lectura desde la interfaz; purga únicamente por CLI (`flask purge-audit-log`)

#### ❓ Ayuda y PWA
- Ayuda contextual integrada por módulo (`/ayuda`)
- Manifiesto PWA + Service Worker: instalable y usable en móviles

## Procedimiento de Respaldo y Restauración

### Crear Respaldo

1. Vaya al módulo "Respaldo" en el menú lateral
2. Haga clic en "Crear Respaldo"
3. El sistema generará un archivo `taller_backup_YYYYMMDD_HHMMSS.db`
4. Copie este archivo a una memoria USB para mayor seguridad

### Restaurar Respaldo

1. Vaya al módulo "Respaldo"
2. Seleccione "Restaurar Respaldo"
3. Elija el archivo `.db` de respaldo
4. Confirme la operación (se creará un respaldo automático previo)

**Importante**: Realice respaldos regularmente, especialmente antes de actualizaciones o en caso de inestabilidad eléctrica.

## Estructura del Proyecto

```
taller_impresoras/
├── app.py                  # Punto de entrada (create_app + comandos CLI)
├── models.py               # Modelos de BD, auditoría y helpers de fechas
├── requirements.txt        # Dependencias de Python
├── config/                 # Configuración por entorno (dev/prod/test)
│   └── __init__.py
├── services/               # Lógica de negocio y extensiones
│   ├── extensions.py       # db, login_manager, migrate
│   ├── dashboard_service.py# Estadísticas del panel
│   └── pdf_service.py      # PDFs con fpdf2 (recibos y reportes)
├── migrations/             # Migraciones Alembic (esquema versionado)
│   └── versions/           # esquema inicial + audit_log
├── routes/                 # Blueprints de rutas
│   ├── auth.py             # Autenticación, registro, cambio de clave
│   ├── clientes.py         # Gestión de clientes
│   ├── dispositivos.py     # Gestión de dispositivos
│   ├── ordenes.py          # Órdenes de reparación
│   ├── inventario.py       # Inventario de piezas
│   ├── usuarios.py         # Gestión de usuarios
│   ├── tecnicos.py         # Gestión de técnicos
│   ├── proveedores.py      # Gestión de proveedores
│   ├── contratos.py        # Contratos de mantenimiento
│   ├── reportes.py         # Reportes, finanzas, CSV/PDF
│   ├── backup.py           # Respaldo y restauración
│   ├── auditoria.py        # Bitácora de auditoría (solo admin)
│   ├── decorators.py       # Decoradores de roles
│   ├── validators.py       # Validadores de datos
│   └── ayuda/              # Módulo de ayuda contextual
├── static/                 # Archivos estáticos
│   ├── css/               # Hojas de estilo
│   ├── js/                # JavaScript
│   ├── fonts/             # Fuentes DejaVu Sans (PDFs Unicode)
│   ├── icons/             # Íconos PWA
│   ├── manifest.json      # Manifiesto PWA
│   └── sw.js              # Service Worker
├── templates/              # Plantillas HTML
│   ├── base.html          # Layout principal
│   ├── dashboard.html     # Panel de control
│   ├── login.html         # Inicio de sesión
│   ├── clientes/          # Plantillas de clientes
│   ├── dispositivos/      # Plantillas de dispositivos
│   ├── ordenes/           # Plantillas de órdenes
│   ├── inventario/        # Plantillas de inventario
│   ├── tecnicos/          # Plantillas de técnicos
│   ├── reportes/          # Plantillas de reportes
│   ├── proveedores/       # Plantillas de proveedores
│   ├── contratos/         # Plantillas de contratos
│   ├── usuarios/          # Plantillas de usuarios
│   ├── auditoria/         # Plantillas de auditoría
│   ├── backup/            # Plantillas de respaldo
│   └── ayuda/             # Plantillas de ayuda
├── backup/                 # Respaldos de base de datos (no versionado)
├── logs/                   # app.log rotativo (no versionado)
└── instance/               # Base de datos SQLite (no versionada)
    └── taller.db
```

### Comandos CLI

| Comando | Descripción |
|---------|-------------|
| `flask --app app db upgrade` | Crea/actualiza el esquema de la BD con Alembic (necesario antes de `init-db`) |
| `flask --app app db current` | Muestra la revisión aplicada (revisión actual del proyecto: `d3f5a9b2c741`) |
| `flask --app app init-db` | Crea los datos iniciales (admin, configuración y técnico). No crea tablas |
| `flask --app app crear-usuario` | Crea un usuario desde la terminal |
| `flask --app app backup-auto --retener 30` | Respaldo verificado con rotación |
| `flask --app app restaurar ARCHIVO --si` | Restaura con respaldo previo y reversión |
| `flask --app app diagnostico` | Revisa base, disco y último respaldo |
| `flask --app app alertas` | Stock bajo, contratos próximos y respaldo vencido |
| `flask --app app purge-audit-log --dias N [--si]` | Purga la bitácora de auditoría (única vía autorizada de borrado) |
| `flask --app app purge-login-intentos --dias N` | Purga intentos de login antiguos |
| `flask --app app fix-dates [--dry-run]` | Normaliza fechas históricas en texto a tipos date/datetime |

## Solución de Problemas

### La aplicación no inicia

1. Verifique que Python 3.10+ esté instalado: `python --version`
2. Asegúrese de que el entorno virtual esté activado
3. Reinstale las dependencias: `pip install -r requirements.txt`
4. Revise `logs/app.log` o la consola para ver el error real

### Error de base de datos

1. **No borre** `instance/taller.db`: contiene todos los datos del taller.
2. Ejecute `flask --app app db upgrade` para aplicar migraciones pendientes.
3. Si la base está dañada, detenga la aplicación y restaure el último respaldo
   con `flask --app app restaurar ARCHIVO --si`.
4. Si no hay respaldo, haga una copia del archivo antes de cualquier reparación
   manual y consulte el README principal.

### Puerto ya en uso

El puerto 5000 está ocupado. Use otra variable de entorno sin editar el código:

```bash
FLASK_PORT=5001 python app.py
```

En producción, cambie el `--bind` de Gunicorn.

## Seguridad

- Las contraseñas se almacenan con hash seguro de **Werkzeug (scrypt)**, nunca en texto plano
- Sesiones y CSRF firmados; en producción se exige `SECRET_KEY` y HTTPS
- Cambie la contraseña inicial después del primer acceso
- Los detalles y el checklist de producción están en [`../SECURITY.md`](../SECURITY.md)

## Actualización de Contraseña

Para cambiar la contraseña del administrador:

1. Inicie sesión como admin
2. Vaya al menú lateral → **Cambiar Clave** (`/auth/cambiar_password`)
3. O, si perdió el acceso, use la consola de Python:

```python
from app import create_app
from services.extensions import db
from models import Usuario

app = create_app()
with app.app_context():
    user = Usuario.query.filter_by(usuario='admin').first()
    user.set_password('NuevaContraseña')
    db.session.commit()
```

También puede crear un usuario nuevo desde la terminal: `flask crear-usuario`.

## Soporte y Mantenimiento

Este sistema es autocontenido y no requiere soporte externo. Para modificaciones o ampliaciones, consulte el código fuente comentado en español.

## Licencia

Sistema desarrollado para uso interno de talleres independientes en Cuba.

---

**Desarrollado adaptándose a la realidad cubana - 2026**

## Pagos parciales y saldo de órdenes

En el detalle de una orden, un administrador puede registrar cobros parciales o totales por efectivo, transferencia, tarjeta u otro método. El sistema toma la moneda del último presupuesto aprobado; si la orden es antigua y no tiene presupuesto, utiliza CUP para mantener compatibilidad con el importe histórico. No se puede elegir otra moneda desde el formulario, superar el saldo ni registrar cobros si el último presupuesto no está aprobado.

Los pagos conservan fecha/hora, usuario receptor, referencia y método. Una anulación exige motivo y conserva el registro original con quién y cuándo la realizó; no se elimina el cobro. El saldo se calcula solo con pagos activos de la misma moneda. No existe conversión automática entre CUP, USD y MLC.

Esta versión es un libro de cobros y cuentas por cobrar por orden, no un módulo completo de caja ni un reporte de utilidad. Los gastos heredados no tienen moneda y no se deben sumar a ingresos multidivisa hasta que se complete el diseño de caja y egresos.


## Acciones rápidas para el técnico

El detalle de cada orden ofrece el siguiente paso válido según su estado: iniciar diagnóstico, esperar piezas, iniciar reparación, marcar el equipo listo, reabrir la reparación o registrar la entrega. El formulario completo de edición se conserva para cancelar órdenes o ajustar piezas y datos.

Cada acción rápida puede incluir una observación breve, que queda registrada con fecha, hora y usuario en las notas de seguimiento del expediente. El técnico puede escribir o guardar el diagnóstico desde el mismo detalle, incluso sin cambiar de etapa. El sistema impide saltos de etapa, exige diagnóstico antes de iniciar o cerrar la reparación y exige aprobación del último presupuesto cuando existe. Las acciones de marcar listo, reabrir y entregar muestran una confirmación con el efecto esperado. Al registrar la entrega se guarda la fecha y se activa la garantía configurada. Se recomienda añadir fotos del equipo antes de entregarlo; no se bloquea el flujo si el técnico decide no adjuntarlas.


## Solicitudes y reservas de piezas

Desde el detalle de una orden, el técnico puede solicitar una pieza del inventario e indicar la cantidad necesaria. El sistema compara el stock físico con las reservas activas de otras órdenes. Si hay disponibilidad suficiente, la pieza queda reservada inmediatamente; si no, la solicitud queda pendiente para intentar reservarla cuando entre mercancía.

**Reservar no descuenta el inventario.** El stock físico solo baja cuando el técnico pulsa **Confirmar uso**. En ese momento se registra la salida en el historial de inventario y se añade la pieza a las piezas utilizadas de la orden. Una reserva puede liberarse sin movimiento de stock. Al cancelar o entregar una orden, las solicitudes/reservas que no se consumieron se liberan automáticamente. El inventario muestra por separado existencia física, reservado y disponible.

El sistema impide reducir manualmente el stock físico por debajo de las cantidades ya reservadas. Las reservas pendientes o activas deben resolverse antes de desactivar el módulo.


### Panel central de solicitudes

El administrador puede abrir **Inventario → Solicitudes** desde el menú lateral o desde el botón **Solicitudes** del inventario. El panel reúne las solicitudes pendientes y las reservas activas de todas las órdenes, con cliente, equipo, pieza, cantidad, nota, solicitante y disponibilidad actual. Permite filtrar pendientes, reservadas o todo el historial y abrir directamente la orden relacionada.

Cuando llega una pieza, **Reservar ahora** vuelve a comprobar la disponibilidad en el servidor. Si el stock alcanza, la solicitud pasa a reservada; si no, permanece pendiente. Esta acción no descuenta existencias: el consumo se confirma desde el detalle de la orden. El panel global está limitado al administrador; los técnicos continúan gestionando sus solicitudes desde cada orden.

## Módulos opcionales

El administrador dispone de **Configuración → Módulos** (también accesible desde el menú lateral). En la versión actual se pueden activar o desactivar: **Presupuestos y aprobación**, **Pagos y saldos** y **Solicitudes y reservas de piezas**. Los tres vienen activados por defecto para conservar el comportamiento de instalaciones existentes.

Al desactivar un módulo se ocultan sus secciones y se bloquean sus rutas de operación en el servidor. Los registros históricos no se borran. No se permite desactivar Reservas de piezas mientras existan solicitudes o reservas pendientes/activas. Órdenes, clientes, inventario base y técnicos permanecen como funciones esenciales.

### Portal de clientes

El registro público crea solicitudes de acceso desactivadas. Un administrador debe vincular cada solicitud con una ficha de cliente existente o crear una nueva desde **Usuarios → Solicitudes de acceso**. Una vez aprobada, la empresa puede consultar sus órdenes en **Mis equipos y órdenes**. El portal filtra órdenes y fotografías por la ficha de cliente asociada; las fotografías de órdenes se guardan fuera de `static/` y se sirven mediante una ruta autenticada.

Para instalaciones existentes, los archivos históricos de `static/uploads/ordenes/` deben trasladarse al directorio privado `instance/uploads/ordenes/` antes de habilitar el portal en producción, conservando las rutas relativas `uploads/ordenes/...` almacenadas en la base de datos. No publicar el directorio `instance/` como contenido estático.

Guía de preparación para el alojamiento futuro: [`PYTHONANYWHERE_DEPLOYMENT.md`](PYTHONANYWHERE_DEPLOYMENT.md). La plantilla WSGI está en `pythonanywhere_wsgi.example.py`; sustituir rutas y configurar secretos privados antes de usarla.
