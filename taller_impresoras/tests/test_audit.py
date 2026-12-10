"""Pruebas de la bitácora de auditoría."""
from datetime import date


def test_dos_tablas_con_mismo_id_no_colisionan(app):
    from services.extensions import db
    from models import Cliente, Pieza, Orden, AuditLog

    with app.app_context():
        cliente = Cliente(nombre='C', tipo_cliente='Persona natural', activo=1)
        pieza = Pieza(nombre='P', cantidad=10, cantidad_minima=1,
                      precio_costo=1, precio_venta=2, unidad='unidad')
        db.session.add_all([cliente, pieza])
        db.session.commit()
        orden = Orden(numero_orden='X', cliente_id=cliente.id,
                      problema_reportado='x', fecha_entrada=date.today())
        db.session.add(orden)
        db.session.commit()

        # Ambos registros tienen id=1. Se modifican en el MISMO commit.
        AuditLog.query.delete()
        db.session.commit()
        pieza = db.session.get(Pieza, pieza.id)
        orden = db.session.get(Orden, orden.id)
        pieza.cantidad = 7
        orden.diagnostico = 'nuevo diagnostico'
        db.session.commit()

        registros = {r.table_name: r for r in AuditLog.query.all()}
        assert 'piezas' in registros
        assert 'ordenes' in registros
        assert registros['piezas'].old_values is not None
        assert registros['ordenes'].old_values is not None


def test_create_y_delete_auditados(app):
    from services.extensions import db
    from models import Cliente, AuditLog

    with app.app_context():
        cliente = Cliente(nombre='Borrame', tipo_cliente='Persona natural',
                          activo=1)
        db.session.add(cliente)
        db.session.commit()
        cid = cliente.id

        creado = AuditLog.query.filter_by(
            table_name='clientes', record_id=str(cid), action='CREATE').first()
        assert creado is not None
        assert creado.new_values is not None

        db.session.delete(cliente)
        db.session.commit()

        borrado = AuditLog.query.filter_by(
            table_name='clientes', record_id=str(cid), action='DELETE').first()
        assert borrado is not None
        assert borrado.old_values is not None


def test_rollback_no_deja_auditoria(app):
    from datetime import date
    from services.extensions import db
    from models import Orden, Cliente, AuditLog

    with app.app_context():
        cliente = Cliente(nombre='C', tipo_cliente='Persona natural', activo=1)
        db.session.add(cliente)
        db.session.commit()
        orden = Orden(numero_orden='R-1', cliente_id=cliente.id,
                      problema_reportado='x', fecha_entrada=date.today())
        db.session.add(orden)
        db.session.commit()
        oid = orden.id

        AuditLog.query.delete()
        db.session.commit()

        orden = db.session.get(Orden, oid)
        orden.diagnostico = 'cambio que se revertirá'
        db.session.flush()   # dispara after_update
        db.session.rollback()  # ...pero la transacción completa se revierte

        assert AuditLog.query.count() == 0
