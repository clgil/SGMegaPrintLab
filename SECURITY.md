# 🔒 Guía de Seguridad - SGMegaPrintLab

## Información Importante de Seguridad

Este documento describe las características de seguridad implementadas en SGMegaPrintLab y mejores prácticas para su uso.

---

## 📋 Tabla de Contenidos

1. [Configuración Inicial](#configuración-inicial)
2. [Gestión de Contraseñas](#gestión-de-contraseñas)
3. [Variables de Entorno](#variables-de-entorno)
4. [Control de Acceso](#control-de-acceso)
5. [Encriptación y Hashing](#encriptación-y-hashing)
6. [Validación de Entrada](#validación-de-entrada)
7. [Prácticas Recomendadas](#prácticas-recomendadas)
8. [Reporte de Vulnerabilidades](#reporte-de-vulnerabilidades)

---

## 🚀 Configuración Inicial

### Primera Vez que se Ejecuta

Al ejecutar por primera vez (tras `flask db upgrade` + `flask init-db`), el sistema crea un usuario administrador:

```
Usuario: admin
Contraseña: la definida en ADMIN_PASSWORD o una aleatoria generada por init-db
```

> ℹ️ **Desde la Fase 1 (diciembre 2026) NO existe contraseña fija.** Si `ADMIN_PASSWORD` está vacía, `init-db` genera una contraseña aleatoria y la imprime **una sola vez** en la consola. Guárdela antes de cerrar la terminal.

⚠️ **ACCIÓN OBLIGATORIA:**

1. Inicie sesión con estas credenciales
2. **Inmediatamente** vaya a "Cambiar Clave" en el menú
3. Cambie la contraseña a una contraseña fuerte
4. **Nunca** comparta estas credenciales por defecto

---

## 🔐 Gestión de Contraseñas

### Requisitos de Contraseña Fuerte

Todas las contraseñas deben cumplir:

✅ **Mínimo 8 caracteres**
✅ **Incluir mayúsculas** (A-Z)
✅ **Incluir minúsculas** (a-z)
✅ **Incluir números** (0-9)

### Ejemplos de Contraseñas Válidas

```
✓ Admin2024Lab
✓ Taller@Seguro123
✓ MiContraseña2024
```

### Ejemplos de Contraseñas Inválidas

```
✗ 1234567890    (solo números)
✗ password      (solo minúsculas)
✗ PASSWORD      (solo mayúsculas)
✗ Abc123        (7 caracteres)
```

### Cambiar Contraseña

1. Inicie sesión
2. Haga clic en "Cambiar Clave" en el menú lateral
3. Ingrese su contraseña actual
4. Ingrese la nueva contraseña (debe cumplir requisitos)
5. Confirme la nueva contraseña
6. Haga clic en "Guardar"

---

## 🔑 Variables de Entorno

### Configuración de la Clave Secreta

La clave secreta protege las sesiones y tokens CSRF. Es crítico que sea segura.

### Generar una Clave Segura

```bash
# En Linux/Mac
python3 -c "import secrets; print(secrets.token_hex(32))"

# En Windows PowerShell
python -c "import secrets; print(secrets.token_hex(32))"
```

Esto generará algo como: `a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6q7r8s9t0u1v2w3x4y5z6`

### Configurar la Clave

#### Método 1: Archivo .env (Recomendado para Desarrollo)

1. Copie `.env.example` a `.env`
2. Edite `.env` y cambie `SECRET_KEY`:

```bash
cp .env.example .env
# Editar .env con su editor favorito
```

```ini
# .env
SECRET_KEY=a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6q7r8s9t0u1v2w3x4y5z6
FLASK_ENV=production
FLASK_DEBUG=False
```

#### Método 2: Variables de Entorno del Sistema (Recomendado para Producción)

```bash
# Linux/Mac
export SECRET_KEY="a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6q7r8s9t0u1v2w3x4y5z6"
export FLASK_ENV=production
export FLASK_DEBUG=False

# Luego ejecutar
python app.py
```

⚠️ **NUNCA** commit el archivo `.env` real a Git. El `.gitignore` lo protege.

---

## 👥 Control de Acceso

### Roles del Sistema

| Rol | Permisos | Acceso a |
|-----|----------|----------|
| **Administrador** | Control total | Dashboard completo, Usuarios, Configuración, Auditoría (`/admin/auditoria`), Finanzas |
| **Técnico** | Órdenes y reparaciones | Órdenes, Inventario, Dispositivos |
| **Proveedor** | Gestión de inventario | Solo inventario de piezas |
| **Cliente** | Consulta personal | Solo sus órdenes y dispositivos |

El control se aplica con el decorador `@rol_requerido([...])` (`routes/decorators.py`) combinado con `@login_required`.

### Restricciones de API

Las APIs internas están protegidas por rol:

```
/api/piezas → Admin, Técnico, Proveedor
/api/clientes/{id}/dispositivos → Admin, Técnico
/api/ordenes/* → Admin, Técnico
```

Los clientes **no pueden** acceder a estas APIs.

### Bitácora de Auditoría (anti-fraude interno)

Desde la versión 1.2.0 el sistema registra automáticamente las acciones sobre datos en la tabla `audit_log` (creación, edición y eliminación de órdenes, piezas, movimientos de inventario, gastos, proveedores, clientes, dispositivos, técnicos, contratos, configuración y usuarios).

- **Solo lectura desde la interfaz**: ningún rol puede editar o borrar registros de auditoría por HTTP. Un administrador puede consultarlos en `/admin/auditoria` (con filtros por usuario, tabla y fechas), pero **no puede borrar sus propios rastros**.
- **Purga solo por CLI**: la única vía autorizada para eliminar registros es el comando de mantenimiento en el servidor:
  ```bash
  flask purge-audit-log --dias 365 [--si]
  ```
- Los usuarios anónimos no tienen acceso al módulo de auditoría.

---

## 🔒 Encriptación y Hashing

### Almacenamiento de Contraseñas

- ✅ Las contraseñas se almacenan con hash seguro de **Werkzeug (scrypt)** (no en texto plano)
- ✅ Cada contraseña tiene un **salt único**
- ✅ Las contraseñas no se pueden recuperar (solo resetear)

### Sesiones

- ✅ Las sesiones están protegidas con la `SECRET_KEY`
- ✅ Las cookies de sesión son **HttpOnly** (JavaScript no puede acceder)
- ✅ Las cookies de sesión tienen flag **Secure** en producción

---

## ✔️ Validación de Entrada

### Validaciones Implementadas

#### Contraseñas
- ✅ Longitud mínima y máxima
- ✅ Complejidad (mayúsculas, minúsculas, números)
- ✅ No reutilización de contraseña anterior

#### Nombres de Usuario
- ✅ Caracteres permitidos: letras, números, puntos, guiones
- ✅ Longitud: 3-32 caracteres
- ✅ No duplicados

#### Emails
- ✅ Formato válido
- ✅ Longitud máxima: 254 caracteres

#### Números (Cantidad, Precios)
- ✅ Deben ser positivos
- ✅ Validación en cliente y servidor
- ✅ Prevención de valores inválidos

---

## 📋 Prácticas Recomendadas

### 1. Cambiar Contraseña Regularmente

```
Recomendación: Cada 90 días
```

Especialmente después de:
- Cambios de personal
- Cambios de administrador
- Acceso no autorizado sospechoso

### 2. Usar Contraseñas Únicas por Usuario

❌ **NO HAGAS**
```
Todos usan: admin / la misma contraseña compartida
```

✅ **HAZLO**
```
Cada técnico tiene su usuario y contraseña única
Juan: juan.perez / MiContraseña123
María: maria.garcia / OtraContraseña456
```

### 3. Monitorear Acceso

- Revisa regularmente quién tiene acceso al sistema
- Desactiva usuarios que se hayan ido
- Cambia contraseñas si se sospecha compromiso

### 4. Respaldar Regularmente

```
Frequencia: Diaria
Ubicación: USB externa en lugar seguro
Retención: Al menos 30 días
```

### 5. Mantener Actualizado

```bash
# Instalar actualizaciones
pip install --upgrade -r requirements.txt
```

---

## 🆘 Reporte de Vulnerabilidades

### Encontré una Vulnerabilidad de Seguridad

**NO** la publiques en GitHub Issues. En su lugar:

1. **No divulgues** la vulnerabilidad públicamente
2. **Contacta** al desarrollador en privado
3. **Describe** la vulnerabilidad detalladamente
4. **Espera** a que se corrija antes de publicar

### Información de Contacto

```
Email: clgil89@gmail.com
Asunto: [SEGURIDAD] Vulnerabilidad en SGMegaPrintLab
```

---

## 📚 Más Información

### OWASP Top 10

Este proyecto implementa defensas contra:

- A02 - Broken Authentication → Validación de contraseña fuerte
- A03 - Injection → Validación de entrada, SQLAlchemy ORM
- A04 - Insecure Design → Control de acceso por rol
- A05 - Security Misconfiguration → Variables de entorno
- A07 - Identification and Authentication Failures → Werkzeug scrypt hashing + rate limiting persistente

### Lecturas Recomendadas

- [OWASP Security Guidelines](https://owasp.org/www-project-web-security-testing-guide/)
- [Flask Security Documentation](https://flask-login.readthedocs.io/)
- [Password Storage Cheat Sheet (scrypt/argon2)](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html)

---

## 📝 Changelog de Seguridad

### v1.9.1 - Repositorio remoto recreado limpio (14/12/2026)

✅ 52 ramas limpias publicadas en un repositorio nuevo
✅ Repositorio antiguo eliminado; las 154 refs de PR y los commits antiguos ya no existen
✅ Verificado desde un clon limpio: 52 ramas, 0 refs/pull y ninguna ruta sensible
✅ La API responde `422` para los commits antiguos; 0 PRs y 0 issues
✅ Copias de seguridad y metadatos de los 154 PRs guardados fuera del repositorio
⚠️ Se perdieron los 154 PRs cerrados/merged (no había issues, releases, forks ni estrellas)
⚠️ Rotar `SECRET_KEY` y todas las contraseñas que hayan estado expuestas

### v1.9.0 - Purga del historial Git local (diciembre 2026)

✅ Eliminados del historial local `instance/taller.db`, `cookies.txt` y `server.log`
✅ Reescritura completa con `git filter-repo`; copias de seguridad previas fuera del repo
✅ Verificado que las rutas ya no aparecen en ningún commit
⚠️ El remoto antiguo conservó la historia hasta que se recreó el repositorio (ver v1.9.1)
⚠️ Rotar `SECRET_KEY` y contraseñas que hayan estado expuestas

### v1.8.0 - Fotos de órdenes (diciembre 2026)

✅ Validación por magic bytes (PNG/JPG/GIF/WebP), no por extensión
✅ Nombres UUID con extensión canónica; sin rutas controladas por el usuario
✅ Límites de 8 MB por foto, 10 por subida y 30 por tipo
✅ Resolución de rutas confinada a `static/uploads` (sin path traversal)
✅ Borrado de archivos al eliminar la foto o la orden
✅ `static/uploads/` ignorado por Git
⚠️ Las fotos se sirven como estáticos: proteger el acceso a la app no impide
   abrir una URL exacta conocida; no subir material sensible

### v1.7.0 - Fase 6: recuperación ante desastres (diciembre 2026)

✅ `restaurar_backup()` valida el archivo antes de tocar la base activa
✅ Respaldo automático de seguridad antes de sobrescribir
✅ Verificación posterior y reversión automática si algo falla
✅ La web y la CLI comparten la misma lógica (sin implementaciones divergentes)
✅ `flask restaurar ARCHIVO [--si]` con confirmación y rechazo de `:memory:`
✅ Pruebas de restauración, archivo inválido y reversión simulada

### v1.6.0 - Fase 5: accesibilidad y UX (diciembre 2026)

✅ Eliminado `javascript:history.back()` de la página de error (la CSP bloquea
   URLs `javascript:`); ahora usa un listener declarativo
✅ Página de error visible también para usuarios autenticados (antes en blanco)
✅ Códigos y títulos de error correctos (400/404/500) para no confundir al usuario
✅ Enlace «Saltar al contenido», foco visible y `aria-current` en la navegación
✅ Mensajes `danger`/`warning` ya no se autocierran y no se pierden
✅ Estado vacío y acciones claras en órdenes, clientes, dispositivos e inventario
✅ Login con autocompletado correcto y opción de mostrar contraseña

### v1.5.0 - Fase 4: operación y monitoreo (diciembre 2026)

✅ `/healthz` público y mínimo (sin rutas, usuarios ni versión) para monitoreo
✅ `flask diagnostico` con código de salida para base/disco/respaldo
✅ `flask alertas` para stock bajo, contratos por vencer y respaldo vencido
✅ `/healthz` excluido del log de peticiones para evitar ruido
✅ Unidades systemd/cron para respaldos y alertas automáticos
✅ Tests de salud, diagnóstico y alertas

### v1.4.0 - Fase 3: robustez (diciembre 2026)

✅ CSP con nonce por petición; `script-src` ya no usa `'unsafe-inline'`
✅ Handlers inline (`onclick/onsubmit/onchange/onload`) eliminados de las plantillas
✅ Respaldos centralizados y verificados; CLI `backup-auto` con retención
✅ Restauración con verificación posterior y rollback automático ante fallo
✅ Logging operativo rotativo sin registrar cuerpos ni contraseñas
✅ CI con `ruff` + `pytest` en todas las ramas y PRs
✅ Tests de permisos por rol, respaldos, restauración y agregados del dashboard
✅ Índices en fechas/estados/FKs y agregados del dashboard en SQL
✅ Eliminados `app_original_backup.py` y la ruta duplicada `auth.configuracion_taller`

### v1.3.0 - Fases 1 y 2 (diciembre 2026)

✅ Sin contraseña fija: el admin inicial usa `ADMIN_PASSWORD` o una aleatoria
✅ CSRF global con Flask-WTF en todos los formularios POST
✅ `SECRET_KEY` obligatoria en producción; la app no arranca con la de ejemplo
✅ Cookies `HttpOnly`, `SameSite=Lax` y `Secure` en producción
✅ `instance/taller.db`, `cookies.txt` y `server.log` fuera del repositorio
✅ Rate limiting de login persistente (5 fallos / 15 min por IP+usuario)
✅ Inventario transaccional: todo cambio de stock genera movimiento
✅ Máquina de estados para órdenes y validación de precios en servidor
✅ Auditoría fiable por `(tabla, id)` con `active_history` en campos críticos
✅ CSP, `Cache-Control: no-store` en HTML privado y `ProxyFix` opcional
✅ Subidas de imagen validadas por contenido real (magic bytes)
✅ Service Worker no cachea HTML autenticado; purga caché al cerrar sesión
✅ Respaldos con `integrity_check`, restauración segura y respaldo previo

### v1.2.0 - Endurecimiento operativo (octubre 2026)

✅ Contraseña por defecto del administrador cambiada de `Taller2026` a `admin123` (reemplazado en v1.3.0 por contraseña aleatoria/`ADMIN_PASSWORD`)
✅ Esquema de base de datos gestionado con Flask-Migrate/Alembic (`flask db upgrade`); `init-db` ya no crea tablas, solo datos iniciales
✅ Bitácora de auditoría solo lectura (`audit_log`): la purga es posible únicamente por CLI (`flask purge-audit-log`)
✅ Ayuda para restablecer credenciales vía CLI: `flask crear-usuario`
✅ Filtros y serialización de fechas centralizados en `models.py` (formato ISO en BD, visualización DD/MM/YYYY)

### v1.1.0 - Mejoras de Seguridad

✅ Eliminadas credenciales hardcodeadas de login.html
✅ SECRET_KEY ahora se carga desde variables de entorno
✅ Validación de contraseña fuerte (8 caracteres, mayúsculas, minúsculas, números)
✅ Añadido .env.example para configuración segura
✅ Mensajes de error diferenciados en login
✅ APIs protegidas por rol
✅ Validación de entrada mejorada
✅ Confirmaciones para acciones destructivas

---

## ⚖️ Disclaimer

Este sistema fue desarrollado con prácticas de seguridad razonables, pero **no hay seguridad 100%**. Se recomienda:

1. Realizar auditorías de seguridad regulares
2. Mantener el sistema y dependencias actualizadas
3. Monitorear accesos y cambios
4. Tener planes de respuesta ante incidentes
5. Hacer backups regulares

---

**Última actualización:** Octubre 2026
**Versión:** 1.2.0
