# QA — Flujo de reparación del técnico

**Fecha:** 2026-12-30  
**Alcance:** registro de diagnóstico e intervenciones desde el detalle de la orden, con trazabilidad y sin alterar el flujo de inventario ni las transiciones existentes.

## Cambios
- Nuevo bloque **Registrar diagnóstico y trabajo** en la ficha de la orden.
- Permite actualizar el diagnóstico y documentar trabajo realizado, mediciones, pruebas, resultados y tareas pendientes.
- Cada registro se guarda como nota de seguimiento vinculada al usuario y la fecha.
- El nuevo POST utiliza `_obtener_orden_accesible`, por lo que un técnico solo puede registrar intervenciones en órdenes asignadas a su `tecnico_id`.
- Se bloquean nuevos registros en órdenes entregadas o canceladas.
- Se validan campos vacíos y límites de 4000 caracteres.
- Guardar una intervención no cambia el estado, no consume ni reserva piezas y no altera costos.
- Se conserva la máquina de estados existente para avanzar la reparación; la bitácora es independiente.
- Se eliminaron campos de diagnóstico duplicados en el formulario de avance rápido.
- No se modificaron modelos ni se requirieron migraciones.

## Validación OpenCode Browse
- Relay y extensión conectados a Brave.
- Se inspeccionó la ficha de orden en sesión QA de administrador, sin enviar formularios ni modificar registros.
- Desktop 1365×900 y móvil 390×844.
- Temas claro y oscuro verificados desde el selector de la aplicación.
- En móvil, ancho de documento 375 px con viewport de 390 px; sin desbordamiento horizontal.
- Se comprobó la presencia de un único campo de diagnóstico, el campo de trabajo realizado y el botón de guardar.
- Se rellenaron ambos campos con contenido temporal y se limpiaron antes de salir; no se envió el formulario.
- Consola del navegador sin errores.
- La ficha utilizada era una orden real sin técnico asignado; se utilizó únicamente para inspección visual. No se cambió ni se guardó ningún dato.

## Pruebas automatizadas
- `test_technician_worklog.py`: registro correcto, invariancia de estado e inventario, validación de contenido, aislamiento por técnico, bloqueo de órdenes cerradas y estructura de interfaz.
- `test_order_detail_saas_ui.py`: regresiones del detalle y permisos.
- Suite completa: `pytest -q taller_impresoras/tests --disable-warnings`, 100% de pruebas superadas (236.47 s).

## Archivos
- `taller_impresoras/routes/ordenes.py`
- `taller_impresoras/templates/ordenes/detalle.html`
- `taller_impresoras/static/css/custom.css`
- `taller_impresoras/templates/base.html`
- `taller_impresoras/static/sw.js`
- `taller_impresoras/tests/test_technician_worklog.py`
