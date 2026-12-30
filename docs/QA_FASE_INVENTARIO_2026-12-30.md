# QA — Modernización de inventario y repuestos

**Fecha:** 2026-12-30
**Rama:** `fase-1-seguridad`
**Estado:** implementación y pruebas locales completadas; pendiente de commit/release.

## Alcance

Modernización visual progresiva de los flujos de inventario, sin migrar de Flask/Jinja ni alterar rutas, endpoints o reglas de negocio:

- Entrada de piezas.
- Detalle e historial de movimientos.
- Solicitudes de piezas.
- Formulario de creación/edición.
- Categorías de inventario.
- Listado y controles adaptables.

Estilo aplicado: Professional SaaS, tema claro y oscuro, manteniendo Bootstrap, los componentes existentes y los controles de acceso del servidor.

## Cambios

- Se añadieron wrappers de página y estilos CSS acotados a los flujos de inventario.
- Se mejoraron tarjetas, encabezados, tablas, controles de formulario, espaciado y barra de acciones.
- Se ajustó la presentación móvil y se verificó el ancho de 390 px.
- Los enlaces de edición y registro de entradas solo se muestran a administradores; el técnico conserva la consulta de existencias y detalles.
- Se protegió `toggleFechaPersonalizada()` para que el panel del técnico no intente acceder al filtro financiero exclusivo del administrador.
- Se actualizó la versión CSS a `20261230-10` y el service worker a `sgmegaprintlab-v1.2.23` para invalidar recursos/cachés anteriores.
- `.qa/` quedó excluida de Git. Las credenciales de prueba se guardan solo localmente.

## Datos de prueba

Se utilizan registros claramente identificados con el prefijo `QA`:

- Pieza: `QA - Pieza de pruebas` (`QA-INV-001`).
- Categoría: `QA - Categoría de pruebas`.
- Stock de partida: 4 unidades; se registró una entrada adicional de 2 unidades.
- Stock verificado al final: 6 unidades.
- Movimientos: stock inicial y compra QA, con proveedor `Proveedor QA`.

Estos registros se conservan para futuras pruebas. No se eliminaron ni modificaron registros preexistentes de clientes, técnicos u órdenes.

## Cuentas QA

El script idempotente `tools/ensure_qa_accounts.py` provisiona `qa_admin`, `qa_tecnico`, `qa_recepcion`, `qa_proveedor` y `qa_cliente`.

Las contraseñas se almacenan en `.qa/credentials.json`, con permisos locales `0600`; la carpeta tiene permisos `0700`. **Ese archivo nunca debe añadirse al repositorio ni compartirse.** Para volver a provisionar/verificar las cuentas:

```bash
cd /home/megakaos/Descargas/SGMegaPrintLab
./taller_impresoras/venv/bin/python tools/ensure_qa_accounts.py
```

El script no elimina ni sobrescribe cuentas existentes. Si encuentra una cuenta preexistente con rol o credenciales no verificables, se detiene sin modificarla.

## Pruebas ejecutadas

### Automatizadas

- Suite completa de `pytest`: terminada con código de salida `0` después de los cambios finales.
- Pruebas específicas de inventario, solicitudes, edición y responsive: aprobadas.
- Nuevas pruebas `tests/test_inventory_role_ui.py`: técnico sin acciones de gestión; administrador con acciones de gestión.
- Matriz de permisos: 5 roles × 7 rutas de inventario; los resultados coinciden con los permisos esperados.
- `git diff --check`: correcto.
- `node --check taller_impresoras/static/sw.js`: correcto.
- `python -m py_compile tools/ensure_qa_accounts.py`: correcto.

### Navegador real (OpenCode Browse)

- Administrador: dashboard, listado, formulario de creación, edición, categorías, detalle, entrada de stock e historial.
- Técnico: dashboard, listado y detalle; edición y entrada de stock redirigen correctamente y las acciones administrativas quedan ocultas.
- Escritorio: viewport 1365 × 900.
- Móvil: viewport 390 × 844; se comprobó que `document.documentElement.scrollWidth` permanece en 390 px en las páginas inspeccionadas.
- Tema claro y oscuro: selector funcional, preferencia persistente entre navegaciones.
- Filtros de categoría y búsqueda: probados con la pieza QA.
- Entrada de stock: operación de 2 unidades confirmada; el detalle muestra 6 unidades y el movimiento correspondiente.
- Consola del navegador: sin errores tras la corrección y recarga con el service worker actualizado.

## Seguridad y publicación

La fase se versiona en Git junto con este informe y sus pruebas. No incluir `.qa/credentials.json` bajo ninguna circunstancia. El archivo de credenciales permanece exclusivamente en el equipo local.
