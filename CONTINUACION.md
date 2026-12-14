# Continuación del proyecto SGMegaPrintLab — Fases 1 a 6

> **Fecha:** 14/12/2026
> **Rama de trabajo:** `fase-1-seguridad`
> **Ruta analizada/original:** `/home/megakaos/Descargas/SGMegaPrintLab`
> **Propósito de este documento:** poder retomar el trabajo desde otro PC con OpenCode sin perder contexto.

---

## 1. Qué se hizo

### 1.1. Fase 1 — Seguridad y viabilidad

Se implementó la **Fase 1 — Seguridad y viabilidad** del plan de análisis:

| # | Tarea | Estado |
|---|-------|--------|
| 1 | Sacar del índice `instance/taller.db`, `cookies.txt`, `server.log` + ampliar `.gitignore` | ✅ |
| 2 | CSRF global con Flask-WTF en todos los formularios POST | ✅ |
| 3 | Eliminar `SECRET_KEY` por defecto en producción + cargar `.env` | ✅ |
| 4 | Admin inicial sin contraseña fija (`admin123`) | ✅ |
| 5 | Crear las 3 plantillas que faltaban | ✅ |
| 6 | Corregir ruta de `backup.index` y endurecer restauración | ✅ |
| 7 | Validar `next` del login + rate limiting básico + logout POST | ✅ |
| 8 | Validar JSON, estados y precios de órdenes en el servidor | ✅ |
| 9 | Arreglar `fix-dates` para SQLAlchemy 2.x | ✅ |
| 10 | Arreglar fechas del dashboard, alertas y helper de meses | ✅ |
| 11 | Corregir exportaciones CSV (fechas, escaping, BOM) | ✅ |
| 12 | Arreglar colisión de auditoría entre tablas con el mismo ID | ✅ |
| 13 | Migración de auditoría idempotente | ✅ |
| 14 | Suite de tests con pytest | ✅ |

### 1.2. Fase 2 — Integridad y calidad

| # | Tarea | Estado |
|---|-------|--------|
| 1 | Servicio transaccional único de inventario con movimiento en todo cambio | ✅ |
| 2 | Máquina de estados para órdenes (transiciones, no solo lista blanca) | ✅ |
| 3 | `active_history` en columnas críticas + auditoría CREATE/UPDATE/DELETE | ✅ |
| 4 | Rate limiting persistente en SQLite (entre workers y reinicios) | ✅ |
| 5 | Total de gastos ya no se limita a los últimos 50 | ✅ |
| 6 | `Contrato.calcular_proxima_visita()` con meses de calendario y vencimiento | ✅ |
| 7 | Service Worker no cachea HTML autenticado y purga caché al cerrar sesión | ✅ |
| 8 | Validación de imágenes por contenido real (magic bytes) | ✅ |
| 9 | CSP, `Cache-Control: no-store` y `ProxyFix` opcional | ✅ |
| 10 | Tests de inventario, estados, rate limit, migraciones, auditoría y seguridad | ✅ |

**Resultado de los tests:** `41 passed`.

### 1.3. Fase 3 — Robustez

| # | Tarea | Estado |
|---|-------|--------|
| 1 | Eliminar código muerto (`app_original_backup.py`) y la ruta duplicada `auth.configuracion_taller` | ✅ |
| 2 | CI con lint (`ruff`) + tests en todas las ramas y PRs | ✅ |
| 3 | Logging estructurado (consola + archivo rotativo + una línea por petición) | ✅ |
| 4 | Servicio de respaldos reutilizable + CLI `backup-auto` con verificación y retención | ✅ |
| 5 | Restauración verificada con rollback automático si falla la integridad | ✅ |
| 6 | Migración de índices para dashboard y reportes | ✅ |
| 7 | CSP con nonce por petición; scripts inline sin `'unsafe-inline'` | ✅ |
| 8 | Refactor de handlers inline (`onclick/onsubmit/onchange/onload`) a listeners | ✅ |
| 9 | Tests de permisos por rol, respaldos, restauración y agregados del dashboard | ✅ |
| 10 | Constantes de frecuencias de contrato y validación de frecuencia | ✅ |
| 11 | Agregados del dashboard en SQL (sin N+1 ni sumas en Python) | ✅ |

**Resultado de los tests:** `63 passed`. `ruff check .` sin errores.

### 1.4. Fase 4 — Operación y monitoreo

| # | Tarea | Estado |
|---|-------|--------|
| 1 | **`/healthz`** público para monitoreo (200/503, sin datos sensibles) | ✅ |
| 2 | **`flask diagnostico`** (base, disco, respaldo; salida humana/JSON; exit 1 si falla) | ✅ |
| 3 | **`flask alertas`** (stock bajo, contratos por vencer, respaldo viejo; exit 1 si hay alertas) | ✅ |
| 4 | Servicio `services/health_service.py` reutilizable por web y CLI | ✅ |
| 5 | Excluir `/healthz` del log de peticiones para no inundar `logs/app.log` | ✅ |
| 6 | Unidades `systemd` (service + timer) para respaldo y alertas + alternativa cron | ✅ |
| 7 | Documentación operativa en `deploy/README.md` y README principal | ✅ |
| 8 | Tests de salud, diagnóstico y alertas | ✅ |

**Resultado de los tests:** `72 passed`. `ruff check .` sin errores.

> ✅ **Estado del repositorio:** Fase 1 en `148e6e6`, Fase 2 en `aff7a1e`, Fase 3 en `c1b6b96`/`961a546`/`31fbddb` y Fase 4 en `e274f11` (rama `fase-1-seguridad`, **publicada en GitHub**). Hashes posteriores a la purga del historial; ver §9.

### 1.5. Fase 5 — Experiencia de usuario y accesibilidad

| # | Tarea | Estado |
|---|-------|--------|
| 1 | Enlace «Saltar al contenido» y destino `#contenido-principal` | ✅ |
| 2 | Foco visible consistente para enlaces, botones y paginación | ✅ |
| 3 | `aria-current="page"` en la navegación activa (escritorio y móvil) | ✅ |
| 4 | Página de error unificada con y sin sesión, sin `javascript:` | ✅ |
| 5 | Botones de cerrar aviso con etiqueta accesible | ✅ |
| 6 | Botón de tema con `aria-pressed` y conservación del badge | ✅ |
| 7 | Tema inicial según `prefers-color-scheme` del sistema | ✅ |
| 8 | Errores/advertencias ya no se autocierran a los 5 s | ✅ |
| 9 | Estados vacíos con icono, explicación y acción en listados | ✅ |
| 10 | Login con `autocomplete`, sin autocapitalización y «Mostrar contraseña» | ✅ |
| 11 | `aria-expanded` y cierre con Escape en menús móviles | ✅ |
| 12 | Tests de accesibilidad y estados vacíos | ✅ |

**Resultado de los tests:** `76 passed`. `ruff check .` sin errores.

> ✅ **Estado del repositorio:** Fase 5 en `ba46c75`/`01733e0` (rama `fase-1-seguridad`, **publicada en GitHub**). Ver §9.

### 1.6. Fase 6 — Recuperación ante desastres

| # | Tarea | Estado |
|---|-------|--------|
| 1 | `restaurar_backup()` en el servicio: validar, respaldar, copiar y revertir | ✅ |
| 2 | Ruta web de restauración usa la misma lógica del servicio | ✅ |
| 3 | CLI `flask restaurar ARCHIVO [--si]` con confirmación y códigos de salida | ✅ |
| 4 | Respaldo de seguridad automático antes de sobrescribir | ✅ |
| 5 | Reversión automática si la base restaurada no supera la verificación | ✅ |
| 6 | Pruebas del servicio (restauración, archivo inválido y reversión) | ✅ |
| 7 | Prueba de la CLI y del guardarraíl para bases en memoria | ✅ |
| 8 | Documentación de recuperación en README y `deploy/README.md` | ✅ |

**Resultado de los tests:** `87 passed`. `ruff check .` sin errores.

Prueba manual del ciclo completo sobre `/tmp`: se creó un cliente, se respaldó,
se borró y se restauró; el cliente volvió y se generó un respaldo de seguridad.

> ✅ **Estado del repositorio:** Fase 6 en `567ced8` (rama `fase-1-seguridad`, **publicada en GitHub**). Ver §9.

### 1.7. Fotos de recepción y entrega (trabajo local incorporado)

Trabajo que estaba sin commitear de otra sesión, revisado y guardado en
`14b592c`:

| # | Tarea | Estado |
|---|-------|--------|
| 1 | Modelo `OrdenFoto` (`recepcion`/`entrega`) y migración `3c7e9a1b5d24` | ✅ |
| 2 | Servicio con validación por magic bytes, límites y nombres UUID | ✅ |
| 3 | Subida desde alta, edición y detalle; eliminación con su archivo | ✅ |
| 4 | Vista «Antes / Después» para preparar contenido de redes | ✅ |
| 5 | Vista previa antes de subir y galería en el detalle | ✅ |
| 6 | Tema oscuro sin destello inicial y toggle en pantallas sin sesión | ✅ |
| 7 | Migración de iconos Font Awesome a Bootstrap Icons | ✅ |
| 8 | Tests de fotos y actualización de la cabeza de migraciones | ✅ |


---

## 2. Cómo retomar desde otro PC

### 2.1. Obtener el código

La rama ya está publicada. Para clonar en otro PC:

```bash
git clone https://github.com/clgil/SGMegaPrintLab.git
cd SGMegaPrintLab
git checkout fase-1-seguridad
```

Si se copia la carpeta completa (USB/red), basta con entrar a `SGMegaPrintLab`.

### 2.2. Entorno Python

Requiere **Python 3.9+** (el código usa `tuple[...]`, `list[...]`, etc.).

```bash
python3 -m venv taller_impresoras/venv
source taller_impresoras/venv/bin/activate        # Linux/macOS
# taller_impresoras\venv\Scripts\activate         # Windows
pip install -r taller_impresoras/requirements.txt
pip install -r taller_impresoras/requirements-dev.txt
```

`requirements-dev.txt` añade `pytest`. `requirements.txt` ya incluye `Flask-WTF` y `python-dotenv`.

### 2.3. Configuración (.env)

```bash
cp .env.example .env
python -c "import secrets; print(secrets.token_hex(32))"   # copiar la salida
# editar .env y pegar la clave en SECRET_KEY
```

`.env` está en `.gitignore`; **nunca** se sube. En producción, la app **falla al arrancar** si `SECRET_KEY` es la de ejemplo.

Variables relevantes:

| Variable | Uso |
|---|---|
| `SECRET_KEY` | Sesiones y CSRF. Obligatoria en producción (≥ 32 caracteres). |
| `FLASK_ENV` | `development` / `production` / `testing`. |
| `DATABASE_URL` | Por defecto `sqlite:///taller.db` (relativa a `instance/`). |
| `FLASK_HOST` / `FLASK_PORT` | Solo para `python app.py`. Por defecto `127.0.0.1:5000`. |
| `ADMIN_PASSWORD` | Contraseña inicial del admin. Si se omite, se genera aleatoria. |
| `TRUST_PROXY` | `1` solo si hay Nginx/Caddy delante; activa `ProxyFix` para leer `X-Forwarded-*`. |

### 2.4. Preparar la base de datos

**Caso A — base nueva (recomendado en otro PC):**

```bash
cd taller_impresoras
flask --app app db upgrade
flask --app app init-db
```

`init-db` imprime **una sola vez** la contraseña aleatoria del usuario `admin` (o usa `ADMIN_PASSWORD`). Guárdala y cámbiala al entrar.

**Caso B — base legada** (ya tiene tablas pero **no** tiene `alembic_version`, p. ej. la `taller.db` antigua):

```bash
cd taller_impresoras
flask --app app db stamp 112a730df0d5
flask --app app db upgrade
flask --app app init-db
```

- `db stamp` marca la base como “ya está en la migración inicial”.
- `db upgrade` aplica las migraciones pendientes (`audit_log` y `login_intentos`).
- Las migraciones de `audit_log` y `login_intentos` son **idempotentes**: si la tabla ya existe, no fallan.
- Cabeza actual de Alembic: **`1d4c5757d9b5`**.

**Caso C — instancia existente que ya migró:** solo `flask --app app db upgrade`.

### 2.5. Ejecutar

```bash
cd taller_impresoras
flask --app app run --host 127.0.0.1 --port 5000
# o bien:
python app.py          # escucha 127.0.0.1 por defecto
```

Para exponerlo en la red local del taller: `FLASK_HOST=0.0.0.0 python app.py` (solo si es intencional).

### 2.6. Verificar

```bash
cd taller_impresoras
python -m pytest
# esperado: 41 passed
```

---

## 3. Inventario de cambios

### 3.1. Seguridad / configuración

- **`taller_impresoras/services/extensions.py`**
  - Añade `CSRFProtect` (`csrf`) y lo inicializa en `init_extensions()`.
  - Añade PRAGMAs de SQLite por conexión: `foreign_keys=ON`, `busy_timeout=5000`, `journal_mode=WAL` (con tolerancia a errores).
- **`taller_impresoras/config/__init__.py`**
  - Carga `.env` explícitamente (raíz del repo o `taller_impresoras/`).
  - `SECRET_KEY` desde entorno; `ProductionConfig.init_app()` aborta si es la clave de ejemplo o mide < 32.
  - Cookies `HttpOnly`, `SameSite=Lax`, `Secure` en producción.
  - `WTF_CSRF_TIME_LIMIT` de 8 h.
- **`taller_impresoras/app.py`**
  - Invoca `config_cls.init_app(app)` (validación de producción).
  - Cabeceras `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`.
  - Manejador de `CSRFError` con mensaje claro (400).
  - `init-db`: contraseña de admin aleatoria (o `ADMIN_PASSWORD`), ya no `admin123`.
  - `fix-dates`: usa `conn.execute()` (SQLAlchemy 2.x) y detecta tipos con `type(col['type']).__name__`.
  - `python app.py` escucha en `127.0.0.1` por defecto (`FLASK_HOST` para cambiarlo).
  - Dashboard de cliente: estados corregidos (`En reparacion`, `Recibido`, etc.).
- **`taller_impresoras/models.py`**
  - Instantáneas de auditoría indexadas por `(tabla, id)` (evita colisión entre `Orden#1` y `Pieza#1`).
  - Si el valor anterior no está en la historia (objeto expirado), se recupera la fila pre-flush desde la BD.
- **`taller_impresoras/migrations/versions/b7c31d92e4a1_...py`**
  - `upgrade()` idempotente: si `audit_log` ya existe, no vuelve a crearla.
  - `1d4c5757d9b5` (nueva): tabla `login_intentos` para el rate limiting persistente; también idempotente.

### 3.2. Rutas

- **`routes/auth.py`**
  - Login con mensaje genérico (no revela si el usuario existe/está activo).
  - Rate limiting básico en memoria: 5 fallos / 15 min por IP+usuario.
  - `next` solo acepta rutas internas (`/...`), bloquea `https://`, `//`, etc.
  - Registro: valida teléfono (antes validaba teléfono como email, lo que impedía registrarse).
  - `logout` ahora es **POST**.
- **`routes/ordenes.py`**
  - Lista blanca `ESTADOS_VALIDOS`.
  - Valida cliente, dispositivo (pertenece al cliente) y técnico.
  - JSON de piezas parseado con `try/except`; IDs/cantidades/precios convertidos y validados.
  - **El precio de piezas reales se toma de `Pieza.precio_venta` en el servidor** (se ignora el precio del formulario).
  - Cancelar una orden **devuelve el stock** y no vuelve a descontarlo.
  - Eliminar orden registra movimiento de devolución.
  - `generar_numero_orden` con reintento ante `IntegrityError`.
- **`routes/backup.py`**
  - Ruta de BD resuelta con `db.engine.url.database` (antes usaba una ruta incorrecta).
  - Copia/restauración con la **API de backup de SQLite** (`Connection.backup`).
  - Restauración: valida `integrity_check`, tablas esperadas, respaldo automático, cierra conexiones y reinicia el engine.
  - `eliminar` normaliza a `basename` y exige prefijo `taller_backup_`.
  - Nuevo `descargar_archivo/<nombre>`.
  - Logotipo: solo PNG/JPG/GIF/WebP (se quitó SVG por riesgo de XSS).
- **`routes/reportes.py`**
  - `_rango_desde_request()` valida fechas en exportaciones.
  - CSV con `csv.writer`, BOM UTF-8 y escape de fórmulas (`= + - @`).
  - PDFs de ingresos/piezas validan fechas antes de consultar.
- **`services/dashboard_service.py`**
  - Fechas personalizadas inválidas no producen 500 (fallback a “este mes”).
  - Alertas de mantenimiento comparan `date` con `date` (antes siempre vacías por `TypeError`).
- **`utils/helpers.py`**
  - Importa `timedelta` (antes `NameError`).

### 3.3. Plantillas y JS

- **27 formularios POST** recibieron `<input type="hidden" name="csrf_token" value="{{ csrf_token() }}">`.
- **`templates/base.html` / `base_backup.html`**
  - `<meta name="csrf-token">`.
  - Cerrar sesión ahora es un `<form method="POST">` (con token).
- **`static/js/utils.js`**
  - `getCsrfToken()` y `agregarCsrfAFormulario(form)`.
- **`static/js/inventario.js` / `ordenes.js`**
  - Los formularios creados dinámicamente añaden el token.
  - El `fetch` POST envía `X-CSRFToken`.
- **`static/js/app.js`**
  - El comando “Cerrar sesión” de la paleta ahora envía un POST con token.
- **Plantillas nuevas:**
  - `templates/inventario/categorias.html`
  - `templates/ordenes/estadisticas.html`
  - `templates/backup/listar.html`

### 3.4. Repositorio y pruebas

- **`.gitignore`**: ignora `venv/`, `.env`, `**/instance/*.db`, `backup/`, `logs/`, `uploads/*` (conserva `.gitkeep`), WAL/SHM.
- **`.env.example`**: actualizado (SECRET_KEY, FLASK_HOST/PORT, ADMIN_PASSWORD, TRUST_PROXY).
- **`taller_impresoras/requirements.txt`**: añade `Flask-WTF`, `python-dotenv`; elimina `bcrypt` (no se usaba).
- **`taller_impresoras/requirements-dev.txt`**: `pytest`.
- **`taller_impresoras/pytest.ini`**: configuración de tests.
- **`taller_impresoras/tests/`**: `conftest.py`, `test_smoke.py`, `test_orders.py`, `test_audit.py`, `test_inventory.py`, `test_state_machine.py`, `test_rate_limit.py`, `test_migrations.py`, `test_security.py`, `test_contracts.py`, `test_reports.py`.
- **`README.md` / `SECURITY.md`**: corregidas afirmaciones falsas (bcrypt, Python 3.8, CSRF, cookies Secure).
- Archivos sensibles **quitados del índice** (siguen en disco): `taller_impresoras/instance/taller.db`, `cookies.txt`, `server.log`.

### 3.5. Fase 2 — nuevos módulos

- **`services/inventario_service.py`** (nuevo)
  - `registrar_entrada()`, `registrar_salida()`, `ajustar_cantidad()`: únicas vías para tocar stock; toda diferencia genera `MovimientoInventario`.
  - `devolver_piezas_orden()` / `consumir_piezas_orden()`: devolución y descuento atómicos; agrupa líneas repetidas y valida stock real.
  - `preparar_eliminacion_orden()`: devuelve piezas, conserva movimientos desvinculados, borra notas y desvincula reingresos (evita errores de FK con `foreign_keys=ON`).
  - `routes/inventario.py` ahora registra movimiento al editar la cantidad a mano (antes era una vía para descuadrar el inventario) y valida números.
- **`services/orden_estado_service.py`** (nuevo)
  - Tabla de transiciones permitidas; `Recibido -> Entregado` se rechaza, pero se admiten saltos razonables y retrocesos legítimos.
  - El formulario solo muestra los estados permitidos y el servidor vuelve a validar.
  - Una orden `Cancelado` deja `costo_total = 0`.
- **`services/rate_limit_service.py`** (nuevo)
  - 5 fallos / 15 minutos por IP+usuario, persistidos en `login_intentos` (consistente entre workers).
  - Degrada a memoria si la tabla no existe (base sin migrar).
  - CLI: `flask purge-login-intentos --dias 2`.
- **`utils/uploads.py`** (nuevo)
  - Valida imágenes por firma binaria (PNG/JPEG/GIF/WebP); rechaza HTML/SVG disfrazado.
- **`models.py`**
  - `IntentoLogin` y migración `1d4c5757d9b5`.
  - `active_history=True` (vía `column_property`) en stock, precios, estado, costo y rol/activo.
  - `notas` de la orden con `cascade='all, delete-orphan'`.
  - `Contrato.calcular_proxima_visita()` usa meses de calendario y respeta `activo`/`fecha_fin`.
- **`app.py`**
  - CSP, `Cache-Control: no-store, private` en HTML y `ProxyFix` opcional (`TRUST_PROXY=1`).
- **`static/sw.js`**
  - VERSION `v1.1.0`; no cachea respuestas `no-store/private`; purga caché dinámica al volver a `/login` y por mensaje `CLEAR_DYNAMIC_CACHE`.
  - Chart.js se sirve localmente (`static/js/chart.umd.min.js`) para funcionar sin CDN y cumplir la CSP.

### 3.6. Fase 3 — nuevos módulos y cambios

- **`app_original_backup.py`** eliminado (código muerto e inseguro).
- **`routes/auth.py`**: eliminada la ruta duplicada `configuracion_taller`; la navegación apunta a `backup.configuracion` (versión que valida imágenes).
- **`utils/logging_config.py`** (nuevo)
  - Consola + `RotatingFileHandler` en `logs/app.log` (5 MB × 5).
  - Una línea por petición: método, ruta, estado, duración, usuario e IP.
  - Excluye estáticos; no registra cuerpos ni contraseñas. En tests no escribe archivo.
  - Configurable con `LOG_LEVEL`, `LOG_TO_FILE` y `LOG_FILE`.
- **`services/backup_service.py`** (nuevo)
  - `crear_backup()`, `validar_sqlite()`, `listar_backups()` y `purgar_backups()`.
  - Copia con `sqlite3.Connection.backup`, verifica `PRAGMA integrity_check` y tablas mínimas.
  - Si la verificación falla, elimina la copia defectuosa.
- **`routes/backup.py`**
  - Usa el servicio; la restauración valida antes y después, y si la verificación posterior falla recupera automáticamente el respaldo previo.
  - Archivos temporales con nombre único (`uuid4`) y limpieza garantizada.
- **CLI `flask backup-auto`**
  - Crea un respaldo verificado en `backup/` y rota los automáticos (`--retener`, por defecto 30).
  - No toca los respaldos manuales.
- **`models.py`**
  - `index=True` en fechas/estados/FKs usados por dashboard y reportes (migración `68a53bb1b75d`).
  - `FRECUENCIAS_CONTRATO` como única fuente de verdad.
  - `calcular_proxima_visita()` devuelve `None` ante frecuencia desconocida y no programa visitas posteriores a `fecha_fin`.
- **CSP con nonce**
  - `g.csp_nonce` se genera en `before_request` y se expone a plantillas con un context processor.
  - `script-src 'self' 'nonce-…'`; se mantiene `style-src 'self' 'unsafe-inline'` (los estilos inline tienen menor riesgo XSS).
  - Todos los `<script>` inline llevan `nonce="{{ csp_nonce }}"`.
  - Los handlers `on*=` pasaron a listeners en JS o a atributos declarativos (`data-confirm`, `data-print`, `data-eliminar-pieza`).
- **`services/dashboard_service.py`**
  - `ingresos_brutos`, `inversion_piezas`, `valor_inventario`, `gastos` y la ganancia anual se agregan en SQL.
  - Se elimina el recorrido N+1 de órdenes/piezas en Python.
- **CI**
  - `.github/workflows/python-app.yml` instala `requirements-dev.txt`, ejecuta `ruff check .` y `pytest` en Python 3.10/3.11 para cualquier rama y PR.
  - `ruff.toml` limita las reglas a `E9` y `F` (errores reales, sin imponer estilo).

### 3.7. Fase 4 — operación y monitoreo

- **`services/health_service.py`** (nuevo)
  - `estado_salud()`: base de datos (`SELECT 1`), espacio libre del sistema de
    archivos y antigüedad del último respaldo.
  - La base y el disco son críticos; el respaldo es una advertencia.
  - `alertas_operativas()`: stock bajo, contratos con visita en los próximos
    30 días y respaldo vencido.
  - `hay_alertas()`: helper para el código de salida de la CLI.
- **`GET /healthz`**
  - Público (sin login) para monitores locales; no expone rutas ni usuarios.
  - `200` si base/disco están bien; `503` si hay fallo crítico.
  - Excluido del log de peticiones para evitar ruido.
- **CLI**
  - `flask diagnostico [--json]`: imprime checks; exit 1 si hay fallo crítico.
  - `flask alertas [--dias-contrato N] [--json]`: imprime alertas; exit 1 si
    hay alguna (útil en cron).
- **`deploy/`** (nuevo)
  - `sgmegaprintlab-backup.service` + `.timer`: respaldo diario verificado.
  - `sgmegaprintlab-alertas.service` + `.timer`: alertas diarias.
  - `deploy/README.md`: instalación con systemd y alternativa cron.
  - Rutas y usuario son placeholders (`/opt/SGMegaPrintLab`, `sgmega`).

### 3.8. Fase 5 — experiencia de usuario y accesibilidad

- **`templates/base.html`**
  - Enlace `.skip-link` como primer elemento enfocable.
  - `<main id="contenido-principal" tabindex="-1">` (también en la vista sin
    sesión) para que el salto mueva el foco real.
  - Botón de tema con `aria-pressed`, `aria-label` y `title` correctos; el
    icono se cambia sin destruir el badge de notificaciones.
  - Buscador con `aria-label`; botones de cerrar aviso con etiqueta.
  - Menús móviles con `aria-expanded` y cierre con `Escape`.
- **`templates/error.html`**
  - Una sola tarjeta reutilizada en `content` y `content_no_auth`: antes un
    usuario autenticado veía una página en blanco al recibir un 404/500.
  - Código y título dinámicos (`400`, `404`, `500`).
  - «Volver Atrás» usa `data-history-back` y un listener; se elimina
    `javascript:history.back()` (bloqueado por la CSP).
- **`static/js/app.js`**
  - Tema inicial según `prefers-color-scheme`; la preferencia solo se guarda
    cuando el usuario la cambia.
  - `aria-current="page"` se aplica al enlace activo.
  - Avisos `danger`/`warning` no se autocierran; el resto sí a los 5 s.
  - Mostrar/ocultar contraseña y Escape para menús flotantes.
- **`static/css/custom.css`**
  - `.skip-link` visible al enfocar y anillo `:focus-visible` global.
  - El destino del salto no muestra un outline innecesario.
- **Estados vacíos**
  - Macro `empty_state()` en `macros.html`.
  - Órdenes, clientes, dispositivos e inventario muestran icono, explicación
    y botón de acción (en inventario solo para administradores).
- **`templates/login.html`**
  - `autocomplete="username"` / `current-password`,
    `autocapitalize="none"`, `spellcheck="false"` y casilla para mostrar la
    contraseña.

### 3.9. Fase 6 — recuperación ante desastres

- **`services/backup_service.py`**
  - `restaurar_backup(db_path, archivo, backup_dir, desconectar=None)`:
    valida el archivo, crea un respaldo automático de la base actual, copia,
    verifica y revierte al respaldo si la verificación falla.
  - `desconectar` permite cerrar las conexiones del ORM antes y después de
    cada copia sin acoplar el servicio a Flask.
- **`routes/backup.py`**
  - La restauración web dejó de duplicar los pasos y usa `restaurar_backup()`.
- **CLI**
  - `flask restaurar ARCHIVO [--si]`: restaura desde consola aunque la web no
    esté disponible. Sin `--si` pide confirmación; en scripts se usa `--si`.
  - Rechaza bases `:memory:` y archivos que no sean SQLite válidos.
  - Muestra el respaldo de seguridad generado y recuerda reiniciar la app.
- **Pruebas**
  - Restauración real sobre archivos temporales.
  - Archivo inválido rechazado sin tocar la base activa.
  - Reversión simulada cuando la verificación falla.
  - Guardarraíl de la CLI para bases en memoria.
- **Documentación**
  - README: restauración desde terminal y comando en la tabla.
  - `deploy/README.md`: recuperación desde consola con la app detenida.

### 3.10. Fotos de recepción y entrega

- **`models.py`**
  - `OrdenFoto`: `tipo` (`recepcion`/`entrega`), ruta relativa, descripción,
    fecha y usuario. Relación con `Orden` en cascada.
  - `Orden.fotos_recepcion` / `Orden.fotos_entrega` para las plantillas.
- **`services/fotos_service.py`**
  - Valida contenido real con `utils.uploads.validar_imagen` (magic bytes).
  - Nombres UUID y extensión canónica; máximo 10 por subida, 30 por tipo y
    8 MB por foto.
  - Rutas resueltas dentro de la carpeta de subidas (sin escapes).
  - No deja archivos ni carpetas vacías si no se guardó ninguna foto.
- **`routes/ordenes.py`**
  - Subida en alta y edición sin bloquear la operación principal; los errores
    se muestran por flash.
  - `POST /ordenes/<id>/fotos` y `POST /ordenes/fotos/<id>/eliminar`.
  - `GET /ordenes/<id>/presentacion`: vista limpia «antes / después».
  - Al eliminar la orden se borran también sus archivos.
- **Migración `3c7e9a1b5d24`**
  - Crea `orden_fotos` e índice `ix_orden_fotos_orden_id`; es idempotente y
    sucede a `68a53bb1b75d`. Nueva cabeza de Alembic.
- **Interfaz**
  - Vista previa local antes de subir, galería y etiquetas por tipo.
  - Estilos de presentación y de modo oscuro en `custom.css`.
  - Tema aplicado antes del primer pintado (sin destello) y toggle también
    en login/registro.
- **Privacidad**
  - Los archivos viven en `static/uploads/` (ignorado por Git) y se sirven
    como estáticos. Los nombres son UUID, pero cualquier persona con la URL
    exacta puede verlos: no usar esta carpeta para material sensible.

---

## 4. Verificación realizada

Smoke test con base en memoria (`create_app('testing')`):

| Prueba | Resultado |
|---|---|
| Login y dashboard | 200 |
| `/inventario/categorias`, `/ordenes/estadisticas`, `/backup/listar` | 200 |
| Dashboard con fecha inválida | 200 (antes 500) |
| CSV sin fechas | 302 a formulario (antes 500) |
| Estado `HACKEADO` | Rechazado, se conserva `Recibido` |
| Precio manipulado en el POST | Se ignora; total = 2 × precio de catálogo |
| Cancelar orden con piezas | Stock vuelve a 10, total 0, sin piezas |
| JSON malformado | 302 con mensaje (antes 500) |
| `id` de pieza como string | Aceptado y convertido |
| Dos tablas con id=1 en el mismo commit | Ambas auditorías con `old_values` |
| Login con `next=https://evil.example/` | Redirige a `/` |
| POST sin token CSRF | 400 |
| `flask fix-dates --dry-run` | exit 0 |
| `flask db upgrade` en base nueva | OK (`112a…` → `b7c3…` → `1d4c…`) |
| `db stamp 112a… && db upgrade` en base legada | OK, idempotente |
| Editar cantidad de pieza a mano | Genera movimiento de ajuste (10 → 7 deja salida de 3) |
| Eliminar orden con piezas y movimientos | Stock devuelto; sin errores de FK; movimientos conservados sin `orden_id` |
| Transición `Recibido -> Entregado` | Rechazada; la orden sigue en `Recibido` |
| Transición `Recibido -> En reparacion` | Permitida (salto razonable) |
| 5 fallos de login seguidos | El 6.º intento (incluso correcto) devuelve 429 |
| `flask db check` tras migrar | “No new upgrade operations detected.” |
| Subida de HTML renombrado a `.png` | Rechazada por contenido |
| HTML autenticado | `Cache-Control: no-store, private` + CSP |
| `static/sw.js` | No cachea HTML con `no-store`; limpia caché al volver a `/login` |
| `flask backup-auto` | Crea copia verificada y aplica retención |
| `flask db check` tras migración de índices | “No new upgrade operations detected.” |
| `ruff check .` | Sin errores (E9/F) |
| CSP en dashboard/login | `script-src 'self' 'nonce-…'`, sin `'unsafe-inline'` |
| Permisos por rol | Anónimo → login; cliente/proveedor → dashboard; técnico → inventario sí, usuarios no; admin → todo |
| Restauración con archivo no SQLite | Rechazada, sin tocar la base activa |
| Agregados del dashboard | `valor_inventario`, `inversion_piezas` y `ganancia_neta` correctos en SQL |
| `GET /healthz` | 200 `status=ok`; público y sin datos sensibles |
| `/healthz` sin `backup/` | Sigue OK (el disco se mide en la raíz de la app) |
| `flask diagnostico` | Exit 0 y “Estado: OK” con base/disco correctos |
| `flask alertas` sin pendientes | Exit 0 y “Sin alertas operativas” |
| `flask alertas` con stock bajo/contrato | Exit 1 y detalle de cada alerta |
| `flask alertas` con respaldo viejo | Exit 1 y aviso de respaldo |
| Login y páginas internas | Enlace «Saltar al contenido» y foco visible |
| 404 con y sin sesión | Tarjeta de error visible (antes vacía con sesión) |
| Página de error | Sin `javascript:`; «Volver Atrás» usa listener |
| Listados vacíos | Icono, explicación y botón de acción |
| Navegación | `aria-current="page"` en el enlace activo |
| Restauración web | Usa `restaurar_backup()`; respaldo previo y verificación |
| `flask restaurar` | Restaura un `.db` válido y crea respaldo de seguridad |
| `flask restaurar` archivo inválido | Exit 1, mensaje claro y base intacta |
| `flask restaurar` sin `--si` | Pide confirmación interactiva |
| Reversión simulada | La base vuelve al estado anterior y se informa el error |
| Subir foto PNG válida | 302, registro `OrdenFoto` y archivo guardado |
| Archivo que no es imagen | Rechazado; no crea registro ni carpeta |
| Tipo de foto inválido | Rechazado sin tocar la orden |
| Eliminar foto / orden | Se borran registro y archivo |
| Vista «Antes / Después» | 200 con ambas secciones y sin nombres reales |
| Migración de fotos | Cabeza `3c7e9a1b5d24`; `db check` sin pendientes |

---

## 5. Decisiones y notas importantes

### 5.1. CSRF

- `CSRFProtect` protege **todos** los métodos no seguros (POST/PUT/PATCH/DELETE).
- Los tests usan `TestingConfig` con `WTF_CSRF_ENABLED = False`; el test `test_csrf_activo_rechaza_post_sin_token` lo activa temporalmente.
- Si añades un formulario POST nuevo, **debes** incluir el input `csrf_token` o el POST devolverá 400.
- Para `fetch`, envía `headers: {'X-CSRFToken': getCsrfToken()}`.

### 5.2. Logout

- Es **POST** con token. No volver a usar `<a href="/logout">`.
- En plantillas usa el `<form method="POST" action="{{ url_for('auth.logout') }}">` que ya está en `base.html`.

### 5.3. Contraseña del admin

- `init-db` ya no usa `admin123`.
- Si `ADMIN_PASSWORD` está vacío, genera una aleatoria y la imprime **una sola vez**.
- El login avisa si detecta que `admin` todavía tiene `admin123` (bases antiguas).

### 5.4. Restauración de respaldos

- Usa la API de backup de SQLite y valida integridad/tablas antes y después.
- Antes de restaurar crea un respaldo automático verificado; si la base restaurada no pasa la verificación, **revierte** al respaldo previo.
- Tras restaurar, **reinicia la aplicación** (Gunicorn/systemd) para descartar conexiones cacheadas.
- El límite global de subida es 32 MB (`MAX_CONTENT_LENGTH`); si la BD crece, súbelo.
- Programación sugerida (cron): `flask --app app backup-auto --retener 30`.

### 5.5. SQLite

- Se activan `foreign_keys` y `busy_timeout` por conexión, y `WAL` cuando el sistema lo permite.
- Con varios workers de Gunicorn sobre SQLite siguen siendo posibles los bloqueos; para uso multiusuario serio, considerar PostgreSQL (Fase 3).

### 5.6. Auditoría

- La clave de instantáneas es `(tabla, id)`.
- Si el objeto estaba expirado, se consulta la fila pre-flush para recuperar el valor anterior.
- `audit_log` se sigue auto-creando si falta (compatibilidad con bases legadas), pero la migración ahora es idempotente.
- Retención: `flask purge-audit-log --dias 365`.

### 5.8. Inventario transaccional

- Ninguna ruta debe hacer `pieza.cantidad += ...` directamente: usa
  `services/inventario_service.py`.
- Editar la cantidad desde el formulario de inventario registra un movimiento
  de ajuste con la diferencia. Así el historial explica siempre el stock.
- Al cancelar o eliminar una orden, las piezas se devuelven con movimiento y
  la orden cancelada queda con total 0.

### 5.9. Máquina de estados

- Las transiciones están en `services/orden_estado_service.py`.
- Se permite mantener el estado (para editar otros campos) y algunos
  retrocesos del taller (`En reparacion <-> Esperando piezas`,
  `Listo para entregar -> En reparacion`).
- `Entregado` y `Cancelado` son terminales. Si un flujo real necesita
  reabrirlos, se debe crear una orden de reingreso, no reescribir el estado.

### 5.10. Rate limiting

- Tabla `login_intentos`; 5 fallos en 15 minutos por `IP|usuario`.
- La IP se toma de `X-Forwarded-For` solo si `TRUST_PROXY=1` (con `ProxyFix`);
  sin proxy se usa `remote_addr` (no falsificable por cabecera).
- Purga: `flask purge-login-intentos --dias 2` (también se hace limpieza
  ligera en cada fallo).

### 5.11. Cabeceras, CSP con nonce y Service Worker

- HTML privado: `Cache-Control: no-store, private`; los estáticos mantienen su
  caché.
- CSP: `script-src 'self' 'nonce-…'` (ya **sin** `'unsafe-inline'` para
  scripts). Los estilos inline siguen permitidos con `'unsafe-inline'`.
- Cada `<script>` inline debe llevar `nonce="{{ csp_nonce }}"`. Si añades uno
  nuevo sin nonce, el navegador lo bloqueará.
- No usar atributos `onclick`, `onsubmit`, `onchange` ni `onload`: usa
  listeners en JS o los atributos declarativos `data-confirm` / `data-print`.
- Chart.js se descargó a `static/js/chart.umd.min.js`; no se depende de CDN.
- El SW no cachea respuestas `no-store/private` y purga la caché dinámica al
  volver a `/login` o al enviar el formulario de logout.

### 5.12. Proxy inverso

- Si hay Nginx/Caddy delante: `TRUST_PROXY=1` en `.env`.
- Sin proxy, déjalo vacío para no aceptar `X-Forwarded-For` falsos.

### 5.13. Entorno de tests

- `TestingConfig` usa `sqlite:///:memory:` y `WTF_CSRF_ENABLED=False`.
- `app.py` crea una app a nivel de módulo (`app = create_app()`); en tests se ignora y se crea otra con `create_app('testing')`.
- Si en tu PC `.env` tiene `FLASK_ENV=production`, **el import de `app` fallará** si `SECRET_KEY` no es válida. Es intencional. Para tests, exporta `FLASK_ENV=development` o no tengas `.env` en producción.

### 5.14. Logging

- Formato: `fecha nivel [logger] mensaje`, en consola y `logs/app.log`.
- Rotación automática (5 MB × 5); `logs/` está ignorado por Git.
- Variables: `LOG_LEVEL` (defecto `INFO`), `LOG_TO_FILE` (`1`/`0`) y `LOG_FILE`.
- En tests (`TESTING=True`) no se escribe archivo ni se duplican handlers.
- Login correcto/fallido y bloqueos por rate limit quedan registrados.

### 5.15. Respaldos y CLI

- Toda copia se hace con `services/backup_service.py`; no dupliques lógica.
- `flask backup-auto --retener N [--directorio RUTA]` crea un respaldo
  `taller_auto_backup_*.db` verificado y rota solo los automáticos.
- Los respaldos manuales (`taller_backup_*.db`) se gestionan desde la interfaz.
- `validar_sqlite()` exige integridad OK y las tablas `usuarios`, `clientes`,
  `ordenes` y `configuracion`.

### 5.16. CI y lint

- El workflow se ejecuta en `push` (cualquier rama) y en `pull_request`.
- Pasos: instalar `requirements-dev.txt`, `ruff check .` y `pytest`.
- `ruff.toml` solo activa `E9` y `F`; ignora `F811` por imports locales
  intencionales. Las migraciones y estáticos están excluidos.

### 5.17. Índices y rendimiento

- Migración `68a53bb1b75d` crea índices en `ordenes` (estado, fechas, FKs),
  `gastos.fecha`, `movimientos_inventario` y `orden_piezas`.
- El dashboard usa `SUM`/`JOIN` en SQL; evita cargar órdenes y piezas en
  memoria. Si añades métricas, agrega en SQL y añade el índice necesario.

### 5.18. Salud y alertas

- `/healthz` es intencionalmente público y mínimo: sirve para un monitor
  local o un proxy. No muestra rutas, usuarios ni la versión de la app.
- Un respaldo ausente o viejo **no** devuelve 503; se considera advertencia
  para no tumbar el servicio. La CLI `alertas` sí sale con código 1.
- Los umbrales están en `services/health_service.py`:
  `UMBRAL_DISCO_MB`, `DIAS_RESPALDO_ACEPTABLE` y `DIAS_AVISO_CONTRATO`.
- `flask alertas` es ideal para cron: cualquier alerta produce exit 1.

### 5.19. Programación de tareas

- Usa los timers de `deploy/` o el ejemplo de cron de `deploy/README.md`.
- Ajusta rutas y usuario antes de copiarlos a `/etc/systemd/system/`.
- El respaldo diario usa `backup-auto --retener 30` y no toca los respaldos
  manuales.
- Verifica con `systemctl list-timers 'sgmegaprintlab-*'` y `journalctl`.

### 5.20. Accesibilidad y experiencia

- No se rediseñó la interfaz: se mantuvieron Bootstrap, la paleta y los
  componentes existentes. Los cambios son de semántica, foco y mensajes.
- El enlace de salto y los estados vacíos usan componentes ya presentes
  (`.skip-link`, `.empty-state`, `empty_state()`), sin CSS nuevo duplicado.
- El tema inicial sigue `prefers-color-scheme` y solo se persiste cuando el
  usuario pulsa el botón; así no se «congela» la preferencia del sistema.
- Los avisos críticos (`danger`/`warning`) permanecen hasta que se cierran;
  los informativos se autocierran a los 5 s.
- El foco visible usa el color primario; sobre fondos oscuros mantiene el
  contraste porque el primario ya se usa para enlaces y botones.
- `prefers-reduced-motion` sigue desactivando animaciones (sin cambios).

### 5.21. Restauración y continuidad

- Toda restauración crea antes un `taller_auto_backup_*.db`; ese archivo es la
  red de seguridad si la copia elegida estaba corrupta o incompleta.
- La verificación posterior usa las mismas reglas que el respaldo
  (`PRAGMA integrity_check` + tablas mínimas). Si falla, se revierte sola.
- La ruta web y la CLI comparten `restaurar_backup()`: no hay dos
  implementaciones que puedan divergir.
- La CLI se niega a operar con bases `:memory:` y exige un archivo real.
- Tras restaurar hay que **reiniciar la aplicación** para descartar
  conexiones en caché; la CLI lo recuerda al terminar.
- Recomendación operativa: detener el servicio antes de restaurar en
  producción y volver a iniciarlo después.

---

## 6. Qué queda pendiente

### Fase 2 — completada ✅

Todo lo previsto se implementó. Ver §1.2 y §3.5.

### Fase 3 — completada ✅

Todo lo previsto se implementó. Ver §1.3 y §3.6.

### Fase 4 — completada ✅

Todo lo previsto se implementó. Ver §1.4 y §3.7. Queda como decisión futura:

- [ ] Evaluar PostgreSQL para concurrencia real entre workers (no se migró;
      SQLite sigue siendo válido para un taller pequeño).
- [ ] Mover también los estilos inline a archivos y quitar `'unsafe-inline'`
      de `style-src` (los scripts ya usan nonce).
- [ ] Alertas externas (correo/Telegram): hoy `flask alertas` deja el aviso en
      la salida/journal y el dashboard; conectar un canal externo si se desea.
- [ ] Instalar los timers de `deploy/` en el servidor real y probar una
      restauración sobre una copia de producción.

### Fase 5 — completada ✅

Todo lo previsto se implementó. Ver §1.5 y §3.8. Queda como decisión futura:

- [ ] Auditoría formal de contraste (WCAG AA) con herramienta externa.
- [ ] Revisar lectores de pantalla en móvil (TalkBack/VoiceOver) en un
      dispositivo real.
- [ ] Añadir `<caption>` a las tablas de reportes si se usan como documento
      independiente.
- [ ] Evaluar una vista compacta de las tablas en móvil (tarjetas) para
      pantallas muy estrechas.

### Fase 6 — completada ✅

Todo lo previsto se implementó. Ver §1.6 y §3.9. Queda como decisión futura:

- [ ] Probar la restauración desde la CLI sobre una copia real de producción.
- [ ] Añadir una opción `--directorio` a `flask restaurar` si se usan varias
      ubicaciones de respaldo.
- [ ] Programar una verificación periódica de los respaldos existentes
      (`validar_sqlite`) dentro de `flask diagnostico`.

### Deuda inmediata heredada

- [x] **Purgar el historial de Git y recrear el remoto** (14/12/2026). Ver §9.1.
- [ ] **Rotar `SECRET_KEY` y todas las contraseñas** que hayan estado en `instance/taller.db`, `cookies.txt`, `server.log` o commits antiguos. La historia ya no está en GitHub, pero pudo ser clonada mientras el repositorio fue público.
- [ ] Revisar los cambios locales preexistentes en `static/css/bootstrap.min.css` y `static/js/bootstrap.bundle.min.js` antes de commitear (ya venían modificados; se incluyeron en el commit de Fase 1).

---

## 7. Cómo continuar con OpenCode en el otro PC

Prompt sugerido al abrir OpenCode en la carpeta del proyecto:

> “Estoy continuando SGMegaPrintLab en la rama `fase-1-seguridad`. Lee `CONTINUACION.md` y `README.md`. Las Fases 1 a 6 ya están aplicadas, los 87 tests pasan y el remoto fue recreado limpio. Quiero seguir con la deuda pendiente (rotación de secretos, estilos inline sin `'unsafe-inline'`, alertas externas) o con una nueva fase que yo indique. No rompas CSRF, la máquina de estados, la CSP con nonce, `/healthz`, la accesibilidad, la restauración con reversión ni el flujo de migraciones.”

Comandos rápidos:

```bash
cd taller_impresoras
python -m pytest                 # 87 passed
ruff check .                     # lint (E9/F)
flask --app app db current       # ver revisión Alembic (cabeza: 3c7e9a1b5d24)
flask --app app db upgrade       # aplicar pendientes
flask --app app db check         # comprobar que no faltan migraciones
flask --app app diagnostico      # salud: base, disco y respaldo
flask --app app alertas          # stock bajo / contratos / respaldo
flask --app app backup-auto --retener 30
flask --app app restaurar backup/taller_auto_backup_XXX.db --si  # recuperación
flask --app app fix-dates --dry-run
flask --app app purge-login-intentos --dias 2
```

---

## 8. Mapa rápido de archivos clave

| Archivo | Rol |
|---|---|
| `taller_impresoras/app.py` | Factory, dashboard, CSP con nonce, logging y CLI (`init-db`, `fix-dates`, `purge-audit-log`, `purge-login-intentos`, `backup-auto`). |
| `taller_impresoras/config/__init__.py` | Configuración, `SECRET_KEY`, `TRUST_PROXY`, `LOG_*`. |
| `taller_impresoras/services/extensions.py` | `db`, `login_manager`, `migrate`, `csrf`, PRAGMAs SQLite. |
| `taller_impresoras/services/inventario_service.py` | Única vía para mutar stock + movimientos. |
| `taller_impresoras/services/orden_estado_service.py` | Máquina de estados de órdenes. |
| `taller_impresoras/services/rate_limit_service.py` | Límite de login persistente. |
| `taller_impresoras/services/backup_service.py` | Copia/verificación/rotación de respaldos SQLite. |
| `taller_impresoras/services/health_service.py` | Salud (`/healthz`, `diagnostico`) y alertas (`alertas`). |
| `taller_impresoras/utils/logging_config.py` | Logging a consola/archivo y traza por petición. |
| `taller_impresoras/utils/uploads.py` | Validación de imágenes por contenido. |
| `taller_impresoras/models.py` | Modelos + hooks de auditoría + `IntentoLogin` + índices. |
| `taller_impresoras/ruff.toml` | Reglas de lint (E9/F). |
| `.github/workflows/python-app.yml` | CI: lint + tests en todas las ramas/PRs. |
| `deploy/` | Servicio Gunicorn, Nginx y timers/cron de respaldos y alertas. Guía en `deploy/README.md`. |
| `README.md` | Guía vigente de instalación local y despliegue en hosting/VPS. |
| `taller_impresoras/routes/auth.py` | Login, registro, logout, cambio de contraseña. |
| `taller_impresoras/routes/ordenes.py` | Núcleo de órdenes, stock y validación. |
| `taller_impresoras/routes/inventario.py` | Inventario; usa el servicio transaccional. |
| `taller_impresoras/routes/backup.py` | Respaldo/restauración segura y logotipo validado. |
| `taller_impresoras/routes/reportes.py` | Reportes y exportaciones CSV/PDF. |
| `taller_impresoras/services/dashboard_service.py` | Métricas y alertas. |
| `taller_impresoras/static/sw.js` | Service Worker; no cachea HTML privado. |
| `taller_impresoras/templates/base.html` | Layout, meta CSRF, logout POST. |
| `taller_impresoras/tests/` | Suite pytest (87 tests). |

---

## 9. Commit y publicación

Las seis fases y el trabajo de fotos están commiteados y publicados en el
repositorio recreado de GitHub:
`https://github.com/clgil/SGMegaPrintLab`. La rama de trabajo es
`fase-1-seguridad`; `main` es la rama por defecto.

| Commit | Contenido |
|---|---|
| `148e6e6` | Fase 1: CSRF, `SECRET_KEY`, plantillas, validación y respaldos |
| `aff7a1e` | Fase 2: inventario, estados, rate limiting, auditoría, CSP y PWA |
| `c1b6b96` | Fase 3: limpieza, CI+ruff, logging, respaldos/CLI, índices, CSP con nonce y tests de permisos |
| `e274f11` | Fase 4: `/healthz`, `diagnostico`, `alertas`, systemd/cron y tests |
| `ba46c75` | Fase 5: accesibilidad, salto al contenido, foco, `aria-current`, errores y estados vacíos |
| `01733e0` | Fase 5: nombres de navegación y paginación accesible |
| `567ced8` | Fase 6: restauración desde CLI con respaldo previo y reversión automática |
| `14b592c` | Fotos de órdenes, vista antes/después, tema oscuro e iconos Bootstrap |

### 9.1. Purga del historial y recreación del remoto (14/12/2026)

Se reescribió toda la historia local con `git filter-repo --invert-paths` para
eliminar:

- `taller_impresoras/instance/taller.db`
- `taller_impresoras/cookies.txt`
- `taller_impresoras/server.log`

La primera actualización del remoto (forzar las 52 ramas locales y borrar las
49 ramas que solo existían en GitHub) dejó un residuo: GitHub conservaba
**154 refs de pull request** (`refs/pull/*`), 141 de ellas con `cookies.txt`, y
los commits antiguos seguían respondiendo `200` en la API. Esas referencias no
se pueden eliminar de forma fiable con `git push`.

Solución final: **recrear el repositorio**.

- Se creó `SGMegaPrintLab-clean`, se subieron las 52 ramas limpias y se fijó
  `main` como rama por defecto.
- Se verificó con un clon limpio: 52 ramas, 0 refs de PR y ninguna ruta
  sensible.
- Se eliminó el repositorio antiguo y se renombró el nuevo a
  `SGMegaPrintLab` (misma URL).
- Fecha de creación del repositorio final: `2026-12-14T16:06:54Z`.
- Los commits antiguos ya no existen: la API responde `422` para `2e05fac` y
  `68a5378`.
- Se perdieron los 154 PRs cerrados/merged y sus comentarios. No había issues,
  releases, forks ni estrellas. La descripción y las opciones de issues, wiki y
  proyectos se conservaron.

Copias de seguridad (fuera del repositorio):

- `SGMegaPrintLab-pre-purga-20261214-094117.bundle` (historia local previa).
- `SGMegaPrintLab-git-pre-purga-20261214-094117.tar.gz` (copia de `.git`).
- `SGMegaPrintLab-remoto-pre-borrado-20261214.bundle` (255 refs: 100 ramas y
  154 PRs del remoto antiguo).
- `SGMegaPrintLab-remoto-pre-borrado-20261214.git` (espejo completo).
- `repo-metadatos-20261214/` con `repo.json`, `pulls.json` (154 PRs) e
  `issues.json`.

Publicación normal (ya no hace falta `--force`):

```bash
cd SGMegaPrintLab
git push origin fase-1-seguridad
```

> **Rotar `SECRET_KEY` y todas las contraseñas** que hayan estado en
> `instance/taller.db`, `cookies.txt`, `server.log` o commits antiguos. La
> historia ya no está en GitHub, pero pudo ser clonada o cacheada mientras el
> repositorio fue público.

> El `.gitignore` ya excluye `instance/taller.db`, `cookies.txt`, `server.log` y `static/uploads/`. No vuelvas a añadirlos.

---

## 10. Resumen en una frase

Las Fases 1 a 6 dejan el sistema **sin CSRF ausente, sin clave secreta pública, sin `admin123`, con inventario transaccional y trazable, máquina de estados, rate limiting persistente, auditoría fiable, CSP con nonce, subidas validadas, respaldos verificados con rotación y CLI, restauración con respaldo previo y reversión automática, fotos de recepción/entrega con vista «antes/después», logging operativo, índices, CI con lint, `/healthz`, diagnóstico y alertas operativas, y una interfaz accesible con salto al contenido, foco visible, errores claros, tema oscuro sin destello y estados vacíos útiles**, respaldado por 87 tests y publicado en un repositorio recreado sin la historia antigua. Pendiente principal: rotar los secretos que pudieron quedar expuestos, instalar los timers en el servidor y, si se desea, conectar alertas externas.

---

## Anexo. Actualización de la documentación de despliegue (2026-12-14)

- `README.md` se reescribió como documento autoritativo: requisitos, inicio
  rápido en Windows/Linux, instalación manual, `wheelhouse` sin Internet,
  variables de `.env`, despliegue en VPS con Gunicorn + Nginx + systemd +
  HTTPS, migraciones, respaldos/restauración, monitoreo, seguridad y
  solución de problemas.
- `deploy/` incorpora `sgmegaprintlab.service` (Gunicorn) y
  `nginx-sgmegaprintlab.conf`; `deploy/README.md` explica la instalación,
  los timers, cron, la recuperación desde consola y `/healthz`.
- `install.sh` e `install.bat` ya no imprimen `admin123`: indican que la
  contraseña se genera en `init-db` o se toma de `ADMIN_PASSWORD`, y exigen
  Python 3.10+.
- `taller_impresoras/README.md` se corrigió (Python 3.10+, sin contraseña
  fija, hash Werkzeug/scrypt, no borrar `instance/taller.db`).
- `DESPLEGAR.md` y `PULL_REQUEST.md` quedan marcados como históricos donde
  contradicen la guía vigente.
- Sigue pendiente rotar `SECRET_KEY`, la contraseña de `admin` y cualquier
  credencial expuesta, e instalar los timers en el servidor real.
