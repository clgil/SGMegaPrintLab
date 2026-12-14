# Sistema de Gestión para Taller de Reparación y Mantenimiento de Impresoras

**Adaptado a la realidad cubana - Junio 2026**

> 📘 **Guía vigente:** la instalación completa, el despliegue en hosting/VPS,
> las variables de entorno, los respaldos y la seguridad se documentan en el
> [`README.md` de la raíz](../README.md). Este documento es un resumen del
> módulo y puede quedar desactualizado en detalles operativos.

## Descripción

Sistema informático offline para automatizar la gestión de un taller independiente de reparación y mantenimiento de impresoras. Diseñado específicamente para las condiciones operativas, económicas y logísticas de Cuba.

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
| `flask --app app db current` | Muestra la revisión aplicada (cabeza: `3c7e9a1b5d24`) |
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
