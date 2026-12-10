"""Fixtures comunes para la suite de pruebas de SGMegaPrintLab."""
import os
import sys

# Permite importar app/models aunque pytest se ejecute desde la raíz.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest

from app import create_app
from services.extensions import db as _db


@pytest.fixture()
def app():
    app = create_app('testing')
    with app.app_context():
        _db.create_all()
        yield app
        _db.session.remove()
        _db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def admin(app):
    from models import Usuario
    with app.app_context():
        usuario = Usuario(nombre='Admin', usuario='admin',
                          rol='administrador', activo=1)
        usuario.set_password('Admin1234')
        _db.session.add(usuario)
        _db.session.commit()
        return usuario.id


@pytest.fixture()
def logged_client(client, admin):
    client.post('/login', data={'usuario': 'admin', 'password': 'Admin1234'})
    return client


@pytest.fixture()
def base_data(app):
    """Crea cliente, técnico, pieza y una orden en estado Recibido."""
    from datetime import date
    from models import Cliente, Tecnico, Pieza, Orden
    with app.app_context():
        cliente = Cliente(nombre='Cliente Uno', tipo_cliente='Persona natural', activo=1)
        tecnico = Tecnico(nombre='Tecnico Uno', activo=1)
        pieza = Pieza(nombre='Toner', cantidad=10, cantidad_minima=1,
                      precio_costo=5, precio_venta=10, unidad='unidad')
        _db.session.add_all([cliente, tecnico, pieza])
        _db.session.commit()
        orden = Orden(numero_orden='OT-26-0001', cliente_id=cliente.id,
                      problema_reportado='No imprime', estado='Recibido',
                      fecha_entrada=date.today())
        _db.session.add(orden)
        _db.session.commit()
        return {
            'cliente_id': cliente.id,
            'tecnico_id': tecnico.id,
            'pieza_id': pieza.id,
            'orden_id': orden.id,
        }
