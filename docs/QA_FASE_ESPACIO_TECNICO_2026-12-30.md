# QA — Espacio de trabajo del técnico

**Fecha:** 2026-12-30  
**Alcance:** mejora del panel operativo del rol técnico, sin cambios de rutas, modelos, permisos ni procesos de negocio.

## Cambios
- Se añadieron indicadores de órdenes con entrega prevista para hoy y órdenes vencidas.
- Los contadores se calculan exclusivamente sobre órdenes asignadas al `tecnico_id` de la cuenta y estados operativos activos.
- Se mantuvo la cola ordenada por fecha prevista, mostrando primero las fechas más próximas y vencidas.
- Se mejoró el resumen de carga de trabajo y el anclaje de navegación a la cola.
- Se añadieron acentos visuales para las prioridades y se actualizaron las versiones de CSS y service worker.
- Se añadieron pruebas para vencimientos, entregas de hoy y aislamiento de asignaciones.

## Validación con OpenCode Browse
- Relay y extensión conectados a Brave.
- Sesión QA `qa_tecnico` utilizada; no se imprimieron ni documentaron credenciales.
- Panel `/` inspeccionado en escritorio (1365×900) y móvil (390×844).
- Se verificaron los siete indicadores, el estado vacío de cola y el acceso a órdenes.
- Temas claro y oscuro seleccionados desde el control real de la aplicación.
- Ancho del documento en móvil: 375 px dentro de viewport de 390 px; sin desplazamiento horizontal.
- Consola del navegador: sin errores.
- La cuenta QA no tenía órdenes asignadas en la base local, por lo que se verificó el estado vacío en navegador. Los casos con órdenes asignadas, vencidas y con entrega hoy se cubren en pruebas aisladas.

## Pruebas
- `test_technician_workspace_saas.py`: 3 pruebas.
- `test_role_workspaces.py`: 13 pruebas.
- Suite completa: `pytest -q taller_impresoras/tests --disable-warnings`, 100% de pruebas superadas (207.43 s).
- No se modificaron ni eliminaron órdenes, clientes o dispositivos reales.

## Archivos
- `taller_impresoras/app.py`
- `taller_impresoras/templates/dashboard.html`
- `taller_impresoras/static/css/custom.css`
- `taller_impresoras/templates/base.html`
- `taller_impresoras/static/sw.js`
- `taller_impresoras/tests/test_technician_workspace_saas.py`
