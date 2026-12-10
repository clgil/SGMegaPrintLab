"""Pruebas de los agregados financieros del dashboard."""
from datetime import date, datetime

from services.dashboard_service import DashboardService
from services.extensions import db as _db


def _preparar(app):
    from models import Cliente, Orden, OrdenPieza, Pieza
    with app.app_context():
        cliente = Cliente(nombre='Cliente', tipo_cliente='Persona natural',
                          activo=1)
        pieza = Pieza(nombre='Toner', cantidad=10, cantidad_minima=1,
                      precio_costo=5, precio_venta=10, unidad='unidad')
        _db.session.add_all([cliente, pieza])
        _db.session.commit()

        orden = Orden(numero_orden='OT-26-0100', cliente_id=cliente.id,
                      problema_reportado='Falla', estado='Entregado',
                      fecha_entrada=date(2026, 1, 2),
                      fecha_entrega=date(2026, 1, 10),
                      costo_total=100)
        _db.session.add(orden)
        _db.session.commit()

        _db.session.add(OrdenPieza(orden_id=orden.id, pieza_id=pieza.id,
                                   cantidad=2, precio_unitario=10))
        _db.session.commit()
        return {'cliente_id': cliente.id, 'pieza_id': pieza.id,
                'orden_id': orden.id}


def test_agregados_financieros_en_sql(app):
    _preparar(app)
    with app.app_context():
        stats = DashboardService.obtener_estadisticas_administrador(
            '2026-01-01', '2026-01-31',
            datetime(2026, 1, 1), datetime(2026, 1, 31, 23, 59, 59))

        assert stats['ingresos_brutos'] == 100
        # 2 unidades x costo 5 = 10 de inversión en piezas.
        assert stats['inversion_piezas'] == 10
        # 10 unidades en inventario x costo 5 = 50 de valor.
        assert stats['valor_inventario'] == 50
        # 100 - 10 - 0 gastos = 90.
        assert stats['ganancia_neta'] == 90


def test_orden_fuera_del_periodo_no_suma(app):
    _preparar(app)
    with app.app_context():
        stats = DashboardService.obtener_estadisticas_administrador(
            '2026-02-01', '2026-02-28',
            datetime(2026, 2, 1), datetime(2026, 2, 28, 23, 59, 59))
        assert stats['ingresos_brutos'] == 0
        assert stats['inversion_piezas'] == 0
        # El inventario no depende del período.
        assert stats['valor_inventario'] == 50
