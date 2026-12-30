# QA — Recepción y creación de órdenes

Fecha: 2026-12-30  
Rama: `fase-1-seguridad`

## Alcance
- Modernización visual del panel de recepción y del formulario de creación de órdenes.
- Jerarquía visual por etapas: datos del cliente, datos de recepción/reparación y evidencia fotográfica.
- Campos, carga múltiple de fotos de entrada, CSRF, rutas y comportamiento de formularios conservados.
- En el encabezado del formulario, el botón de regreso dirige al panel de recepción cuando el rol es `recepcion`; administrador y técnico conservan el retorno al listado de órdenes.
- Se mantienen los permisos existentes y la separación de información por rol.

## Cambios
- `templates/recepcion/index.html`: contenedor y encabezado identificados para el nuevo diseño SaaS.
- `templates/ordenes/formulario.html`: formulario de entrada modernizado, títulos por etapa, encabezado descriptivo y acciones fijas en pantallas pequeñas.
- `static/css/custom.css`: estilos responsive y compatibles con temas claro/oscuro para recepción y alta de órdenes.
- `templates/base.html`: versión de CSS `20261230-13`.
- `static/sw.js`: versión `sgmegaprintlab-v1.2.26`.
- `tests/test_intake_workflow_ui.py`: regresiones de formulario, permisos y panel de recepción.

## Validación
- OpenCode Browse conectado a Brave; formulario `/ordenes/nuevo` abierto en navegador real con sesión administrativa.
- Snapshot comprobó campos de cliente, dispositivo, técnico, fecha, problema, notas y carga de fotos.
- Responsive móvil: viewport 390×844 con emulación móvil real; ancho de documento 390 px, sin desbordamiento horizontal; encabezado apilado y barra de acciones sticky.
- Escritorio: viewport 1365×900; sin desbordamiento horizontal.
- Tema claro y oscuro comprobados en el formulario; las tarjetas cambian a la paleta oscura.
- Capturas completas generadas para móvil claro y oscuro, y escritorio.
- Consola del navegador sin errores durante la validación final del formulario. Se descartaron dos errores previos ajenos a esta fase (`/logout` solicitado por GET y `favicon.ico` ausente) al iniciar una captura limpia.
- La sesión del navegador disponible era administrativa, por lo que el panel `/recepcion/` no se pudo inspeccionar visualmente con el rol de recepción. Su renderizado, acceso y restricciones sí se verifican mediante pruebas automatizadas aisladas.
- Pruebas focalizadas: `test_intake_workflow_ui.py` y `test_orders_responsive.py` — 5 passed.
- La primera ejecución completa detectó una regresión de compatibilidad textual en una prueba existente (`Fotos de recepción`); se restauró la etiqueta dentro del nuevo encabezado y se repitieron las pruebas.
- Suite completa `pytest -q taller_impresoras/tests --disable-warnings`: **exit code 0**, 100% de pruebas aprobadas (229,51 s).
- `py_compile` de rutas y prueba nueva, `node --check static/sw.js` y `git diff --check`: correctos.

## Seguridad de datos
No se enviaron formularios reales, no se crearon órdenes ni se modificaron clientes, dispositivos o datos del taller durante la inspección visual.
