# QA — Ficha de detalle de órdenes

Fecha: 2026-12-30  
Rama: `fase-1-seguridad`

## Alcance
Modernización de la pantalla de detalle de órdenes bajo el estilo Professional SaaS. Se preservan rutas, permisos, acciones, formularios, carga/eliminación de fotografías, pagos, presupuestos, reservas de piezas y transiciones de estado.

## Cambios
- Navegación horizontal por anclas: Resumen, Reparación, Piezas, Presupuesto, Pagos, Fotografías e Historial.
- Identificadores semánticos en las secciones para permitir saltos directos y enlaces desde otras pantallas.
- Tarjetas con jerarquía visual, bordes, espaciado y sombras suaves; refinamiento de formularios de fotografía y resumen de costos.
- Ajustes responsive y paleta compatible con tema claro/oscuro.
- `templates/base.html`: CSS `20261230-14`.
- `static/sw.js`: `sgmegaprintlab-v1.2.27`.
- `tests/test_order_detail_saas_ui.py`: cobertura de navegación/estructura y restricción de órdenes ajenas.

## Validación con OpenCode Browse
- Relay y extensión conectados a Brave; se abrió `/ordenes/ver/10` (orden existente, solo lectura).
- La navegación por secciones se mostró con 7 destinos y se comprobó el salto a `#fotos`.
- Escritorio: 1365 px de ancho; documento sin desbordamiento horizontal.
- Móvil: 390×844, emulación móvil con touch; documento y body con 390 px, sin overflow horizontal. La navegación horizontal se desplaza dentro de su propio contenedor.
- Tema claro y oscuro inspeccionados en móvil; las tarjetas y navegación adoptan fondos oscuros en el tema oscuro.
- Capturas completas de escritorio y móvil, claro y oscuro.
- Consola: `errorsOnly` sin entradas durante la validación final.
- No se enviaron formularios, no se subieron/eliminaron fotos, no se modificaron pagos, piezas, presupuestos ni estados. La orden real consultada permaneció intacta.

## Pruebas automatizadas
- `test_order_detail_saas_ui.py`, `test_order_quick_actions.py`, `test_order_status_history.py`, `test_order_photos_and_sharing.py`: **9 passed**.
- Suite completa `pytest -q taller_impresoras/tests --disable-warnings`: **exit code 0**, 100% de pruebas aprobadas (235,47 s).
- `py_compile`, `node --check static/sw.js` y `git diff --check`: correctos.
