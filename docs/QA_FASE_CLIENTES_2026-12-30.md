# QA — Modernización de clientes (2026-12-30)

## Alcance
Modernización visual del directorio y formulario de clientes con el estilo Professional SaaS, conservando Flask/Jinja, endpoints, validaciones, CSRF, paginación, búsqueda y campos existentes.

## Cambios
- Encabezado del directorio con jerarquía visual, descripción y contador basado en `clientes.total`.
- Panel de búsqueda refinado y tabla con mejor legibilidad, alineación y acciones compactas.
- Tarjetas móviles conservadas y estilizadas; búsqueda y contenido se adaptan al ancho disponible. Se oculta el FAB global en estas pantallas para que no tape las acciones de las tarjetas ni duplique el CTA.
- Formulario de alta/edición con encabezado contextual, tarjeta, controles y foco visual coherentes con el tema.
- Las cuentas técnicas mantienen acceso de consulta, pero ya no reciben controles de edición/archivo en la interfaz. La edición y el archivado siguen reservados al administrador en el backend.
- Versiones de caché actualizadas: CSS `20261230-11`, Service Worker `sgmegaprintlab-v1.2.24`.

## Seguridad y datos
- No se alteraron ni archivaron clientes existentes.
- Se usó el registro QA existente `QA - Cliente de pruebas` para comprobar la búsqueda.
- No se modificaron rutas, permisos backend, estructura de base de datos ni datos de clientes.

## Validación con OpenCode Browse
- Relay y extensión conectados; sesión de administrador en Brave.
- Directorio y formulario de alta cargaron con HTTP 200.
- Vista escritorio 1365×900: inspección de directorio y formulario; sin desbordamiento horizontal.
- Vista móvil 390×844 (área de contenido 375 px): tarjetas en lugar de tabla; sin desbordamiento horizontal.
- Tema claro y oscuro comprobados; persistencia de tema conservada.
- Búsqueda real de `QA - Cliente de pruebas`: resultado único esperado.
- Consola del navegador: sin errores JavaScript durante las pruebas.
- No se pulsaron acciones de edición ni archivado sobre datos reales.

## Pruebas automatizadas
- `tests/test_clients_role_ui.py`
- `tests/test_role_workspaces.py`
- `tests/test_permissions.py`
- Suite enfocada (`test_clients_role_ui.py`, `test_role_workspaces.py`, `test_permissions.py`): 24 pruebas aprobadas.
- Suite completa (`pytest -q --disable-warnings`): 100% aprobada, salida 0 (ejecución final tras todos los cambios).

## Archivos
- `templates/clientes/index.html`
- `templates/clientes/formulario.html`
- `static/css/custom.css`
- `templates/base.html`
- `static/sw.js`
- `tests/test_clients_role_ui.py`
