# Despliegue operativo (systemd)

Estos archivos programan el respaldo verificado y el chequeo de alertas sin
depender de que alguien se acuerde de ejecutarlos.

## 1. Ajustar rutas y usuario

Edita los `.service` y cambia:

- `/opt/SGMegaPrintLab` por la ruta real del proyecto.
- `sgmega` por el usuario del sistema que ejecuta la aplicación.
- `--retener 30` si quieres otra retención de respaldos.

## 2. Instalar los timers

```bash
sudo cp deploy/sgmegaprintlab-*.service deploy/sgmegaprintlab-*.timer /etc/systemd/system/
sudo systemctl daemon-reload

sudo systemctl enable --now sgmegaprintlab-backup.timer
sudo systemctl enable --now sgmegaprintlab-alertas.timer
```

## 3. Comprobar

```bash
# Ver la próxima ejecución
systemctl list-timers 'sgmegaprintlab-*'

# Ejecutar ahora y ver la salida
sudo systemctl start sgmegaprintlab-backup.service
sudo journalctl -u sgmegaprintlab-backup.service -n 50 --no-pager

sudo systemctl start sgmegaprintlab-alertas.service
sudo journalctl -u sgmegaprintlab-alertas.service -n 50 --no-pager
```

## Alternativa con cron

```cron
# Respaldo diario a las 02:30
30 2 * * * cd /opt/SGMegaPrintLab/taller_impresoras && venv/bin/flask --app app backup-auto --retener 30 >> /var/log/sgmegaprintlab-backup.log 2>&1

# Alertas cada día a las 07:00 (falla con código 1 si hay algo que revisar)
0 7 * * * cd /opt/SGMegaPrintLab/taller_impresoras && venv/bin/flask --app app alertas >> /var/log/sgmegaprintlab-alertas.log 2>&1
```

## Recuperación desde consola

Si la interfaz web no está disponible, restaura el último respaldo desde la
terminal. El comando valida el archivo, crea un respaldo de seguridad de la
base actual y revierte solo si la restauración no supera la verificación:

```bash
sudo systemctl stop sgmegaprintlab.service   # si usas un servicio para la app
cd /opt/SGMegaPrintLab/taller_impresoras
venv/bin/flask --app app restaurar backup/taller_auto_backup_YYYYMMDD_HHMMSS.db --si
sudo systemctl start sgmegaprintlab.service
```

Sin `--si`, pide confirmación interactiva. Después de restaurar, reinicia la
aplicación para descartar conexiones en caché.

## Monitoreo HTTP

La aplicación expone `GET /healthz` sin autenticación:

- `200` y `{"status": "ok"}` si la base y el disco están bien.
- `503` y `{"status": "error"}` si falla algo crítico.

No requiere sesión y no registra cada petición en `logs/app.log` para no
inundar el archivo si se consulta cada pocos segundos.
