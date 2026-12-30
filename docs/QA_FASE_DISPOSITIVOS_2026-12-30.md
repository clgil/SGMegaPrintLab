# QA — Modernización de dispositivos (2026-12-30)

## Alcance
Renovación visual del listado global, formulario de alta/edición e historial de equipos con el estilo Professional SaaS. Se mantiene Flask/Jinja, rutas, modelos, validaciones, CSRF, paginación y flujo operativo.

## Cambios
- Encabezado de activos con contador y CTA principal.
- Filtro de propietario reorganizado y panel de listado más legible.
- Tabla de escritorio con identificación visual, serie, propietario, tipo y acciones agrupadas.
- Tarjetas específicas para móvil con acciones accesibles.
- Formularios de alta/edición agrupados en secciones y barra de acciones fija adaptable.
- Historial del equipo integrado visualmente con el resto de la interfaz.
- Ocultación del FAB global en listado, formulario e historial para evitar duplicidad/superposición.
- Caché actualizada: CSS `20261230-12`, Service Worker `sgmegaprintlab-v1.2.25`.

## Permisos y datos
- El listado global, edición, eliminación e historial continúan restringidos a administrador.
- Recepción conserva alta de dispositivo y no obtiene acceso al listado global ni a edición.
- Técnico no obtiene acceso al listado global ni al alta.
- No se modificó ni eliminó ningún dispositivo ni orden existente. Las pruebas automatizadas usan base aislada; la inspección visual se limitó a lectura.
- Se verificaron datos de equipos de QA y de clientes existentes sin alterar fichas.

## Validación con OpenCode Browse
- Brave y extensión OpenCode Browse conectados.
- Listado, formulario e historial respondieron HTTP 200.
- Escritorio 1365×900: inspección visual y de estructura, sin desbordamiento horizontal.
- Móvil 390×844: 9 tarjetas en lugar de tabla; listado, formulario e historial sin desbordamiento horizontal.
- Temas claro y oscuro comprobados.
- Consola del navegador: sin errores JavaScript.
- No se ejecutaron acciones destructivas ni se enviaron formularios que modificaran datos reales.

## Pruebas automatizadas
- Nuevas pruebas `tests/test_devices_role_ui.py`.
- Cobertura relacionada: `test_device_history.py`, `test_role_workspaces.py`, `test_permissions.py`.
- Suite completa (`pytest -q --disable-warnings`): 100% aprobada, salida 0 (ejecución final de 197.91 s).

## Archivos
- `templates/dispositivos/index.html`
- `templates/dispositivos/formulario.html`
- `templates/dispositivos/historial.html`
- `static/css/custom.css`
- `templates/base.html`
- `static/sw.js`
- `tests/test_devices_role_ui.py`
