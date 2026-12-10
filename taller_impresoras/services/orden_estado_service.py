"""Máquina de estados del ciclo de vida de una orden de reparación.

La lista blanca de ``routes.ordenes.ESTADOS_VALIDOS`` impide guardar valores
arbitrarios, pero no impedía saltos incoherentes (p. ej. ``Recibido`` ->
``Entregado``). Este módulo define las transiciones permitidas y se usa tanto
en el servidor (validación del POST) como en la plantilla (opciones visibles).
"""

# Orden canónico para mostrar en formularios y métricas.
ESTADOS = (
    'Recibido',
    'En diagnostico',
    'Esperando piezas',
    'En reparacion',
    'Listo para entregar',
    'Entregado',
    'Cancelado',
)

# Transiciones permitidas desde cada estado. Se admiten algunos retrocesos
# legítimos del taller: «En reparación» -> «Esperando piezas» (faltan piezas
# nuevas) y «Listo para entregar» -> «En reparación» (revisión fallida).
TRANSICIONES = {
    'Recibido': {'En diagnostico', 'En reparacion', 'Cancelado'},
    'En diagnostico': {'Esperando piezas', 'En reparacion',
                       'Listo para entregar', 'Cancelado'},
    'Esperando piezas': {'En reparacion', 'Cancelado'},
    'En reparacion': {'Esperando piezas', 'Listo para entregar', 'Cancelado'},
    'Listo para entregar': {'En reparacion', 'Entregado', 'Cancelado'},
    'Entregado': set(),
    'Cancelado': set(),
}

ESTADOS_TERMINALES = frozenset({'Entregado', 'Cancelado'})


def transicion_valida(estado_actual, estado_nuevo):
    """True si se permite pasar de ``estado_actual`` a ``estado_nuevo``.

    - Mantener el mismo estado siempre es válido (editar otros campos).
    - Un estado legado desconocido se puede corregir a cualquier estado
      válido (permite reparar datos antiguos sin bloquear al usuario).
    - Un estado terminal (Entregado/Cancelado) no admite cambios.
    """
    if estado_nuevo not in TRANSICIONES:
        return False
    if estado_actual == estado_nuevo:
        return True
    if estado_actual not in TRANSICIONES:
        return True
    return estado_nuevo in TRANSICIONES[estado_actual]


def estados_permitidos(estado_actual):
    """Estados que pueden seleccionarse para una orden en ``estado_actual``."""
    if estado_actual not in TRANSICIONES:
        return list(ESTADOS)
    return [
        estado for estado in ESTADOS
        if estado == estado_actual or estado in TRANSICIONES[estado_actual]
    ]


def descripcion_transicion(estado_actual, estado_nuevo):
    """Mensaje de error legible para una transición no permitida."""
    if estado_actual in ESTADOS_TERMINALES:
        return (
            'La orden está en estado "' + estado_actual +
            '" y no admite más cambios de estado.'
        )
    permitidos = ', '.join(estados_permitidos(estado_actual))
    return (
        'No se puede pasar de "' + str(estado_actual) + '" a "' +
        str(estado_nuevo) + '". Estados permitidos: ' + permitidos + '.'
    )
