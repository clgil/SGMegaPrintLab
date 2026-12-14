# SGMegaPrintLab

<div align="center">

![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)
![Flask](https://img.shields.io/badge/Flask-3.0.0-green.svg)
![SQLite](https://img.shields.io/badge/SQLite-Lightweight-orange.svg)
![License](https://img.shields.io/badge/License-Internal-red.svg)

**Sistema de Gestión para Taller de Reparación y Mantenimiento de Impresoras**

*Adaptado a la realidad cubana · Diciembre 2026*

[Requisitos](#2-requisitos) • [Inicio rápido](#3-inicio-rápido-local) • [Configuración](#4-configuración-env) • [Hosting/VPS](#6-despliegue-en-hosting-vps) • [Actualizaciones](#7-actualizaciones-y-migraciones) • [Respaldos](#8-respaldos-y-restauración) • [Problemas](#11-solución-de-problemas)

</div>

---

## 1. Descripción

SGMegaPrintLab es un sistema **100 % offline** para gestionar un taller independiente de reparación y mantenimiento de impresoras. Está pensado para equipos modestos, redes locales sin Internet y talleres que necesitan controlar órdenes, inventario, clientes, contratos, finanzas y respaldos sin depender de servicios externos.

La aplicación usa **Flask + SQLite**. La base de datos es un solo archivo (`instance/taller.db`), lo que simplifica los respaldos y el traslado entre equipos. Para publicarla en un servidor se usa **Gunicorn + Nginx + systemd**, siempre con **HTTPS**.

> **Documento autoritativo:** este README contiene la guía vigente de instalación y despliegue. `DESPLEGAR.md` se conserva como referencia histórica; si hay contradicción, manda este README.

---

## 📑 Índice

1. [Descripción](#1-descripción)
2. [Requisitos](#2-requisitos)
3. [Inicio rápido local](#3-inicio-rápido-local)
4. [Configuración (.env)](#4-configuración-env)
5. [Despliegue local](#5-despliegue-local)
6. [Despliegue en hosting/VPS](#6-despliegue-en-hosting-vps)
7. [Actualizaciones y migraciones](#7-actualizaciones-y-migraciones)
8. [Respaldos y restauración](#8-respaldos-y-restauración)
9. [Monitoreo y alertas](#9-monitoreo-y-alertas)
10. [Seguridad](#10-seguridad)
11. [Solución de problemas](#11-solución-de-problemas)
12. [Comandos de referencia](#12-comandos-de-referencia)
13. [Estructura del proyecto](#13-estructura-del-proyecto)
14. [Módulos y características](#14-módulos-y-características)
15. [Desarrollo y CI](#15-desarrollo-y-ci)
16. [Licencia](#16-licencia)

---

## 2. Requisitos

### 2.1. Hardware

| Componente | Mínimo | Recomendado |
|---|---|---|
| Procesador | Intel Core i3 / AMD equivalente | Intel Core i5 o superior |
| RAM | 1 GB | 2–4 GB |
| Disco | 500 MB libres + espacio para respaldos | 2 GB o más |
| Resolución | 1024×768 | 1366×768 o superior |

Para un VPS: **1 vCPU / 1 GB RAM** es el mínimo; **2 vCPU / 2 GB** es lo recomendable si habrá varios usuarios o PDFs grandes.

### 2.2. Software

- **Python 3.10 o superior** (probado en 3.10 y 3.11; CI ejecuta ambos).
- **Windows 10/11** o **Linux** (Ubuntu 22.04/24.04, Debian 12 o similar).
- Navegador moderno: Chrome, Firefox o Edge.
- **No se necesitan librerías nativas para PDFs**: la generación usa `fpdf2` y las fuentes DejaVu incluidas en `static/fonts/`.
- En Linux con Gunicorn: `python3-venv`, `python3-pip`, `nginx`, `git` y `ufw`/firewall.

### 2.3. Matriz de escenarios

| Escenario | `FLASK_ENV` | Servidor | HTTPS | `TRUST_PROXY` |
|---|---|---|---|---|
| Un solo PC, uso local | `development` | `python app.py` | No hace falta (solo `127.0.0.1`) | vacío |
| Varios PC en la LAN | `production` | Gunicorn + Nginx | **Sí** | `1` |
| VPS / hosting con dominio | `production` | Gunicorn + Nginx | **Sí** (Let's Encrypt) | `1` |

> ⚠️ En `production` la aplicación marca las cookies de sesión como `Secure` y genera URLs `https`. Si se sirve por HTTP, el login no persistirá. Para producción se requiere HTTPS.

---

## 3. Inicio rápido local

### 3.1. Windows

1. Instala Python 3.10+ desde [python.org](https://www.python.org/downloads/) y marca **“Add Python to PATH”**.
2. Copia o clona el proyecto, por ejemplo en `C:\SGMegaPrintLab`.
3. Abre **CMD** o **PowerShell**:

```bat
cd C:\SGMegaPrintLab\taller_impresoras
install.bat
```

4. Activa el entorno e inicia:

```bat
venv\Scripts\activate
python app.py
```

5. Abre **http://127.0.0.1:5000**.

`install.bat` crea el `venv`, instala dependencias, ejecuta `flask db upgrade` y `flask init-db`. **No inicia el servidor**; eso lo haces con `python app.py`.

### 3.2. Linux

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip git

cd ~/SGMegaPrintLab/taller_impresoras
chmod +x install.sh
./install.sh

source venv/bin/activate
python app.py
```

Abre **http://127.0.0.1:5000**.

### 3.3. Instalación manual

Desde la raíz del proyecto:

```bash
cd taller_impresoras

python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

python -m pip install --upgrade pip
pip install -r requirements.txt

# Configuración recomendada: .env en la raíz del repositorio
cp ../.env.example ../.env
# Edita ../.env y define SECRET_KEY y FLASK_ENV=development

# Esquema primero, datos después
flask --app app db upgrade
flask --app app init-db

# Arranque local
python app.py
```

> **Orden obligatorio:** `flask db upgrade` crea/actualiza las tablas. `flask init-db` solo inserta datos iniciales y **no crea tablas**. Si ejecutas `init-db` primero, avisará que falta el esquema.

### 3.4. Instalación sin Internet (wheelhouse)

En una máquina con Internet, **con el mismo sistema operativo y versión de Python** que el destino:

```bash
cd taller_impresoras
pip download -r requirements.txt -d wheelhouse/
```

Copia el proyecto completo y la carpeta `wheelhouse/` al equipo destino (USB, red local, etc.). Allí:

```bash
cd taller_impresoras
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install --no-index --find-links=wheelhouse -r requirements.txt
```

Después continúa con `flask --app app db upgrade` y `flask --app app init-db`.

> Los wheels de Linux no sirven en Windows ni en otra versión de Python. Prepara el `wheelhouse` en el mismo tipo de máquina.

---

## 4. Configuración (.env)

La aplicación carga, en este orden:

1. Variables de entorno del sistema (systemd, Gunicorn, Docker, etc.).
2. `.env` en la raíz del repositorio.
3. `.env` dentro de `taller_impresoras/`.
4. Valores por defecto de desarrollo.

Para hosting se recomienda **`.env` en la raíz** (`/opt/SGMegaPrintLab/.env`), que es la ruta que usan las unidades de `deploy/`.

### 4.1. Variables disponibles

| Variable | Ejemplo / defecto | Obligatoria | Descripción |
|---|---|---|---|
| `SECRET_KEY` | cadena aleatoria de 64 hex | **Sí en producción** | Firma sesiones, cookies y CSRF. Si falta o es la clave de ejemplo, `production` no arranca. |
| `FLASK_ENV` | `development` / `production` / `testing` | No | `production` desactiva DEBUG, activa cookies `Secure` y URLs HTTPS. |
| `FLASK_HOST` | `127.0.0.1` | No | Solo afecta a `python app.py`. Usa `0.0.0.0` únicamente para pruebas explícitas en LAN. |
| `FLASK_PORT` | `5000` | No | Solo afecta a `python app.py`. Gunicorn usa su propio `--bind`. |
| `DATABASE_URL` | `sqlite:///taller.db` | No | SQLite relativa a `instance/`. Para ruta absoluta: `sqlite:////opt/.../instance/taller.db` (cuatro barras). |
| `ADMIN_PASSWORD` | vacío | No | Contraseña inicial de `admin` en `flask init-db`. Si está vacía, se genera una aleatoria y se muestra **una sola vez**. |
| `TRUST_PROXY` | vacío / `1` | No | Activa `ProxyFix` para leer `X-Forwarded-For/Proto/Host`. **Solo** si hay Nginx/Caddy delante. |
| `LOG_LEVEL` | `INFO` | No | `DEBUG`, `INFO`, `WARNING`, `ERROR`. |
| `LOG_TO_FILE` | `1` | No | `1` escribe en archivo rotativo; `0` solo consola. |
| `LOG_FILE` | `taller_impresoras/logs/app.log` | No | Ruta absoluta o relativa para el log. Rota a 5 MB × 5 archivos. |

> `MAX_CONTENT_LENGTH` está fijado en **32 MB** por solicitud. Si usas Nginx, configura `client_max_body_size 32M` o superior.

### 4.2. Generar la `SECRET_KEY`

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Copia el resultado en `.env`:

```env
SECRET_KEY=pega-aqui-la-cadena-generada
```

No uses el valor de ejemplo de `.env.example`. No subas `.env` a Git.

### 4.3. Ejemplo de `.env` local

```env
SECRET_KEY=una-clave-local-larga-y-aleatoria
FLASK_ENV=development
FLASK_HOST=127.0.0.1
FLASK_PORT=5000
DATABASE_URL=sqlite:///taller.db
ADMIN_PASSWORD=
TRUST_PROXY=
LOG_LEVEL=INFO
LOG_TO_FILE=1
```

### 4.4. Ejemplo de `.env` para hosting

```env
SECRET_KEY=pega-aqui-la-cadena-generada
FLASK_ENV=production
DATABASE_URL=sqlite:///taller.db
ADMIN_PASSWORD=una-clave-inicial-fuerte
TRUST_PROXY=1
LOG_LEVEL=INFO
LOG_TO_FILE=1
# LOG_FILE=/opt/SGMegaPrintLab/taller_impresoras/logs/app.log
```

Protege el archivo:

```bash
chmod 600 /opt/SGMegaPrintLab/.env
```

### 4.5. Contraseña inicial del administrador

- Si `ADMIN_PASSWORD` tiene valor, `flask init-db` la usa.
- Si está vacía, genera una aleatoria y la imprime **solo esa vez**.
- Si el usuario `admin` ya existe, `init-db` no cambia su contraseña.
- Cambia la contraseña tras el primer acceso: menú lateral → **Cambiar Clave**.

---

## 5. Despliegue local

### 5.1. Un solo PC (modo recomendado para taller pequeño)

Usa `FLASK_ENV=development`, escucha solo en `127.0.0.1` y arranca con:

```bash
cd taller_impresoras
source venv/bin/activate          # Windows: venv\Scripts\activate
python app.py
```

Abre `http://127.0.0.1:5000`. En este modo la base y los archivos quedan en:

- `taller_impresoras/instance/taller.db`
- `taller_impresoras/backup/`
- `taller_impresoras/static/uploads/`
- `taller_impresoras/logs/app.log`

Para Windows puedes crear un acceso directo a:

```bat
C:\SGMegaPrintLab\taller_impresoras\venv\Scripts\python.exe app.py
```

> `python app.py` es el servidor de desarrollo de Flask. Es suficiente para un solo equipo y uso interno, pero **no** para varios usuarios simultáneos ni para exponerlo a Internet.

### 5.2. Varios equipos en la red local (LAN)

La vía segura es montar un pequeño servidor Linux con **Gunicorn + Nginx + HTTPS** y `FLASK_ENV=production`, igual que en la sección 6. Cambia el dominio por la IP o el nombre interno del servidor y usa un certificado válido para esa IP/nombre (puede ser autofirmado e instalado en los equipos clientes).

No se recomienda servir `production` por HTTP: las cookies `Secure` no se enviarán y el login parecerá “no recordar” la sesión.

Si solo necesitas una prueba temporal en la LAN:

```bash
FLASK_HOST=0.0.0.0 FLASK_ENV=development python app.py
```

Y restringe el puerto al segmento local en el firewall. No uses esta variante en Internet.

### 5.3. Arranque automático en Linux local

Si el “servidor” es una PC Linux del taller, puedes usar systemd con Gunicorn y Nginx como en la sección 6, aunque no tengas dominio público. Para HTTPS local puedes usar un certificado autofirmado o una CA interna.

---

## 6. Despliegue en hosting/VPS

> **Aclaración:** los hostings compartidos tipo cPanel/PHP **no son adecuados**. Se necesita Python 3.10+, un proceso WSGI persistente y escritura en disco para SQLite. Lo soportado es un **VPS/cloud** con Ubuntu/Debian, o un servidor propio.

### 6.1. Arquitectura

```text
Internet / LAN
      │
      ▼
   Nginx :443  ── sirve /static/ y hace proxy de la app
      │
      ▼
 Gunicorn 127.0.0.1:8000  (2–3 workers)
      │
      ▼
 Flask (app:create_app)
      │
      ├── instance/taller.db      (SQLite)
      ├── backup/                 (respaldos)
      ├── static/uploads/         (fotos)
      └── logs/app.log            (log rotativo)
```

### 6.2. Preparar el servidor

Ejemplo para Ubuntu 22.04/24.04 o Debian 12:

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y python3 python3-venv python3-pip nginx git ufw

# Usuario de servicio
sudo useradd --create-home --shell /bin/bash sgmega
sudo mkdir -p /opt/SGMegaPrintLab
sudo chown sgmega:sgmega /opt/SGMegaPrintLab
```

Firewall:

```bash
sudo ufw allow OpenSSH
sudo ufw allow 'Nginx Full'
sudo ufw enable
sudo ufw status
```

No abras el puerto `8000`: Gunicorn debe escuchar solo en `127.0.0.1`.

### 6.3. Subir el código

```bash
sudo -u sgmega git clone https://github.com/clgil/SGMegaPrintLab.git /opt/SGMegaPrintLab
```

Si usas un ZIP/USB, descomprime en `/opt/SGMegaPrintLab` y conserva **`migrations/`**, `instance/`, `.env`, `backup/` y `static/uploads/` de la instalación anterior.

La estructura esperada es:

```text
/opt/SGMegaPrintLab/
├── .env
├── deploy/
└── taller_impresoras/
    ├── app.py
    ├── migrations/
    ├── instance/taller.db
    ├── backup/
    └── static/uploads/
```

### 6.4. Entorno virtual, dependencias y configuración

```bash
sudo -u sgmega -H bash
cd /opt/SGMegaPrintLab/taller_impresoras

python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
pip install gunicorn

cd /opt/SGMegaPrintLab
cp .env.example .env
nano .env
chmod 600 .env
```

Contenido mínimo de `.env`:

```env
SECRET_KEY=pega-aqui-la-cadena-generada
FLASK_ENV=production
DATABASE_URL=sqlite:///taller.db
ADMIN_PASSWORD=una-clave-inicial-fuerte
TRUST_PROXY=1
LOG_LEVEL=INFO
LOG_TO_FILE=1
```

### 6.5. Migraciones y datos iniciales

```bash
cd /opt/SGMegaPrintLab/taller_impresoras
source venv/bin/activate

flask --app app db upgrade
flask --app app init-db
flask --app app db current      # debe mostrar 3c7e9a1b5d24 (head)
flask --app app db check        # no debe detectar migraciones pendientes
```

Si `init-db` generó una contraseña aleatoria, guárdala antes de cerrar la terminal.

> **Base legada creada antes de Alembic:** haz un respaldo y, solo si la estructura coincide con el esquema inicial, ejecuta `flask --app app db stamp 112a730df0d5` y después `flask --app app db upgrade`. Nunca uses `db.create_all()`.

### 6.6. Servicio systemd para Gunicorn

El repositorio incluye `deploy/sgmegaprintlab.service`. Cópialo y ajústalo si tu ruta o usuario no son `/opt/SGMegaPrintLab` y `sgmega`:

```bash
sudo cp deploy/sgmegaprintlab.service /etc/systemd/system/
```

Contenido de referencia:

```ini
[Unit]
Description=SGMegaPrintLab (Flask + Gunicorn)
After=network.target

[Service]
User=sgmega
Group=www-data
WorkingDirectory=/opt/SGMegaPrintLab/taller_impresoras
EnvironmentFile=/opt/SGMegaPrintLab/.env
Environment=FLASK_ENV=production
ExecStart=/opt/SGMegaPrintLab/taller_impresoras/venv/bin/gunicorn \
    --workers 2 \
    --bind 127.0.0.1:8000 \
    --timeout 120 \
    --error-logfile - \
    app:create_app()
Restart=on-failure
RestartSec=5
UMask=0027

[Install]
WantedBy=multi-user.target
```

Notas:

- Usa la **factory** `app:create_app()`, no el objeto global.
- Con 1 GB de RAM usa `--workers 2`; con 2 GB o más puedes probar `--workers 3`.
- `--timeout 120` da margen a PDFs, fotos y respaldos.
- `UMask=0027` hace que las fotos nuevas sean legibles por el grupo `www-data` (Nginx), sin abrirlas a todo el mundo.

Activa el servicio:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now sgmegaprintlab
sudo systemctl status sgmegaprintlab
sudo journalctl -u sgmegaprintlab -f
```

### 6.7. Nginx como proxy inverso

El repositorio incluye `deploy/nginx-sgmegaprintlab.conf`. Cópialo, cambia `server_name` y las rutas, y actívalo:

```bash
sudo cp deploy/nginx-sgmegaprintlab.conf /etc/nginx/sites-available/sgmegaprintlab
```

Contenido de referencia:

```nginx
server {
    listen 80;
    server_name taller.example.com;

    client_max_body_size 32M;

    # Archivos estáticos y fotos subidas
    location /static/ {
        alias /opt/SGMegaPrintLab/taller_impresoras/static/;
        expires 7d;
        add_header Cache-Control "public";
        access_log off;
    }

    # Salud para monitores, sin llenar logs
    location = /healthz {
        proxy_pass http://127.0.0.1:8000/healthz;
        access_log off;
    }

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Host $host;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 120s;
        proxy_send_timeout 120s;
        proxy_redirect off;
    }
}
```

Activa el sitio:

```bash
sudo ln -s /etc/nginx/sites-available/sgmegaprintlab /etc/nginx/sites-enabled/
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t
sudo systemctl reload nginx
```

Prueba interna:

```bash
curl -i http://127.0.0.1:8000/healthz
curl -i http://taller.example.com/healthz
```

### 6.8. HTTPS con Let's Encrypt

```bash
sudo apt install -y certbot python3-certbot-nginx
sudo certbot --nginx -d taller.example.com
```

Certbot configura Nginx y la renovación automática. Comprueba:

```bash
sudo certbot renew --dry-run
systemctl list-timers | grep certbot
```

> Sin HTTPS, `FLASK_ENV=production` no permite un login estable. No uses `production` sobre HTTP.

### 6.9. Permisos correctos

El usuario `sgmega` debe escribir en `instance/`, `backup/` y `logs/`. Nginx (`www-data`) debe leer `static/`.

```bash
cd /opt/SGMegaPrintLab/taller_impresoras

# Base de datos, respaldos y logs: solo el usuario de la app
sudo chown -R sgmega:sgmega instance backup logs
sudo chmod 750 instance logs
sudo chmod 700 backup
sudo chmod 640 instance/taller.db

# Estáticos y fotos: lectura para Nginx
sudo chown -R sgmega:www-data static
sudo chmod -R u=rwX,g=rX,o= static

# Configuración
sudo chown sgmega:sgmega /opt/SGMegaPrintLab/.env
sudo chmod 600 /opt/SGMegaPrintLab/.env
```

Si aparece `attempting to write a read-only database`, revisa que `instance/` sea escribible por `sgmega`.

### 6.10. Verificación final

```bash
# Servicio y logs
sudo systemctl status sgmegaprintlab
sudo journalctl -u sgmegaprintlab -n 50 --no-pager

# Salud
curl -sS https://taller.example.com/healthz

# Base y respaldo
cd /opt/SGMegaPrintLab/taller_impresoras
venv/bin/flask --app app diagnostico
venv/bin/flask --app app db current
venv/bin/flask --app app db check
```

Abre `https://taller.example.com`, inicia sesión, crea una orden de prueba y genera un respaldo desde el módulo **Respaldo**.

### 6.11. Programar respaldos y alertas

Copia las unidades de `deploy/` y ajusta rutas/usuario si no coinciden con `/opt/SGMegaPrintLab` y `sgmega`:

```bash
sudo cp deploy/sgmegaprintlab-*.service deploy/sgmegaprintlab-*.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now sgmegaprintlab-backup.timer
sudo systemctl enable --now sgmegaprintlab-alertas.timer
```

Comprueba:

```bash
systemctl list-timers 'sgmegaprintlab-*'
sudo systemctl start sgmegaprintlab-backup.service
sudo journalctl -u sgmegaprintlab-backup.service -n 50 --no-pager
```

Los detalles de instalación, recuperación y cron están en [`deploy/README.md`](deploy/README.md).

Alternativa con cron:

```cron
# Respaldo diario a las 02:30
30 2 * * * cd /opt/SGMegaPrintLab/taller_impresoras && venv/bin/flask --app app backup-auto --retener 30 >> /var/log/sgmegaprintlab-backup.log 2>&1

# Alertas diarias a las 07:00
0 7 * * * cd /opt/SGMegaPrintLab/taller_impresoras && venv/bin/flask --app app alertas >> /var/log/sgmegaprintlab-alertas.log 2>&1
```

### 6.12. Hosting compartido (cPanel, Plesk, etc.)

No es la vía recomendada. Solo funcionará si el proveedor ofrece:

- Python 3.10+ y un proceso WSGI persistente (Passenger, uWSGI o similar).
- Disco persistente y escribible para `instance/`, `backup/` y `static/uploads/`.
- Consola para ejecutar `flask db upgrade` y `flask init-db`.

Configura el punto de entrada WSGI en `app:create_app()`. Evita SQLite sobre almacenamiento de red o sistemas de archivos efímeros. Si el proveedor no garantiza escritura persistente, usa un VPS.

---

## 7. Actualizaciones y migraciones

### 7.1. Antes de actualizar

Haz un respaldo verificado y guarda también una copia de `.env` y de `static/uploads/`:

```bash
cd /opt/SGMegaPrintLab/taller_impresoras
venv/bin/flask --app app backup-auto --retener 30
```

El comando usa la API de respaldo de SQLite, así que la copia es consistente aunque la aplicación esté atendiendo peticiones.

### 7.2. Actualizar código y dependencias

```bash
cd /opt/SGMegaPrintLab
sudo -u sgmega git pull

cd taller_impresoras
source venv/bin/activate
pip install -r requirements.txt
```

Si el despliegue fue por ZIP, reemplaza el código **sin borrar** `instance/`, `.env`, `backup/` ni `static/uploads/`.

### 7.3. Aplicar migraciones y reiniciar

```bash
cd /opt/SGMegaPrintLab/taller_impresoras
source venv/bin/activate

flask --app app db upgrade
flask --app app init-db          # idempotente; añade datos nuevos si hacen falta
flask --app app db check

sudo systemctl restart sgmegaprintlab
sudo systemctl status sgmegaprintlab
```

### 7.4. Reglas de oro

- El esquema **solo** se gestiona con `flask db upgrade` (Alembic).
- **Nunca** uses `db.create_all()` ni crees tablas a mano.
- **Nunca** borres `instance/taller.db` para “arreglar” un error.
- Si restauras un respaldo antiguo, vuelve a ejecutar `flask db upgrade`.
- Si algo falla, detén el servicio, restaura el respaldo y vuelve a la versión anterior del código.

### 7.5. Para desarrolladores

```bash
flask --app app db migrate -m "descripcion del cambio"
flask --app app db upgrade
flask --app app db current
```

Entrega siempre la carpeta `migrations/` junto con el código.

---

## 8. Respaldos y restauración

### 8.1. Qué respaldar

- `taller_impresoras/instance/taller.db` — base de datos.
- `taller_impresoras/static/uploads/` — fotos de recepción/entrega.
- `.env` — configuración y `SECRET_KEY`.
- `taller_impresoras/backup/` — respaldos internos, si quieres conservarlos.

### 8.2. Desde la interfaz

1. Menú lateral → **Respaldo**.
2. **Crear Respaldo**.
3. Se genera `taller_backup_YYYYMMDD_HHMMSS.db` en `backup/`.
4. Se verifica con `PRAGMA integrity_check`.
5. Copia el archivo a un USB o a otro equipo.

### 8.3. Desde la terminal

```bash
cd /opt/SGMegaPrintLab/taller_impresoras
venv/bin/flask --app app backup-auto --retener 30
```

Crea `taller_auto_backup_*.db` verificados y rota solo los automáticos. Los manuales no se rotan.

### 8.4. Restaurar

Desde la interfaz: **Respaldo → Restaurar Respaldo**. El sistema valida, crea un respaldo de seguridad y revierte si la verificación falla.

Desde consola, con la aplicación detenida:

```bash
sudo systemctl stop sgmegaprintlab

cd /opt/SGMegaPrintLab/taller_impresoras
venv/bin/flask --app app restaurar backup/taller_auto_backup_YYYYMMDD_HHMMSS.db --si

sudo systemctl start sgmegaprintlab
```

Sin `--si`, pide confirmación. **Reinicia siempre** la aplicación después de restaurar.

### 8.5. Frecuencia recomendada

- Respaldo automático diario (systemd o cron).
- Respaldo manual antes de cada actualización.
- Copia externa semanal (USB, disco aparte o servidor distinto).
- Prueba de restauración al menos una vez al mes.

---

## 9. Monitoreo y alertas

- **`GET /healthz`**: público, responde `200` con `"status": "ok"` si la base y el disco están bien, o `503` con `"status": "error"` si hay un fallo crítico. Incluye `checks`, `disco_libre_mb` y `respaldo_dias`, sin datos internos.
- **`flask --app app diagnostico`**: base, disco y antigüedad del respaldo.
- **`flask --app app alertas`**: stock bajo, contratos próximos y respaldo vencido; sale con código 1 si hay algo pendiente.
- **Logs**: consola y `taller_impresoras/logs/app.log` (rotación 5 MB × 5).
- **Systemd**: `journalctl -u sgmegaprintlab -f`.
- **Nginx**: `/var/log/nginx/access.log` y `/var/log/nginx/error.log`.

Un monitor externo puede consultar `/healthz` cada minuto. La app no registra esas peticiones para no inundar el log.

---

## 10. Seguridad

Checklist mínimo para producción:

- [ ] `SECRET_KEY` aleatoria, larga y distinta de la de ejemplo.
- [ ] `.env` con permisos `600` y fuera de Git.
- [ ] `FLASK_ENV=production`.
- [ ] HTTPS obligatorio (Let's Encrypt o certificado interno).
- [ ] `TRUST_PROXY=1` **solo** detrás de Nginx/Caddy.
- [ ] Gunicorn escuchando en `127.0.0.1`, nunca en `0.0.0.0` público.
- [ ] Firewall: solo SSH, HTTP y HTTPS.
- [ ] Contraseña de `admin` cambiada tras el primer acceso.
- [ ] Respaldos fuera del servidor y con acceso restringido.
- [ ] `instance/`, `backup/` y `.env` sin lectura pública.
- [ ] `static/uploads/` es público por URL: no subir material sensible.
- [ ] Revisar `journalctl` y los logs tras cada actualización.
- [ ] Rotar `SECRET_KEY` y contraseñas si alguna vez estuvieron expuestas.

La aplicación incluye CSRF global, CSP con nonce, `X-Frame-Options`, `no-store` en HTML privado, rate limiting de login, validación de subidas por magic bytes, auditoría y máquina de estados. Los detalles están en [`SECURITY.md`](SECURITY.md).

### 10.1. Si sospechas que un secreto se filtró

1. Genera una nueva `SECRET_KEY`.
2. Cambia la contraseña de `admin` y de cualquier usuario afectado.
3. Reinicia la aplicación (las sesiones anteriores quedan invalidadas).
4. Revisa `audit_log`, logs y accesos recientes.
5. Si el repositorio fue público, rota también credenciales de correo, Telegram, bases externas o túneles.

---

## 11. Solución de problemas

| Síntoma | Causa probable | Solución |
|---|---|---|
| `RuntimeError: SECRET_KEY no configurada o demasiado débil` | `.env` ausente, vacío o con clave de ejemplo | Genera una clave, ponla en `.env` y verifica que la app la lea. |
| `La base de datos aún no tiene esquema` | Ejecutaste `init-db` antes de migrar | `flask --app app db upgrade` y luego `flask --app app init-db`. |
| `attempting to write a read-only database` | Permisos de `instance/` | `chown -R sgmega:sgmega instance` y `chmod 750 instance`. |
| Login que “no recuerda” la sesión | `production` sobre HTTP o proxy mal configurado | Usa HTTPS, `TRUST_PROXY=1` y `X-Forwarded-Proto`. |
| `502 Bad Gateway` | Gunicorn caído o socket incorrecto | `systemctl status sgmegaprintlab`, `journalctl -u sgmegaprintlab`, revisa `--bind`. |
| `413 Request Entity Too Large` | Nginx limita el cuerpo | `client_max_body_size 32M` y recarga Nginx. |
| `/static/...` da 404 | Ruta del `alias` o permisos | Revisa la ruta y que `www-data` pueda leer `static/`. |
| `flask: command not found` | Venv no activado | Usa `venv/bin/flask` o activa el entorno. |
| `Could not locate a migrations folder` | Comando ejecutado desde la raíz | `cd taller_impresoras` antes de `flask --app app ...`. |
| `database is locked` | Demasiados workers o transacción larga | Reduce workers, evita NFS/SMB y revisa procesos. |
| `no such table` | Migraciones pendientes o BD incorrecta | `flask --app app db upgrade`; verifica `DATABASE_URL`. |
| `Permission denied` al subir fotos o respaldar | Dueño/permisos de `static/uploads` o `backup` | Ajusta `chown`/`chmod` como en 6.9. |
| Puerto 5000 ocupado | Otra app lo usa | Cambia `FLASK_PORT` o el `--bind` de Gunicorn. |
| `CSRF token missing` | Cookies bloqueadas o HTTPS/proxy mal configurado | Revisa HTTPS, `TRUST_PROXY`, cookies y reloj del servidor. |
| PDF o CSV con error 500 | Fuente, permisos o datos | Revisa `journalctl` y `logs/app.log`; no borres la BD. |
| Perdiste la contraseña de admin | — | `flask --app app crear-usuario ...` o restablece con un script en consola. |
| `flask db upgrade` falla en BD antigua | BD legada sin `alembic_version` | Respalda y usa `flask --app app db stamp 112a730df0d5` solo si corresponde. |

### 11.1. Restablecer la contraseña de admin

```bash
cd /opt/SGMegaPrintLab/taller_impresoras
source venv/bin/activate
flask --app app crear-usuario --nombre "Admin" --usuario admin2 --rol administrador
```

O desde Python:

```bash
venv/bin/python - <<'PY'
from app import create_app
from services.extensions import db
from models import Usuario

app = create_app()
with app.app_context():
    user = Usuario.query.filter_by(usuario='admin').first()
    user.set_password('NuevaClaveFuerte123')
    db.session.commit()
    print('Contraseña actualizada')
PY
```

---

## 12. Comandos de referencia

Ejecutar desde `taller_impresoras/` con el venv activado (o usando `venv/bin/flask`).

### 12.1. Instalación y base de datos

| Comando | Uso |
|---|---|
| `flask --app app db upgrade` | Aplica migraciones pendientes. |
| `flask --app app db current` | Muestra la revisión actual (cabeza: `3c7e9a1b5d24`). |
| `flask --app app db check` | Comprueba si faltan migraciones. |
| `flask --app app db history` | Historial de revisiones. |
| `flask --app app db stamp 112a730df0d5` | Adopta una BD legada concreta (con respaldo previo). |
| `flask --app app db migrate -m "cambio"` | Genera una migración (solo desarrollo). |
| `flask --app app init-db` | Crea admin, configuración y técnico inicial. No crea tablas. |
| `flask --app app crear-usuario --nombre N --usuario U --rol R` | Crea un usuario desde consola. |

### 12.2. Arranque

| Comando | Uso |
|---|---|
| `python app.py` | Servidor local de desarrollo en `127.0.0.1:5000`. |
| `flask --app app run` | Alternativa de desarrollo. |
| `venv/bin/gunicorn --workers 2 --bind 127.0.0.1:8000 --timeout 120 app:create_app()` | Producción Linux. |
| `waitress-serve --listen=0.0.0.0:8000 --call app:create_app` | Opcional en Windows (requiere `pip install waitress`). |
| `sudo systemctl restart sgmegaprintlab` | Reinicia el servicio. |

### 12.3. Respaldos y mantenimiento

| Comando | Uso |
|---|---|
| `flask --app app backup-auto --retener 30` | Respaldo verificado + rotación. |
| `flask --app app restaurar ARCHIVO --si` | Restaura con respaldo previo y reversión. |
| `flask --app app diagnostico` | Salud de base, disco y respaldo. |
| `flask --app app alertas` | Stock, contratos y respaldo vencido. |
| `flask --app app purge-audit-log --dias 365 --si` | Purga auditoría antigua. |
| `flask --app app purge-login-intentos --dias 2` | Purga intentos de login antiguos. |
| `flask --app app fix-dates --dry-run` | Revisa fechas históricas sin cambiarlas. |

### 12.4. Desarrollo

| Comando | Uso |
|---|---|
| `pip install -r requirements-dev.txt` | Dependencias de desarrollo. |
| `pytest` | Suite completa. |
| `ruff check .` | Lint. |
| `git diff --check` | Espacios finales y errores de diff. |

---

## 13. Estructura del proyecto

```text
SGMegaPrintLab/
├── .env.example                 # Plantilla de configuración
├── .gitignore
├── README.md                    # Esta guía
├── SECURITY.md                  # Políticas y changelog de seguridad
├── CONTINUACION.md              # Traspaso y plan de fases
├── DESPLEGAR.md                 # Guía histórica (usar README)
├── deploy/                      # Servicio, Nginx, timers y cron
│   ├── README.md
│   ├── sgmegaprintlab.service
│   ├── nginx-sgmegaprintlab.conf
│   ├── sgmegaprintlab-backup.service
│   ├── sgmegaprintlab-backup.timer
│   ├── sgmegaprintlab-alertas.service
│   └── sgmegaprintlab-alertas.timer
└── taller_impresoras/
    ├── app.py                   # Factory create_app + CLI
    ├── models.py                # Modelos, auditoría y fechas
    ├── requirements.txt
    ├── requirements-dev.txt
    ├── install.sh / install.bat
    ├── config/                  # Development / Production / Testing
    ├── services/                # Backups, salud, fotos, PDF, dashboard
    ├── migrations/              # Alembic (esquema versionado)
    ├── routes/                  # Blueprints por módulo
    ├── static/                  # CSS, JS, fuentes, iconos, uploads
    ├── templates/               # Jinja2
    ├── tests/                   # Suite pytest
    ├── instance/                # SQLite (no versionado)
    ├── backup/                  # Respaldos (no versionado)
    └── logs/                    # app.log rotativo (no versionado)
```

Archivos que **nunca** deben subirse a Git: `.env`, `instance/`, `backup/`, `logs/`, `static/uploads/` y las transcripciones de sesión.

---

## 14. Módulos y características

| Característica | Descripción |
|---|---|
| 🌐 **100 % offline** | No requiere Internet para operar. |
| 💾 **Bajos recursos** | Funciona en equipos con 1–4 GB de RAM. |
| 🗄️ **SQLite** | Base portable; respaldar = copiar un archivo. |
| 🔐 **Seguridad** | CSRF, CSP con nonce, rate limiting, sesiones protegidas y auditoría. |
| 💰 **CUP** | Precios y reportes en pesos cubanos. |
| 📊 **CSV/PDF** | Exportaciones y recibos con `fpdf2`. |
| 📱 **PWA** | Instalable en móviles; Service Worker para interfaz offline. |
| 🧾 **Auditoría** | Registro de altas, ediciones y bajas; purga solo por CLI. |

Módulos principales:

- **Panel**: órdenes activas, stock bajo, ingresos, gráficos y alertas.
- **Órdenes**: numeración automática, estados, técnicos, piezas, garantías y reingresos.
- **Clientes y dispositivos**: historial, clasificación y búsqueda. Tipos de cliente:
  - `TCP` — Trabajador por Cuenta Propia
  - `Mypyme` — Micro, pequeña y mediana empresa
  - `PDL` — Proyecto de Desarrollo Local
  - `Empresa Estatal`
  - `CNA` — Cooperativa No Agropecuaria
  - `CPA` — Cooperativa de Producción Agropecuaria
  - `Persona natural`
- **Inventario**: stock, mínimos, movimientos, categorías y proveedores.
- **Técnicos**: asignación, carga y costo por hora.
- **Reportes**: ingresos, órdenes, piezas, clientes, gastos y tributos.
- **Contratos**: frecuencias, próximas visitas y registro de mantenimientos.
- **Usuarios**: roles administrador, técnico, proveedor y cliente.
- **Respaldo**: creación, verificación, restauración y rotación.
- **Auditoría**: bitácora inmutable desde la interfaz.
- **Fotos**: recepción/entrega, vista “antes/después”, validación por magic bytes.
- **Ayuda contextual**: documentación integrada por módulo.
- **PWA**: manifest, Service Worker e interfaz responsive.

---

## 15. Desarrollo y CI

```bash
cd taller_impresoras
python3 -m venv venv
source venv/bin/activate
pip install -r requirements-dev.txt

pytest
ruff check .
```

El workflow de GitHub Actions ejecuta `ruff` y `pytest` en Python 3.10 y 3.11 para cada rama y pull request.

Para cambios de esquema:

```bash
flask --app app db migrate -m "descripcion del cambio"
flask --app app db upgrade
```

No edites migraciones ya aplicadas en producción. Crea una nueva revisión.

---

## 16. Licencia

Sistema desarrollado para **uso interno** de talleres independientes en Cuba.

---

<div align="center">

**Hecho con ❤️ para los talleres cubanos · 2026**

</div>
