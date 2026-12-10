# Continuación del proyecto SGMegaPrintLab — Fases 1 y 2

> **Fecha:** 10/12/2026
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

> ✅ **Estado del repositorio:** Fase 1 commiteada en `6145fec` y Fase 2 en `4956bca` (rama `fase-1-seguridad`, **sin push**). Árbol limpio. Ver §9.


---

## 2. Cómo retomar desde otro PC

### 2.1. Obtener el código

Si esta rama se sube al remoto:

```bash
git clone https://github.com/<usuario>/SGMegaPrintLab.git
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

- Usa la API de backup de SQLite y valida integridad/tablas.
- Tras restaurar, **reinicia la aplicación** (Gunicorn/systemd) para descartar conexiones cacheadas.
- El límite global de subida es 32 MB (`MAX_CONTENT_LENGTH`); si la BD crece, súbelo.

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

### 5.11. Cabeceras, caché y Service Worker

- HTML privado: `Cache-Control: no-store, private`; los estáticos mantienen su
  caché.
- CSP con `'unsafe-inline'` por los scripts/estilos inline existentes, pero
  bloquea `object`, `base`, formularios externos y `frame-ancestors`.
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

---

## 6. Qué queda pendiente

### Fase 2 — completada ✅

Todo lo previsto se implementó. Ver §1.2 y §3.5.

### Fase 3 — Robustez (siguiente)

- [ ] Evaluar PostgreSQL para concurrencia y transacciones reales entre workers.
- [ ] Respaldos programados + verificación automática de integridad.
- [ ] Índices y optimización de dashboard/reportes con datos reales.
- [ ] Eliminar código muerto (`app_original_backup.py`, APIs duplicadas, `auth.configuracion_taller` vs `backup.configuracion`).
- [ ] CI con lint + tests (el workflow actual solo instala dependencias).
- [ ] Monitoreo/logs estructurados y alertas de stock/mantenimiento.
- [ ] Endurecer CSP eliminando `'unsafe-inline'` (mover scripts/estilos inline a archivos).
- [ ] Tests de permisos por rol (administrador/técnico/proveedor/cliente) en cada blueprint.
- [ ] Revisar el flujo de restauración de respaldos con la app corriendo en producción.
- [ ] Confirmar que `Contrato.calcular_proxima_visita()` cubre las frecuencias reales del taller.

### Deuda inmediata heredada

- [ ] **Purgar el historial de Git** (`git filter-repo`/BFG) porque `taller.db`, `cookies.txt` y `server.log` estuvieron versionados. Rotar `SECRET_KEY` y contraseñas.
- [ ] Revisar los cambios locales preexistentes en `static/css/bootstrap.min.css` y `static/js/bootstrap.bundle.min.js` antes de commitear (ya venían modificados; se incluyeron en el commit de Fase 1).
- [ ] Decidir si se elimina `app_original_backup.py`.

---

## 7. Cómo continuar con OpenCode en el otro PC

Prompt sugerido al abrir OpenCode en la carpeta del proyecto:

> “Estoy continuando SGMegaPrintLab en la rama `fase-1-seguridad`. Lee `CONTINUACION.md` y `README.md`. Las Fases 1 y 2 ya están aplicadas y los 41 tests pasan. Quiero empezar la Fase 3: PostgreSQL/robustez, respaldos programados, permisos por rol y CI. No rompas CSRF, la máquina de estados ni el flujo de migraciones.”

Comandos rápidos:

```bash
cd taller_impresoras
python -m pytest                 # 41 passed
flask --app app db current       # ver revisión Alembic (cabeza: 1d4c5757d9b5)
flask --app app db upgrade       # aplicar pendientes
flask --app app db check         # comprobar que no faltan migraciones
flask --app app fix-dates --dry-run
flask --app app purge-login-intentos --dias 2
```

---

## 8. Mapa rápido de archivos clave

| Archivo | Rol |
|---|---|
| `taller_impresoras/app.py` | Factory, dashboard, CLI (`init-db`, `fix-dates`, `purge-audit-log`, `purge-login-intentos`). |
| `taller_impresoras/config/__init__.py` | Configuración, `SECRET_KEY` y `TRUST_PROXY`. |
| `taller_impresoras/services/extensions.py` | `db`, `login_manager`, `migrate`, `csrf`, PRAGMAs SQLite. |
| `taller_impresoras/services/inventario_service.py` | Única vía para mutar stock + movimientos. |
| `taller_impresoras/services/orden_estado_service.py` | Máquina de estados de órdenes. |
| `taller_impresoras/services/rate_limit_service.py` | Límite de login persistente. |
| `taller_impresoras/utils/uploads.py` | Validación de imágenes por contenido. |
| `taller_impresoras/models.py` | Modelos + hooks de auditoría + `IntentoLogin`. |
| `taller_impresoras/routes/auth.py` | Login, registro, logout, cambio de contraseña. |
| `taller_impresoras/routes/ordenes.py` | Núcleo de órdenes, stock y validación. |
| `taller_impresoras/routes/inventario.py` | Inventario; usa el servicio transaccional. |
| `taller_impresoras/routes/backup.py` | Respaldo/restauración segura y logotipo validado. |
| `taller_impresoras/routes/reportes.py` | Reportes y exportaciones CSV/PDF. |
| `taller_impresoras/services/dashboard_service.py` | Métricas y alertas. |
| `taller_impresoras/static/sw.js` | Service Worker; no cachea HTML privado. |
| `taller_impresoras/templates/base.html` | Layout, meta CSRF, logout POST. |
| `taller_impresoras/tests/` | Suite pytest (41 tests). |

---

## 9. Commit y publicación

Ambas fases están commiteadas **en local**, sin publicar:

| Commit | Contenido |
|---|---|
| `6145fec` | Fase 1: CSRF, `SECRET_KEY`, plantillas, validación y respaldos |
| `4956bca` | Fase 2: inventario, estados, rate limiting, auditoría, CSP y PWA |

Para publicar cuando se decida:

```bash
cd SGMegaPrintLab
git push -u origin fase-1-seguridad
```

> No se ha hecho `push` a propósito. Antes de publicar, revisa `git diff` de `static/css/bootstrap.min.css` y `static/js/bootstrap.bundle.min.js` (ya venían modificados por el usuario y se incluyeron en el commit de Fase 1).

> Si el repositorio es público, **no** vuelvas a añadir `instance/taller.db`, `cookies.txt` ni `server.log`. El `.gitignore` ya los excluye, pero el historial antiguo todavía los contiene: hay que purgarlo y rotar credenciales.

---

## 10. Resumen en una frase

Las Fases 1 y 2 dejan el sistema **sin CSRF ausente, sin clave secreta pública, sin `admin123`, con inventario transaccional y trazable, máquina de estados, rate limiting persistente, auditoría fiable, CSP/`no-store`, subidas validadas y respaldos seguros**, respaldado por 41 tests. Lo siguiente es la Fase 3 (PostgreSQL/robustez, respaldos programados, permisos por rol y CI).
