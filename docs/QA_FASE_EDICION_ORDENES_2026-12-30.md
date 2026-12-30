# QA — Edición de órdenes de trabajo

Fecha: 2026-12-30  
Rama: `fase-1-seguridad`

## Alcance y preservación
Modernización visual del formulario de edición de órdenes. No se modificaron rutas, modelos, endpoints, reglas de transición, validaciones, permisos, movimientos de inventario ni lógica de presupuestos. Se conservaron los nombres de los campos, el token CSRF y el envío multipart de fotos de entrega. No se guardaron cambios en la orden real usada para inspección.

## Cambios
- Cabecera Professional SaaS con número de orden, cliente y estado actual.
- Navegación por anclas para Cliente, Reparación, Piezas, Mano de obra, Garantía, Costos, Notas y Fotos.
- Tarjetas y campos renovados, con jerarquía, espaciado y estados visuales coherentes.
- Sección de piezas más clara y resumen de costos destacado.
- Barra de acciones fija al pie para facilitar el guardado en pantallas largas y móviles.
- Adaptación responsive y temas claro/oscuro.
- `templates/base.html`: CSS `20261230-15`.
- `static/sw.js`: `sgmegaprintlab-v1.2.28`.
- `tests/test_order_edit_saas_ui.py`: cobertura de secciones, campos críticos, CSRF y estados permitidos.

## Validación OpenCode Browse / Brave
- Relay y extensión conectados; página `/ordenes/editar/10` cargada con sesión existente.
- Snapshot: cabecera, 8 enlaces de navegación, 8 secciones y controles del formulario presentes.
- Verificados los campos: cliente, dispositivo, técnico, fecha, estado, problema, diagnóstico, piezas, mano de obra, garantía, notas y fotos de entrega.
- Escritorio: 1365×900; documento sin overflow horizontal.
- Móvil: 390×844; documento y body con 390 px, sin overflow horizontal. Menú horizontal desplazable internamente; barra de acciones visible.
- Temas claro y oscuro comprobados; tarjetas y navegación usan tokens correspondientes.
- Se probó el salto a `#edit-photos` y `#edit-parts`.
- Se comprobó el recálculo visual de mano de obra y total con un valor temporal, restaurando el valor original sin enviar el formulario.
- Selector de piezas cargó opciones desde la API.
- Consola `errorsOnly`: sin errores.
- No se envió el formulario, no se subieron fotos, no se alteraron piezas, costos, estado ni registros de taller.

## Pruebas automatizadas
- Pruebas focalizadas: **30 passed** (`test_order_edit_saas_ui`, URLs API, órdenes, inventario, presupuestos y fotos).
- Suite completa `pytest -q taller_impresoras/tests --disable-warnings`: **exit code 0**, 100% de pruebas aprobadas (195,45 s).
- `py_compile`, `node --check static/sw.js` y `git diff --check`: correctos.
