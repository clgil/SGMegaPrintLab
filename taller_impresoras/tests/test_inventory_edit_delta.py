"""Regresión: editar una orden solo debe mover el delta real de inventario."""
from models import OrdenPieza, MovimientoInventario, Pieza, Orden
from services.inventario_service import actualizar_piezas_orden
from services.extensions import db


def test_editar_orden_sin_cambios_no_crea_movimientos(app, base_data):
    with app.app_context():
        orden = db.session.get(Orden, base_data['orden_id'])
        pieza = db.session.get(Pieza, base_data['pieza_id'])
        pieza.cantidad = 8  # Dos unidades ya consumidas por la orden.
        orden.piezas_usadas.append(OrdenPieza(
            pieza_id=pieza.id, cantidad=2, precio_unitario=10))
        db.session.commit()
        antes = MovimientoInventario.query.filter_by(orden_id=orden.id).count()

        total = actualizar_piezas_orden(orden, [(pieza.id, 2, 10)])
        db.session.commit()

        assert total == 20
        assert pieza.cantidad == 8
        assert MovimientoInventario.query.filter_by(orden_id=orden.id).count() == antes
        assert len(orden.piezas_usadas) == 1


def test_editar_orden_registra_solo_diferencia_de_cantidad(app, base_data):
    with app.app_context():
        orden = db.session.get(Orden, base_data['orden_id'])
        pieza = db.session.get(Pieza, base_data['pieza_id'])
        pieza.cantidad = 8
        orden.piezas_usadas.append(OrdenPieza(
            pieza_id=pieza.id, cantidad=2, precio_unitario=10))
        db.session.commit()
        antes = MovimientoInventario.query.filter_by(orden_id=orden.id).count()

        actualizar_piezas_orden(orden, [(pieza.id, 3, 10)])
        db.session.commit()

        assert pieza.cantidad == 7
        movimientos = MovimientoInventario.query.filter_by(
            orden_id=orden.id).all()
        assert len(movimientos) == antes + 1
        assert movimientos[-1].tipo == 'salida'
        assert movimientos[-1].cantidad == 1


def test_reducir_piezas_devuelve_solo_diferencia(app, base_data):
    with app.app_context():
        orden = db.session.get(Orden, base_data['orden_id'])
        pieza = db.session.get(Pieza, base_data['pieza_id'])
        pieza.cantidad = 8
        orden.piezas_usadas.append(OrdenPieza(
            pieza_id=pieza.id, cantidad=2, precio_unitario=10))
        db.session.commit()

        actualizar_piezas_orden(orden, [(pieza.id, 1, 10)])
        db.session.commit()

        assert pieza.cantidad == 9
        movimiento = MovimientoInventario.query.filter_by(orden_id=orden.id).one()
        assert movimiento.tipo == 'entrada'
        assert movimiento.cantidad == 1
