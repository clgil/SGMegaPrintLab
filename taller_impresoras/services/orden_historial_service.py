"""Consulta de solo lectura de las transiciones de estado de una orden.

La fuente es audit_log, que ya registra CREATE/UPDATE de Orden en la misma
transacción. Así no se inventan fechas para órdenes antiguas ni se duplica
información en una tabla nueva.
"""
from models import AuditLog, db


ETIQUETAS_ESTADO = {
    'Recibido': 'Recepción',
    'En diagnostico': 'Diagnóstico',
    'Esperando piezas': 'Esperando piezas',
    'En reparacion': 'Reparación',
    'Listo para entregar': 'Listo para entregar',
    'Entregado': 'Entregado',
    'Cancelado': 'Cancelado',
}


def obtener_historial_estados(orden_id):
    """Devuelve eventos cronológicos reales de cambio de estado."""
    # Algunas instalaciones antiguas pueden no haber aplicado aún la
    # migración de auditoría. En ese caso el detalle sigue disponible y
    # muestra explícitamente que no hay trazabilidad histórica.
    if not db.inspect(db.engine).has_table(AuditLog.__tablename__):
        return []
    registros = (AuditLog.query
                 .filter_by(table_name='ordenes', record_id=str(orden_id))
                 .order_by(AuditLog.timestamp.asc(), AuditLog.id.asc())
                 .all())
    eventos = []
    estado_previo = None
    for registro in registros:
        antes = registro.valores_antiguos()
        despues = registro.valores_nuevos()
        estado_nuevo = despues.get('estado')
        estado_anterior = antes.get('estado')
        if registro.action == 'CREATE':
            if estado_nuevo:
                eventos.append({
                    'estado': estado_nuevo,
                    'etiqueta': ETIQUETAS_ESTADO.get(estado_nuevo, estado_nuevo),
                    'estado_anterior': None,
                    'fecha': registro.timestamp,
                    'usuario': registro.username or 'Sistema',
                    'tipo': 'recepcion' if estado_nuevo == 'Recibido' else 'cambio',
                })
                estado_previo = estado_nuevo
        elif registro.action == 'UPDATE' and estado_nuevo and estado_nuevo != estado_anterior:
            # Si faltaba un evento CREATE por ser una orden migrada, conservamos
            # el estado anterior reportado por la propia auditoría.
            eventos.append({
                'estado': estado_nuevo,
                'etiqueta': ETIQUETAS_ESTADO.get(estado_nuevo, estado_nuevo),
                'estado_anterior': estado_anterior or estado_previo,
                'fecha': registro.timestamp,
                'usuario': registro.username or 'Sistema',
                'tipo': 'cambio',
            })
            estado_previo = estado_nuevo
    return eventos
