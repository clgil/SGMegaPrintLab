# Despliegue operativo (systemd + Nginx)

Esta carpeta contiene los artefactos para ejecutar SGMegaPrintLab como
servicio en un servidor Linux y programar las tareas de mantenimiento sin
depender de que alguien se acuerde de lanzarlas.

La guía completa de instalación, configuración y seguridad está en el
[`README.md`](../README.md). Este documento solo cubre el despliegue
operativo y asume que el proyecto ya está en `/opt/SGMegaPrintLab`, con su
`venv`, su `.env` y la base migrada.

## Archivos incluidos

| Archivo | Uso |
|---|---|
| `sgmegaprintlab.service` | Gunicorn escuchando en `127.0.0.1:8000`. |
| `nginx-sgmegaprintlab.conf` | Proxy inverso, estáticos y `/healthz`. |
| `sgmegaprintlab-backup.service` / `.timer` | Respaldo verificado diario de SQLite. |
| `sgmegaprintlab-alertas.service` / `.timer` | Alertas de stock, contratos y respaldo vencido. |

## 1. Ajustar rutas y usuario

En todos los `.service` y en el `.conf` cambia, si no coinciden con tu
instalación:

- `/opt/SGMegaPrintLab` por la ruta real del proyecto.
- `sgmega` por el usuario del sistema que ejecuta la aplicación.
- `taller.example.com` por tu dominio o IP en el archivo de Nginx.
- `--retener 30` si quieres otra retención de respaldos.

El grupo `www-data` se usa para que Nginx pueda leer `static/` y las fotos
subidas. Si tu distribución usa otro grupo para Nginx, ajústalo en el
`.service` y en los permisos del README principal.

## 2. Instalar el servicio de la aplicación

```bash
sudo cp deploy/sgmegaprintlab.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now sgmegaprintlab.service
sudo systemctl status sgmegaprintlab.service
```

Comprueba el arranque:

```bash
sudo journalctl -u sgmegaprintlab.service -n 50 --no-pager
curl -i http://127.0.0.1:8000/healthz
```

El servicio usa la factory `app:create_app()` y lee `/opt/SGMegaPrintLab/.env`.
No expongas el puerto `8000`: debe quedar solo en `127.0.0.1`.

## 3. Instalar Nginx

```bash
sudo cp deploy/nginx-sgmegaprintlab.conf /etc/nginx/sites-available/sgmegaprintlab
sudo ln -s /etc/nginx/sites-available/sgmegaprintlab /etc/nginx/sites-enabled/
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t
sudo systemctl reload nginx
```

Después configura HTTPS:

```bash
sudo apt install -y certbot python3-certbot-nginx
sudo certbot --nginx -d taller.example.com
sudo certbot renew --dry-run
```

En `FLASK_ENV=production` las cookies son `Secure`: sin HTTPS el login no
persistirá. Mantén `TRUST_PROXY=1` en `.env` para que la app lea
`X-Forwarded-Proto` y `X-Forwarded-For`.

## 4. Instalar los timers

```bash
sudo cp deploy/sgmegaprintlab-*.service deploy/sgmegaprintlab-*.timer /etc/systemd/system/
sudo systemctl daemon-reload

sudo systemctl enable --now sgmegaprintlab-backup.timer
sudo systemctl enable --now sgmegaprintlab-alertas.timer
```

## 5. Comprobar

```bash
# Ver la próxima ejecución
systemctl list-timers 'sgmegaprintlab-*'

# Ejecutar ahora y ver la salida
sudo systemctl start sgmegaprintlab-backup.service
sudo journalctl -u sgmegaprintlab-backup.service -n 50 --no-pager

sudo systemctl start sgmegaprintlab-alertas.service
sudo journalctl -u sgmegaprintlab-alertas.service -n 50 --no-pager
```

`alertas` sale con código 1 si hay algo pendiente. Eso es intencionado: sirve
para que un monitor externo lo detecte. Si lo ejecutas a mano, revisa la
salida antes de interpretar el código como un fallo del servicio.

## Alternativa con cron

```cron
# Respaldo diario a las 02:30
30 2 * * * cd /opt/SGMegaPrintLab/taller_impresoras && venv/bin/flask --app app backup-auto --retener 30 >> /var/log/sgmegaprintlab-backup.log 2>&1

# Alertas cada día a las 07:00 (falla con código 1 si hay algo que revisar)
0 7 * * * cd /opt/SGMegaPrintLab/taller_impresoras && venv/bin/flask --app app alertas >> /var/log/sgmegaprintlab-alertas.log 2>&1
```

No instales a la vez los timers y las entradas de cron: duplicarías respaldos
y alertas.

## Recuperación desde consola

Si la interfaz web no está disponible, restaura el último respaldo desde la
terminal. El comando valida el archivo, crea un respaldo de seguridad de la
base actual y revierte solo si la restauración no supera la verificación:

```bash
sudo systemctl stop sgmegaprintlab.service
cd /opt/SGMegaPrintLab/taller_impresoras
venv/bin/flask --app app restaurar backup/taller_auto_backup_YYYYMMDD_HHMMSS.db --si
sudo systemctl start sgmegaprintlab.service
```

Sin `--si`, pide confirmación interactiva. Después de restaurar, reinicia la
aplicación para descartar conexiones en caché. Si el respaldo es anterior a la
última migración, ejecuta `flask --app app db upgrade` antes de arrancar.

## Monitoreo HTTP

La aplicación expone `GET /healthz` sin autenticación:

- `200` con `"status": "ok"` si la base y el disco están bien.
- `503` con `"status": "error"` si falla algo crítico.

También devuelve `checks`, `disco_libre_mb` y `respaldo_dias`. No requiere
sesión y la petición no se registra en `logs/app.log` para no inundar el
archivo si se consulta cada pocos segundos.

## Orden recomendado tras un reinicio del servidor

1. `sgmegaprintlab.service` arranca Gunicorn y Nginx sirve el proxy.
2. `sgmegaprintlab-backup.timer` y `sgmegaprintlab-alertas.timer` quedan
   programados y se recuperan con `Persistent=true` si el equipo estuvo
   apagado.
3. Verifica `curl -fsS https://tu-dominio/healthz` y
   `systemctl list-timers 'sgmegaprintlab-*'`.
