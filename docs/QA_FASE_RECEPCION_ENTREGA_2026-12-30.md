# QA — Recepción y entrega al cliente

Fecha: 2026-12-30  
Rama: `fase-1-seguridad`

## Cambios
- La recepción puede documentar el estado físico del equipo y los accesorios que deja el cliente al crear la orden.
- La ficha se conserva como nota interna auditable, con usuario y fecha, sin añadir columnas ni migraciones y sin exponer notas internas en el portal del cliente.
- El panel de recepción distingue las órdenes listas y ofrece `Preparar entrega` en vez de cerrar desde la lista.
- La nueva pantalla muestra identidad del cliente, equipo, número de serie, ficha de accesorios y fotos finales; permite subir fotos y confirmar devolución.
- Para cerrar, recepción debe confirmar la identidad del cliente y que comprobó los accesorios/componentes devueltos. La observación opcional se conserva en el historial.
- El acceso de recepción a archivos de foto queda limitado a fotos de entrega de órdenes listas para entregar. No se permite ver fotos de recepción ni fotos de otras etapas mediante esta ruta.
- No se modificó el inventario ni se exige una foto para completar la entrega, evitando bloquear entregas cuando no hay cámara disponible.

## Pruebas automatizadas
- `test_reception_intake_handoff.py`: ficha de recepción, pantalla de entrega, confirmaciones obligatorias y estado final.
- `test_role_workspaces.py`: actualizado para reflejar confirmaciones de entrega; mantiene la prueba de permisos por rol.
- `test_order_photos.py`, `test_order_photos_and_sharing.py`, `test_order_quick_actions.py`.
- Validación de compilación Python, `node --check static/sw.js` y `git diff --check`.
- Suite completa: `pytest -q taller_impresoras/tests --disable-warnings` — 100%, exit code 0, runtime 230.56 s. La batería focalizada de recepción/entrega, fotos y acciones rápidas también pasó.

## OpenCode Browse
- Relay y extensión conectados (`browse status --json`: `connected`).
- Se intentó abrir la pantalla protegida de recepción con la sesión QA disponible; la sesión previa de administrador había expirado y la autenticación QA no pudo completarse de forma segura desde la automatización. No se declara validación visual de la pantalla de recepción/entrega.
- Se inspeccionó el formulario de órdenes en móvil (390×844), CSS actualizado `20261230-20`, ancho del documento 390 px y consola sin errores; ese formulario se mostró con rol administrador, por lo que no incluye los campos exclusivos de recepción.
- La inspección real de la pantalla protegida de recepción queda pendiente de iniciar sesión con una cuenta de recepción desde el navegador.

## Versionado
- CSS: `20261230-20`.
- Service worker: `sgmegaprintlab-v1.2.33`.
