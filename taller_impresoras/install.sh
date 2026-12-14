#!/bin/bash
# Script de instalacion para Linux
# Sistema de Gestion para Taller de Impresoras
# Adaptado a la realidad cubana - Junio 2026

echo "============================================"
echo "  Instalador del Sistema de Taller"
echo "  Adaptado a la realidad cubana"
echo "============================================"
echo ""

# Verificar Python
if ! command -v python3 &> /dev/null; then
    echo "ERROR: Python3 no esta instalado"
    echo "Por favor instale Python 3.10 o superior:"
    echo "  Ubuntu/Debian: sudo apt install python3 python3-pip python3-venv"
    echo "  Fedora: sudo dnf install python3 python3-pip"
    exit 1
fi

echo "[OK] Python encontrado: $(python3 --version)"
echo ""

# Crear entorno virtual si no existe
if [ ! -d "venv" ]; then
    echo "Creando entorno virtual..."
    python3 -m venv venv
    if [ $? -ne 0 ]; then
        echo "ERROR: No se pudo crear el entorno virtual"
        exit 1
    fi
    echo "[OK] Entorno virtual creado"
else
    echo "[OK] Entorno virtual ya existe"
fi
echo ""

# Activar entorno virtual e instalar dependencias
echo "Instalando dependencias..."
source venv/bin/activate
pip install --upgrade pip

# Instalar dependencias de Python (fpdf2 es Python puro: no requiere
# dependencias nativas del sistema operativo como libpango/cairo)
pip install -r requirements.txt
if [ $? -ne 0 ]; then
    echo "ERROR: No se pudieron instalar las dependencias"
    exit 1
fi
echo "[OK] Dependencias instaladas"
echo ""

# ------------------------------------------------------------------
# Actualizar el esquema de la base de datos con Flask-Migrate (Alembic)
# Crea las tablas si es una instalacion nueva, o aplica solo los cambios
# pendientes si el taller ya tenia datos (NUNCA borra informacion).
# ------------------------------------------------------------------
echo "Actualizando esquema de la base de datos (flask db upgrade)..."
export FLASK_APP=app.py
flask db upgrade
if [ $? -ne 0 ]; then
    echo "ERROR: No se pudo actualizar el esquema de la base de datos."
    echo "Revise que exista el directorio migrations/ y que DATABASE_URL sea valido."
    echo "Si es una BD legada sin tabla alembic_version, ejecute primero:"
    echo "  flask db stamp 112a730df0d5 && flask db upgrade"
    exit 1
fi
echo "[OK] Base de datos al ultimo esquema"
echo ""

# Datos iniciales: usuario admin y configuraciones por defecto
# (init-db ya NO crea tablas; es idempotente y no toca datos existentes)
echo "Creando datos iniciales (admin y configuraciones)..."
flask init-db
if [ $? -ne 0 ]; then
    echo "ADVERTENCIA: No se pudieron crear los datos iniciales."
    echo "Puede ejecutarlos manualmente despues con: flask init-db"
else
    echo "[OK] Datos iniciales listos"
fi
echo ""

# Dar permisos de ejecución
chmod +x install.sh

echo "============================================"
echo "  INSTALACION COMPLETADA EXITOSAMENTE"
echo "============================================"
echo ""
echo "Para iniciar el sistema:"
echo "  1. Active el entorno virtual: source venv/bin/activate"
echo "  2. Ejecute: python app.py"
echo "  3. Abra su navegador en: http://localhost:5000"
echo ""
echo "Usuario por defecto: admin"
echo "Contrasena: la generada durante la instalacion (se mostro una sola vez)"
echo "            o la definida en ADMIN_PASSWORD dentro de .env."
echo "Cambiela tras el primer acceso."
echo ""
