# Auditoría visual y plan de renovación UI/UX — SGMegaPrintLab

Fecha: 2026-12-29  
Dirección aprobada: Professional SaaS  
Temas: claro y oscuro, con selector explícito  
Alcance: renovación progresiva de interfaz, sin reescritura del backend.

## 1. Estado técnico verificado

- Aplicación Flask + Jinja2; 57 plantillas extienden `base.html`.
- Bootstrap CSS/JS local versión 5.3.0.
- Bootstrap Icons local versión 1.11.3.
- Hoja principal `static/css/custom.css`: 4.075 líneas.
- `static/js/app.js` contiene la lógica global de interfaz y el cambio de tema.
- Service Worker `static/sw.js`: versión `sgmegaprintlab-v1.2.10`, con caché estática cache-first.
- La URL del CSS en `base.html` tiene versionado explícito `v=20261229-12`.
- 29 atributos de estilo inline y 28 bloques script detectados en plantillas.
- 88 usos de `!important` en CSS; parte de ellos son intencionales para resolver conflictos de especificidad con Bootstrap.
- El dashboard comparte plantilla, pero contiene ramas específicas para cliente, proveedor, técnico y administrador.
- La navegación se compone de sidebar en escritorio, barra inferior y menú “Más” en móvil, más acciones flotantes.

## 2. Hallazgos

### Fortalezas que deben conservarse
1. Bootstrap ya está en una versión moderna y local; no hay justificación para migrar de framework.
2. Existe un sistema inicial de variables CSS y soporte de tema oscuro.
3. La interfaz ya contempla navegación móvil, accesibilidad básica, foco de teclado y estados vacíos.
4. El Service Worker y el versionado de assets permiten distribuir cambios de UI sin depender de CDN.
5. Los permisos y la navegación se generan según el rol desde Jinja; deben mantenerse así.

### Deuda visual y de mantenimiento
1. La hoja CSS ha crecido hasta 4.075 líneas y contiene overrides acumulados; antes de retocar componentes hay que identificar reglas duplicadas y dependencias.
2. El tema se cambia hoy mediante un botón que alterna claro/oscuro. No hay selector explícito visible de preferencia; el modo inicial puede heredar la preferencia del sistema.
3. El encabezado, el dashboard y algunas páginas mezclan iconografía, emojis y estilos de distintas etapas.
4. Hay estilos inline en plantillas, lo que dificulta la consistencia y el mantenimiento.
5. Los 4 perfiles principales necesitan jerarquía y acciones prioritarias diferenciadas; un dashboard genérico no debe obligarlos a navegar por opciones irrelevantes.
6. La vista móvil tiene navegación propia y requiere validación independiente, no solo reducir el ancho de escritorio.
7. Los overrides de modo oscuro para tablas, fondos Bootstrap y formularios son sensibles: no deben eliminarse sin pruebas visuales y funcionales.

## 3. Dirección visual Professional SaaS

- Superficies limpias, fondos neutros y tarjetas con bordes discretos.
- Azul como color primario de acción; verde, ámbar y rojo reservados para estados.
- Tipografía de sistema inicialmente, evitando depender de fuentes externas.
- Jerarquía consistente de títulos, subtítulos, acciones primarias y secundarias.
- Espaciado, radios, sombras y alturas de controles unificados mediante tokens.
- Tablas legibles, filtros agrupados y acciones contextuales.
- Estados vacíos con explicación y siguiente acción útil.
- Selector persistente de tema claro/oscuro, accesible por teclado y disponible también en móvil y pantalla de acceso.
- Contraste y estados de foco comprobados en ambos temas.

## 4. Plan de implementación

### Fase 1 — Fundamento visual
- Consolidar tokens semánticos para superficies, texto, bordes, estados y elevación.
- Revisar el selector de tema: claro/oscuro, persistencia local y aplicación temprana para evitar destellos.
- Asegurar que el selector funcione en escritorio, móvil y login.
- Actualizar versionado de CSS/JS y Service Worker para invalidar cachés antiguas.

### Fase 2 — Layout global
- Refinar sidebar, cabecera, área de contenido, breadcrumbs y menú móvil.
- Mejorar identidad del taller, jerarquía y estados activos.
- Mantener intactos endpoints, condiciones de rol, formularios CSRF y acciones existentes.

### Fase 3 — Dashboards por rol
- Técnico: carga de trabajo, vencimientos y acceso rápido a órdenes asignadas.
- Recepción: alta/recepción rápida, equipos pendientes y entregas.
- Administrador: resumen operativo y financiero, alertas y administración.
- Cliente/MIPYME: equipos registrados, órdenes y estado de reparación.
- Proveedor: inventario, stock y operaciones pertinentes.

### Fase 4 — Flujos operativos
Orden de trabajo: órdenes/listado y detalle; recepción; clientes y dispositivos; inventario; presupuestos; reportes; administración.

### Fase 5 — Responsive, accesibilidad y regresión
- Revisar 360 px, 390 px, tablet y escritorio.
- Comprobar navegación por teclado, foco visible, contraste, etiquetas y áreas táctiles.
- Ejecutar pruebas automatizadas y renderizar plantillas con Flask test client.
- Validar roles y permisos; no modificar datos reales ni borrar registros de prueba.

## 5. Criterios de seguridad para los cambios

- No migrar Bootstrap ni introducir React/Vue para una renovación visual.
- No cambiar modelos, rutas, lógica de negocio ni permisos como parte de esta fase.
- No eliminar reglas CSS antiguas hasta confirmar sus usos.
- Mantener recursos locales; no depender de CDN para que la UI funcione en entornos con conectividad limitada.
- Incrementar los identificadores de caché de CSS/JS y la versión del Service Worker cuando cambien los assets.
- No sincronizar ni publicar cambios en GitHub sin autorización expresa.

## 6. Primer entregable recomendado

Implementar primero el sistema de tokens y el selector explícito de tema; después renovar el layout global y el dashboard de cada rol. Esta secuencia permite validar el lenguaje visual en una superficie común antes de aplicarlo a las más de 50 plantillas.

## 3. Primera entrega aplicada — 2026-12-29

- Se incorporó un selector explícito de tema claro/oscuro en el encabezado, el menú móvil “Más” y las pantallas sin autenticación.
- La preferencia se guarda en `localStorage` bajo la clave `theme`; si no existe, se toma inicialmente la preferencia del sistema.
- Se sincronizan todos los selectores presentes en la página y se actualiza `color-scheme` y el color de la barra del navegador.
- Se añadió una capa incremental de tokens visuales Professional SaaS y ajustes de tarjetas, controles, foco visible y movimiento reducido.
- Se incrementaron las versiones de CSS/JS y el caché del Service Worker para evitar servir recursos anteriores.
- Copias previas de los cuatro archivos modificados: `/tmp/sgmegaprintlab-ui-backups/`.

### Validación de esta entrega
- Suite completa: `./venv/bin/python -m pytest -q --disable-warnings` — completada con código de salida 0.
- `node --check` para `static/js/app.js` y `static/sw.js` — correcto.
- `git diff --check` — correcto.
- Flask test client: `GET /login` respondió HTTP 200 y confirmó la presencia de los controles de tema para páginas sin autenticación.
- La inspección visual interactiva en navegador queda pendiente; la validación anterior no equivale a una prueba visual real.

## 4. Segunda entrega aplicada — estructura global

- Refinamiento del contenedor principal, barra superior y navegación lateral con espaciados y alturas coherentes.
- Ajuste de la distribución responsive: en tablet (768–1024 px) el sidebar compacto reserva 72 px también en el contenido; en escritorio (desde 1025 px) se conserva el ancho completo de 280 px.
- Mejora de navegación lateral: enlaces con altura mínima uniforme, scrollbar estable y estado activo sin desplazamiento lateral.
- Ajuste del contenedor central para limitar el ancho excesivo en monitores grandes.
- Ajuste de la barra inferior móvil para respetar el área segura de dispositivos con indicador inferior.
- Versionado de CSS y caché PWA actualizado.

### Validación de la segunda entrega
- Suite completa: `./venv/bin/python -m pytest -q --disable-warnings` — completada con código de salida 0 (100%).
- `node --check` para JS y Service Worker — correcto.
- `git diff --check` — correcto.
- No se han alterado rutas, permisos, formularios ni lógica de negocio.
- La verificación visual con navegador sigue pendiente; los ajustes responsive se validaron mediante inspección del CSS y la suite automatizada, no mediante captura visual.
