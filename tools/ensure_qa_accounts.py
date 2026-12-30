#!/usr/bin/env python3
"""Crea cuentas QA idempotentes para los cinco roles de SGMegaPrintLab.

Las credenciales se guardan únicamente en .qa/credentials.json (permisos 0600).
No elimina ni modifica cuentas, clientes o técnicos existentes.
"""
import json
import os
import secrets
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP_DIR = ROOT / 'taller_impresoras'
CREDENTIALS = ROOT / '.qa' / 'credentials.json'

import sys
sys.path.insert(0, str(APP_DIR))
from app import create_app
from services.extensions import db
from models import Usuario, Cliente, Tecnico

ACCOUNTS = [
    ('qa_admin', 'Cuenta QA Administrador', 'administrador'),
    ('qa_tecnico', 'Cuenta QA Técnico', 'tecnico'),
    ('qa_recepcion', 'Cuenta QA Recepción', 'recepcion'),
    ('qa_proveedor', 'Cuenta QA Proveedor', 'proveedor'),
    ('qa_cliente', 'Cuenta QA Cliente', 'cliente'),
]


def main():
    CREDENTIALS.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chmod(CREDENTIALS.parent, 0o700)
    saved = {}
    if CREDENTIALS.exists():
        saved = json.loads(CREDENTIALS.read_text(encoding='utf-8')).get('accounts', {})

    app = create_app('development')
    with app.app_context():
        created = []
        for username, display_name, role in ACCOUNTS:
            user = Usuario.query.filter_by(usuario=username).first()
            if user is None:
                password = saved.get(username, {}).get('password') or secrets.token_urlsafe(18)
                user = Usuario(nombre=display_name, usuario=username, rol=role, activo=1)
                user.set_password(password)
                if role == 'tecnico':
                    technician = Tecnico.query.filter_by(nombre='QA - Técnico de pruebas').first()
                    if technician is None:
                        technician = Tecnico(nombre='QA - Técnico de pruebas', especialidad='Pruebas funcionales QA', activo=1)
                        db.session.add(technician)
                        db.session.flush()
                    user.tecnico_id = technician.id
                elif role == 'cliente':
                    customer = Cliente.query.filter_by(nombre='QA - Cliente de pruebas').first()
                    if customer is None:
                        customer = Cliente(nombre='QA - Cliente de pruebas', telefono='00000000', direccion='Registro ficticio para QA', tipo_cliente='Mypyme', activo=1)
                        db.session.add(customer)
                        db.session.flush()
                    user.cliente_id = customer.id
                db.session.add(user)
                saved[username] = {'password': password, 'role': role, 'display_name': display_name}
                created.append(username)
            else:
                entry = saved.get(username)
                if not entry or not entry.get('password'):
                    raise RuntimeError(f'{username} ya existe, pero no hay credencial local; no se modificó.')
                if user.rol != role or user.activo != 1:
                    raise RuntimeError(f'{username} existe con rol/estado inesperado; no se modificó.')
        db.session.commit()

    payload = {'purpose': 'Cuentas locales de prueba SGMegaPrintLab; no usar en producción.', 'base_url': 'http://127.0.0.1:5000', 'accounts': saved}
    temp = CREDENTIALS.with_suffix('.tmp')
    fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, 'w', encoding='utf-8') as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
        handle.write('\n')
    os.replace(temp, CREDENTIALS)
    os.chmod(CREDENTIALS, 0o600)
    print('QA accounts ready:', ', '.join(name for name, _, _ in ACCOUNTS))
    print('Created:', ', '.join(created) if created else 'none (already provisioned)')
    print('Credentials file:', CREDENTIALS)
    print('File mode: 0600; excluded from Git')

if __name__ == '__main__':
    main()
