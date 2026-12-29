# Auditoría técnica y roadmap de mejoras

**Proyecto:** SGMegaPrintLab — aplicación de gestión de taller de impresoras
**Fecha:** 29 de diciembre de 2026
**Alcance:** revisión estática del código, estructura, configuración, base de datos, rutas, plantillas y pruebas automatizadas.
**Estado actualizado (29/12/2026):** Fases 1 y 2 con mejoras principales implementadas; Fase 3 con presupuestos, historial por dispositivo, garantías/reingresos y pagos parciales; Fase 5 con acciones rápidas y Fase 5.2 con solicitudes/reservas de piezas y módulos opcionales; Fase 6.1 con portal de clientes; Fase 6.2 con espacios de trabajo separados para técnico y recepción. Migración actual `f6a2c9d1e830`. Caja, gastos multidivisa, compras y rentabilidad permanecen aplazados; la prioridad es el flujo diario del taller.

---

## 1. Resumen ejecutivo

La aplicación cuenta con una base funcional sólida. La última validación completa se repite tras cada etapa; Ruff, compilación Python y `git diff --check` forman parte de los controles de salida. La base operativa está en Alembic `f6a2c9d1e830` (head), con las migraciones de solicitudes de clientes y vinculación de cuentas técnicas aplicadas después de crear respaldos previos.

Los principales riesgos identificados no son fallos generales que impidan ejecutar el sistema, sino detalles de consistencia de datos, trazabilidad, respaldos y experiencia de usuario que conviene corregir antes de ampliar funcionalidades.

### Resultados de las comprobaciones

| Comprobación | Resultado |
|---|---|
| Pruebas automatizadas (`pytest`) | Todas aprobadas en la ejecución revisada |
| Análisis Ruff | `All checks passed!` |
| Estado de migraciones | `d3f5a9b2c741 (head)` |
| Detección de cambios de esquema | Sin nuevas operaciones detectadas |
| Integridad SQLite | `ok` |
| Claves foráneas SQLite | 0 violaciones |
| Recursos precacheados por el service worker | Las rutas comprobadas existen |
| Estado Git | Hay cambios locales acumulados de las fases 1–3; no se creó commit ni se hizo push |

> Estas comprobaciones no sustituyen pruebas manuales de todos los flujos, navegadores, dispositivos ni escenarios de concurrencia.

---

## 2. Hallazgos y correcciones prioritarias

Los niveles de prioridad son: **P0** crítico/bloqueante, **P1** alta, **P2** media y **P3** mejora planificable.

| ID | Prioridad | Hallazgo | Riesgo / impacto | Recomendación |
|---|---|---|---|---|
| F01 | P1 | Al editar una orden se devuelven al inventario todas sus piezas y luego se vuelven a consumir todas, incluso si solo se modifican notas, técnico o fechas. | El saldo puede quedar igual, pero el historial acumula movimientos artificiales y pierde claridad. | Comparar las piezas anteriores con las nuevas y registrar únicamente diferencias. No generar movimientos si la composición no cambió. |
| F02 | P2 | Las categorías de cliente disponibles en el registro no coinciden completamente con las categorías manejadas por el modelo. | Clasificación inconsistente y filtros/reportes poco fiables. | Definir una única lista central de tipos de cliente y reutilizarla en formularios, validación, modelo y reportes. |
| F03 | P2 | La numeración de órdenes depende de la última orden y contempla reintento ante colisión. | En concurrencia pueden producirse intentos simultáneos; borrar la última orden puede permitir reutilizar numeración. | Implementar contador transaccional por año o secuencia persistente. No reutilizar números eliminados. |
| F04 | P1 | El respaldo de base de datos no garantiza por sí solo incluir las fotografías almacenadas en el sistema de archivos. | Una restauración podría recuperar órdenes sin sus fotos de recepción/entrega. | Crear respaldo integral de base de datos y `static/uploads`, con manifiesto, fecha, integridad y procedimiento de restauración probado. |
| F05 | P2 | El registro público debe validar en servidor el tipo de cliente contra valores permitidos. | Datos manipulados o categorías inesperadas pueden entrar aunque el formulario visual limite opciones. | Validar contra la lista centralizada y rechazar valores desconocidos. |
| F06 | P2 | Algunas excepciones se muestran al usuario mediante `str(e)`. | Puede revelar detalles internos y generar mensajes confusos. | Registrar el detalle técnico en logs y mostrar mensajes genéricos con identificador de incidencia cuando corresponda. |
| F07 | P2 | La trazabilidad de los cambios de estado de una orden puede ampliarse. | Es difícil reconstruir quién cambió el estado, cuándo y por qué, y medir tiempos de reparación. | Crear historial de estados con estado anterior/nuevo, usuario, fecha y observación. |
| F08 | P2 | Los importes monetarios usan tipos `Float` en partes del modelo. | Los decimales binarios pueden producir pequeñas imprecisiones en cálculos y acumulados. | Migrar cuidadosamente a `Decimal`/`Numeric(12,2)` o unidades menores enteras, con respaldo y pruebas de migración. |
| F09 | P2 | El menú móvil muestra accesos de inventario para el rol proveedor aunque las pruebas confirman que ese rol no tiene permiso. | La interfaz ofrece enlaces que terminan en acceso denegado. | Ocultar esos enlaces o definir explícitamente un inventario de proveedor con permisos limitados. |

### Notas de seguridad y validación

- El registro es público; debe tener validación estricta de entradas, protección anti-spam y límites de frecuencia.
- Mantener los controles de acceso en el servidor aunque se oculten enlaces en la interfaz.
- Conservar la protección existente contra redirecciones externas no autorizadas en el login.
- No registrar contraseñas, tokens ni datos sensibles en logs.

---

## 3. Mejoras funcionales propuestas

| ID | Prioridad sugerida | Mejora | Beneficio esperado |
|---|---|---|---|
| M01 | P1 | Presupuestos detallados por mano de obra, piezas, descuentos e impuestos configurables. | Mayor claridad para el cliente y control del taller. |
| M02 | P1 | Aprobación o rechazo del presupuesto por el cliente, con fecha y evidencia. | Evita iniciar trabajos sin autorización documentada. |
| M03 | P1 | Historial por impresora/equipo, asociado a cliente, órdenes y reparaciones anteriores. | Diagnóstico más rápido en visitas repetidas. |
| M04 | P1 | Gestión de garantía de reparación y piezas, con vencimiento y condiciones. | Mejor control de reclamaciones y reingresos. |
| M05 | P2 | Registro estructurado de diagnóstico, síntomas, pruebas y solución aplicada. | Mejora la calidad técnica y la consulta futura. |
| M06 | P2 | Catálogo reutilizable de fallos frecuentes, soluciones y procedimientos. | Estandariza el trabajo y facilita capacitar técnicos. |
| M07 | P2 | Compras, entradas de mercancía y proveedores vinculadas al inventario. | Trazabilidad de costos y reposición. |
| M08 | P2 | Alertas de stock mínimo y piezas reservadas para órdenes. | Reduce retrasos por falta de piezas. |
| M09 | P2 | Cálculo de rentabilidad por orden, tipo de reparación y período. | Permite conocer qué trabajos generan mejores resultados. |
| M10 | P2 | Caja, cuentas por cobrar, pagos parciales y saldo pendiente por orden. | Control financiero más completo. |
| M11 | P2 | Notificaciones de cambios de estado y avisos de equipo listo para recoger. | Reduce llamadas manuales y mejora atención. |
| M12 | P2 | Firma o conformidad del cliente en recepción y entrega. | Evidencia de condiciones y aceptación. |
| M13 | P2 | Código QR por orden para localizar rápidamente el expediente. | Agiliza recepción y consulta. |
| M14 | P3 | Exportaciones configurables de órdenes, clientes, inventario y finanzas. | Facilita informes y análisis externo. |
| M15 | P3 | Importación controlada de datos con vista previa y validación. | Reduce trabajo manual al migrar información. |
| M16 | P3 | Soporte multidivisa configurable, si la operación lo requiere. | Permite registrar operaciones en distintas monedas sin mezclar tasas. |

Las mejoras financieras deben diseñarse con reglas claras de redondeo, moneda, fecha de pago, anulaciones y auditoría. No conviene implementarlas como simples campos añadidos a la orden.

---

## 4. Mejoras visuales y de experiencia de usuario

La revisión de código encontró una hoja `static/css/custom.css` extensa (más de 3.400 líneas) y plantillas principales grandes. Esto es una señal de deuda de mantenibilidad, no una prueba por sí sola de que el diseño se vea mal. La auditoría fue principalmente estática; no se realizó una inspección visual interactiva exhaustiva de cada pantalla.

| ID | Prioridad sugerida | Área | Propuesta |
|---|---|---|---|
| V01 | P1 | Identidad visual | Definir un sistema visual coherente: logotipo, paleta, tipografía, iconografía y estilos de botones. |
| V02 | P1 | Dashboard | Priorizar órdenes activas, pendientes, listas para entregar, ingresos y alertas de inventario. Evitar saturación de tarjetas. |
| V03 | P1 | Órdenes | Mejorar la jerarquía de información y separar recepción, diagnóstico, presupuesto, reparación y entrega en secciones o pestañas claras. |
| V04 | P1 | Formularios | Agrupar campos relacionados, indicar obligatorios, mostrar errores junto al campo y conservar datos cuando haya errores. |
| V05 | P1 | Móvil | Revisar tablas, filtros, botones y formularios en pantallas estrechas; evitar desplazamiento horizontal innecesario. |
| V06 | P2 | Inventario | Hacer visibles stock actual, stock mínimo, piezas reservadas y disponibilidad real. |
| V07 | P1 | Navegación por roles | Corregir enlaces visibles que el rol proveedor no puede utilizar. |
| V08 | P2 | Fotos | Galería clara de recepción y entrega, comparación antes/después y visualización ampliada. |
| V09 | P2 | Estados | Usar etiquetas consistentes y colores accesibles para estados, sin depender solo del color. |
| V10 | P2 | Tablas | Mejorar búsqueda, filtros, paginación, ordenamiento y acciones frecuentes. |
| V11 | P2 | Feedback | Unificar mensajes de éxito/error, confirmaciones y estados de carga. |
| V12 | P3 | Accesibilidad | Revisar contraste, foco de teclado, etiquetas, tamaños táctiles y textos alternativos. |
| V13 | P3 | Preferencias | Evaluar modo oscuro y preferencias de densidad visual solo después de consolidar el tema base. |
| V14 | P3 | Microinteracciones | Añadir transiciones discretas y consistentes, evitando animaciones que ralenticen el uso. |

### Dirección visual recomendada

- Apariencia profesional de software de taller, no de plantilla administrativa genérica.
- Navegación sencilla y consistente entre escritorio y móvil.
- Acciones principales claramente diferenciadas de acciones secundarias o destructivas.
- Formularios por pasos para procesos largos, con progreso visible y posibilidad de volver sin perder información.
- Fotografías de equipos como parte central del expediente, no como adjuntos difíciles de localizar.

---

## 5. Mejoras técnicas y de mantenimiento

| ID | Prioridad | Área | Acción |
|---|---|---|---|
| T01 | P1 | Git | Retirar del seguimiento los archivos `.pyc` ya versionados mediante `git rm --cached`; mantenerlos ignorados por `.gitignore`. |
| T02 | P1 | Backups | Automatizar respaldo integral y realizar pruebas periódicas de restauración. |
| T03 | P2 | CSS | Auditar reglas duplicadas, overrides y uso de `!important`; separar estilos por componentes o módulos y definir tokens. |
| T04 | P2 | Plantillas | Extraer bloques reutilizables de `base.html` y plantillas grandes para facilitar mantenimiento. |
| T05 | P2 | Pruebas | Añadir pruebas para fotos, permisos por rol, movimientos de inventario, pagos y restauración de backups. |
| T06 | P2 | Concurrencia | Probar creación simultánea de órdenes, consumo de piezas y operaciones financieras. |
| T07 | P2 | Consultas | Revisar consultas repetidas y carga de relaciones en listados y dashboard. |
| T08 | P2 | Imágenes | Validar MIME real, tamaño, extensión, límites, nombres aleatorios y compresión/redimensionamiento. |
| T09 | P2 | PWA | Definir estrategia de versionado y actualización de caché para evitar recursos antiguos tras despliegues. |
| T10 | P2 | Logs | Centralizar logs con niveles, rotación y ocultación de datos sensibles. |
| T11 | P3 | Arquitectura | Mantener rutas, servicios, validadores y modelos con responsabilidades claras. |
| T12 | P3 | Documentación | Documentar instalación, configuración, actualización, backup y recuperación para operadores. |

### Observación sobre modo offline

El service worker permite almacenar recursos de la aplicación en caché, pero eso no equivale a disponer de operaciones de negocio sin conexión al servidor. Si se necesita trabajar cuando el servidor no está disponible, habrá que diseñar almacenamiento local, cola de operaciones, resolución de conflictos y sincronización. Debe distinguirse entre pérdida de Internet y pérdida de acceso al servidor que aloja Flask.

---

## 6. Plan de trabajo recomendado

### Fase 1 — Estabilidad y protección de datos

1. Corregir F01: movimientos de inventario por diferencias reales.
2. Corregir F04: respaldo integral de base de datos y fotografías.
3. Corregir F02 y F05: catálogo único y validación de tipos de cliente.
4. Corregir F06: errores genéricos para el usuario y detalle en logs.
5. Corregir F09: navegación coherente con permisos.
6. Retirar `.pyc` rastreados del repositorio.
7. Añadir pruebas de regresión para cada corrección.

**Estado de ejecución (29/12/2026):** implementados el ajuste diferencial de inventario, validación de tipo de cliente, mensajes genéricos con registro interno, enlaces coherentes para proveedor, retirada del seguimiento Git de los `.pyc` y creación de respaldos ZIP con base de datos, archivos de `static/uploads` y manifiesto. Se añadieron pruebas automatizadas para inventario, registro y backup. La creación del ZIP se verificó mediante una prueba directa de SQLite/ZIP.

**Validación realizada:** la suite completa de `pytest` terminó con código 0 en el entorno virtual del proyecto; `ruff check .` informó `All checks passed!`; `compileall` y `git diff --check` también finalizaron correctamente. La prueba del respaldo ZIP verificó la integridad del paquete, la base SQLite, el manifiesto y la inclusión de fotografías.

**Validación adicional:** se añadió una prueba de restauración integral que comprueba que se recuperan la base de datos y las fotos, además de una prueba de rechazo de rutas maliciosas en ZIP. La restauración web integral está conectada a la pantalla de administración.

**Incidencia posterior y corrección (29/12/2026):** la pantalla de backup devolvía HTTP 500 porque el proceso Flask seguía ejecutando la versión anterior de `routes/backup.py`, mientras la plantilla ya invocaba el endpoint `backup.descargar_completo`; Jinja produjo `BuildError`. Se reinició el proceso Flask para cargar las rutas nuevas y se añadió `test_backup_routes.py`, que verifica que la pantalla autenticada responde 200 y presenta ambas acciones integrales. La petición HTTP sin sesión redirige correctamente a `/login`.

**Criterio de salida:** suite de pruebas aprobada, inventario consistente tras editar órdenes, backup restaurado en entorno de prueba y navegación alineada con permisos.

### Fase 2 — Rediseño visual y usabilidad

1. Consolidar los tokens de color, tipografía, espaciado, radios, sombras e iconos existentes, evitando reemplazos innecesarios.
2. Rediseñar dashboard y jerarquía de indicadores.
3. Rediseñar listado y detalle de órdenes.
4. Mejorar formularios y flujo de recepción/entrega con fotos.
5. Optimizar inventario y navegación móvil.
6. Validar con pruebas en escritorio y móvil.

**Estado de ejecución (29/12/2026):** en curso. Se corrigió el estado del botón de descarga ZIP integral mediante un token de respuesta del servidor; la inspección real con OpenCode Browse reveló que `utils.js` sobrescribía el texto original del botón con «Procesando...» antes de que `app.js` guardara su estado. Se excluyó este formulario del manejador genérico y se versionaron `utils.js` y el service worker. La descarga real se probó en Brave: respuesta HTTP 200, ZIP de aproximadamente 6 MB, botón restaurado a «Descargar respaldo completo (.zip)», habilitado y sin errores de consola; `unzip -t` confirmó la integridad del archivo.

Se unificaron los encabezados del listado, detalle y formulario de órdenes y de la pantalla de respaldos. El listado móvil utiliza tarjetas; en escritorio la tabla emplea acciones compactas con iconos accesibles y oculta la columna de técnico en anchos donde el sidebar reduce el espacio disponible. Se corrigió el indicador del dashboard que se titulaba «Proveedores» pero mostraba piezas. La inspección del dashboard móvil detectó tarjetas demasiado estrechas; las seis tarjetas administrativas ahora ocupan una columna en teléfonos. Se comprobó también el formulario de nueva orden y la pantalla de respaldos en móvil.

**Validación de esta iteración:** suite completa de `pytest` aprobada; Ruff, sintaxis JavaScript (app.js, utils.js y sw.js), compilación Python, carga de plantillas Jinja y `git diff --check` aprobados. OpenCode Browse 0.5.2 inspeccionó Brave real en escritorio y en emulación móvil de 390 × 844. Se verificó ausencia de desbordamiento horizontal en el listado y dashboard, las cuatro acciones visibles en la tabla de escritorio y cero errores de consola durante la prueba de descarga.

Se continuó con los listados de inventario, clientes y técnicos. En móvil ahora se muestran tarjetas específicas con los datos relevantes y acciones visibles; las tablas quedan reservadas a escritorio. En inventario se conserva el aviso visual de stock bajo y se muestran existencia, precio, mínimo, código y proveedor cuando están disponibles. En clientes se conservan teléfono, dirección, tipo y acciones de edición/eliminación; en técnicos, especialidad, estado y acciones. Los formularios de eliminación mantienen su token CSRF. Se añadieron pruebas de regresión para las tres vistas y se aumentó el área táctil de sus botones a 42 px.

La inspección con OpenCode Browse en Brave, a 390 × 844, confirmó que las tarjetas se muestran y las tablas quedan ocultas en las tres páginas, sin desbordamiento horizontal del documento. En la base de datos de desarrollo visible en el navegador no había piezas de inventario, por lo que se comprobó el estado vacío; la prueba automatizada cubre además el caso con pieza registrada. La hoja CSS se versionó como 20261229-7 y el service worker como sgmegaprintlab-v1.2.4.

**Validación adicional de esta iteración:** suite completa de pytest aprobada después de implementar las tres vistas; Ruff, sintaxis JavaScript, compilación Python y git diff --check aprobados. Tras el último ajuste de área táctil se repitieron las pruebas dirigidas de listados, órdenes y dashboard, además de Ruff y diff check, con resultado correcto.

Se avanzó en el flujo de recepción y entrega de equipos. Los formularios de alta y edición y el detalle de la orden ahora muestran límites de selección de fotos y estado de la selección; el navegador valida antes del envío un máximo de 10 imágenes, 8 MB por imagen y 32 MB en conjunto. Se mejoró la cuadrícula fotográfica para móviles y el tamaño táctil de los controles. La validación definitiva del contenido de imagen y los límites del servidor se mantienen en el servicio de fotos.

Se añadió «Compartir PDF» al detalle de la orden. El navegador obtiene el comprobante autenticado y, si admite compartir archivos, ofrece el PDF a la hoja nativa de compartir (incluido correo o mensajería). En navegadores sin soporte para compartir archivos, descarga el comprobante y prepara un correo con asunto y texto, indicando que se adjunte el PDF manualmente; el navegador no permite adjuntar automáticamente archivos mediante mailto. La descarga PDF real se verificó en Brave con HTTP 200, MIME application/pdf y un archivo de 24.708 bytes.

Se incorporaron pruebas para la subida de fotos de recepción y entrega, rechazo de tipos inválidos, presencia del control de compartir y descarga PDF. La suite completa de pytest, Ruff, comprobaciones de sintaxis JavaScript, compilación Python, carga de las tres plantillas Jinja y git diff --check finalizaron correctamente. OpenCode Browse comprobó en Brave a 390 × 844 la cuadrícula de dos columnas, controles de archivo de 48 px y ausencia de desbordamiento horizontal; también se probó la vista previa de una imagen y el rechazo de una selección de 11 fotos. La prueba de la hoja nativa de compartir quedó limitada por la toma de control del depurador al abrir la interfaz del sistema, por lo que debe verificarse en un teléfono real. También se comprobó el formulario de edición a 390 × 844, que carga el selector de fotos de entrega y su estado informativo.

Versiones: CSS 20261229-9, JavaScript app.js 20261229-2 y service worker sgmegaprintlab-v1.2.6.

**Criterio de salida:** pantallas principales coherentes, utilizables con teclado y táctil, sin enlaces engañosos ni controles inaccesibles.

**Iteración adicional de Fase 2 — detalle, comprobante y trazabilidad (29/12/2026):** se conectó el seguimiento de la orden a la bitácora inmutable `audit_log`, que ya registra altas y cambios de `Orden` en la misma transacción. El endpoint `/api/ordenes/<id>/historial`, que antes devolvía siempre un array vacío, ahora entrega las transiciones reales en orden cronológico, con estado anterior/nuevo, fecha, hora y usuario responsable. No se creó una tabla duplicada ni se inventaron marcas de tiempo para órdenes históricas que carezcan de auditoría.

El detalle de la orden incorpora una línea de tiempo accesible y adaptable a móvil, destacando el estado actual y mostrando las etapas registradas (recepción, diagnóstico, reparación, listo para entregar y entregado; también se reflejan estados intermedios como espera de piezas y cancelación). El comprobante HTML imprimible y el PDF descargable incluyen una sección de seguimiento con fechas y responsables, solo cuando existe evidencia en la bitácora. Se mantuvieron las transiciones permitidas de la máquina de estados existente.

Se añadieron pruebas para el registro cronológico, la API protegida, la representación en el detalle, la inclusión en el comprobante HTML y la generación de PDF real con historial. Pruebas dirigidas aprobadas; suite completa de `pytest` aprobada. Ruff, sintaxis JavaScript, compilación Python y `git diff --check` aprobados tras corregir un import innecesario detectado por Ruff. CSS versionado como 20261229-10 y service worker como sgmegaprintlab-v1.2.7. OpenCode Browse inspeccionó el detalle en Brave a 390 × 844: línea de tiempo visible, estado y fecha/responsable correctos, sin desbordamiento horizontal. El comprobante HTML devolvió HTTP 200 y mostró el historial. El PDF real devolvió HTTP 200, application/pdf y 25.040 bytes; la API respondió HTTP 200 con el evento de recepción real. El servidor quedó reiniciado con la nueva versión.

### Fase 3 — Funcionalidad de negocio

1. Presupuestos y aprobación del cliente. **Primer bloque implementado en local; migrado y validado automáticamente.**
2. Historial de equipo por dispositivo. **Implementado en local en esta iteración; sin cambios de esquema.**
3. Garantías y reingresos. **Primer flujo implementado en local; pendiente ampliar condiciones de cobertura, garantías por piezas y aceptación manual.**
4. Pagos parciales y cuentas por cobrar. **v1 implementada: cobros parciales, saldo por moneda, métodos y anulaciones auditadas; pendiente integrar caja y egresos.**
5. Compras, proveedores y alertas de stock.
6. Reportes de rentabilidad.

**Avance del primer bloque (29/12/2026):** se incorporaron presupuestos versionados con instantánea de conceptos, piezas/materiales y mano de obra, moneda explícita (CUP/USD/MLC), descuento, porcentaje e importe de impuesto, total calculado con `Decimal` y redondeo monetario, validez y observaciones. Cada versión conserva sus líneas y precios históricos aunque después cambie el inventario o la orden. Las nuevas versiones sustituyen solo presupuestos anteriores pendientes, sin borrar el historial.

El taller puede registrar aprobación o rechazo comunicado por el cliente, guardando nombre de quien responde, medio de comunicación, fecha/hora y referencia/evidencia. La interfaz aclara que se trata del registro interno de una confirmación, no de una firma electrónica ni de una aprobación automática del cliente. Los presupuestos vencidos no pueden aprobarse. Si cambian piezas, cantidades, descripciones o mano de obra después de emitir/aprobar, la versión anterior queda sustituida automáticamente y debe emitirse otra; el sistema impide avanzar a reparación, listo o entrega mientras la última versión no esté aprobada; las órdenes antiguas sin presupuesto conservan su flujo actual. Se añadió vista de detalle, documento imprimible, resumen en la orden y auditoría de presupuesto/líneas.

Se crearon las migraciones Alembic `9a2f7c1d4e60` y `a7c4e92b1f60`, probadas desde una base vacía hasta HEAD, con índices y claves foráneas correctas. La prueba de migración existente se actualizó para verificar las nuevas tablas y la idempotencia. Pruebas dirigidas cubren cálculo de descuento/impuesto, instantáneas, aprobación/rechazo, auditoría de creación y respuesta, bloqueo por falta de aprobación, vencimiento, versiones sustituidas, invalidación de aprobaciones cuando cambian los importes, auditoría y vistas HTML. **Actualización de base local (29/12/2026):** antes de migrar se generó `taller_impresoras/backup/taller_completo_20261229_121407.zip` (6.029.448 bytes), con la base y 12 archivos de uploads. `ZipFile.testzip()` devolvió `None`, el manifiesto confirmó `incluye_uploads: true` y la copia SQLite pasó `validar_sqlite`. Después se detuvo Flask, se aplicó la migración a la base operativa local y Alembic confirmó primero `9a2f7c1d4e60 (head)` y luego `a7c4e92b1f60 (head)`, que deja CUP como valor predeterminado coherente con la configuración del taller. Las dos tablas nuevas existen, los conteos iniciales son cero y `PRAGMA foreign_key_check` no reporta violaciones. Antes de la segunda migración se creó otro respaldo integral verificado: `taller_impresoras/backup/taller_completo_20261229_121824.zip` (6.029.978 bytes, 12 archivos de uploads). La columna `moneda` fue comprobada con default `CUP`. Después de aplicar ambas migraciones se generó además el respaldo posterior `taller_impresoras/backup/taller_completo_20261229_121929.zip` (6.030.257 bytes), con 12 archivos de uploads y SQLite validado, para conservar un punto de recuperación ya en HEAD. El servidor Flask fue iniciado de nuevo. La base operativa no recibió presupuestos de prueba ni se modificaron órdenes existentes.

**Criterio de salida:** cada flujo cuenta con permisos, validaciones, auditoría y pruebas automatizadas. Para presupuestos: migración probada en base temporal, respaldo de la base real, actualización aplicada y validación manual del flujo sin alterar órdenes existentes.

**Iteración de historial por dispositivo (29/12/2026):** se añadió el expediente de servicios por impresora/equipo registrado, accesible desde el listado de dispositivos y desde el detalle de cada orden. La pantalla identifica marca, modelo, serie y cliente, y lista las órdenes asociadas en orden cronológico inverso, con problema reportado, diagnóstico, estado, fechas, indicadores de reingreso y vigencia de garantía cuando existe información. En móvil se presenta como tarjetas y en escritorio como tabla. El historial solo muestra órdenes cuyo `dispositivo_id` coincide exactamente; no intenta inferir ni vincular retrospectivamente órdenes antiguas sin dispositivo asociado. No se añadieron columnas ni migraciones.

**Validación:** se añadieron pruebas para filtrar órdenes por dispositivo, mostrar datos de garantía/reingreso, enlazar desde el detalle de orden y exigir autenticación. Las pruebas dirigidas pasaron (7); la suite completa pasó al 100%; Ruff, `compileall` y `git diff --check` finalizaron con código 0.

**Iteración de garantías y reingresos (29/12/2026):** se incorporó al formulario de edición la duración de garantía en meses (0–60; 0 significa sin garantía). La fecha de vencimiento se calcula desde la fecha real de entrega y se recalcula si se modifica la duración de una orden ya entregada. El detalle muestra la vigencia y ofrece «Registrar reingreso» solo cuando la orden está entregada, la garantía sigue vigente y el equipo está asociado a un dispositivo.

El nuevo flujo crea una orden independiente vinculada a la original, conservando cliente y equipo, con estado Recibido, marca de reingreso y tipo de orden garantía. Se registra en auditoría como una nueva orden y aparece en el historial del dispositivo. La interfaz y las notas internas advierten que el vínculo no demuestra por sí mismo que la avería esté cubierta ni que el trabajo sea gratuito; el técnico debe evaluar la causa y las condiciones. Se corrigió también el texto de ayuda que anteriormente prometía reingresos gratuitos automáticamente. Durante la inspección de la edición de órdenes con OpenCode Browse se detectaron dos llamadas AJAX a rutas inexistentes (`/api/clientes/.../dispositivos` y `/api/piezas`); se sustituyeron por URLs generadas desde los endpoints reales del blueprint y se añadieron pruebas para ambas APIs y el HTML. No se añadieron columnas ni migraciones.

**Validación:** 5 pruebas nuevas cubren visualización de garantía, creación y vínculo del reingreso, rechazo de garantía vencida, cálculo del vencimiento desde entrega y límites de duración; 2 pruebas adicionales verifican URLs y respuestas de las APIs del formulario. Las pruebas dirigidas de garantía, historial y APIs pasaron (10); suite completa aprobada al 100%, Ruff, compilación Python y `git diff --check` aprobados. OpenCode Browse inspeccionó en Brave el expediente real de un dispositivo (HTTP 200, tabla y enlace a orden), el formulario de edición (campo de duración de garantía visible) y el detalle de orden (presupuesto y línea de tiempo), sin modificar registros reales.

**Iteración de pagos y cuentas por cobrar v1 (29/12/2026):** se añadió la tabla `pagos_orden` y el modelo `PagoOrden`, con referencia a la orden y, cuando existe, al presupuesto aprobado que originó el importe. Cada registro conserva importe `Numeric(12,2)`, moneda, método (efectivo, transferencia, tarjeta u otro), referencia opcional, fecha/hora y usuario receptor. Los pagos anulados no se eliminan ni se editan: se conserva el importe original, el usuario, fecha y motivo obligatorio de anulación; la bitácora de auditoría registra altas y anulaciones.

El detalle de la orden muestra total, abonado activo y saldo pendiente, junto al historial de cobros y anulaciones. OpenCode Browse comprobó en Brave el detalle real de órdenes a 390 × 844; una vez estabilizado el viewport, `document.documentElement.scrollWidth` y `document.body.scrollWidth` quedaron en 375 px, sin desbordamiento horizontal. No se registraron cobros en las órdenes operativas para hacer la inspección. Se admiten pagos parciales y totales; el servidor impide importes no positivos, superar el saldo, cobrar órdenes canceladas o cobrar si existe un presupuesto pendiente/rechazado/sustituido en vez de uno aprobado. Para órdenes antiguas sin presupuesto se mantiene compatibilidad interpretando su importe histórico en CUP. La moneda no se elige en el formulario: se deriva del presupuesto aprobado o CUP para órdenes heredadas. Los pagos en monedas diferentes se conservan separados, sin tasa ni conversión automática. Solo el administrador puede registrar y anular pagos; técnicos pueden consultar el resumen desde el detalle.

Se añadió la migración `c8d4a1f2b690_pagos_parciales_orden.py`, que crea el libro de pagos con claves foráneas e índices. La migración completa desde una base vacía e idempotencia se verificaron en SQLite temporal. Antes de aplicarla a la base local se generó `taller_impresoras/backup/taller_completo_20261229_125121.zip`, con SQLite y 12 uploads; el ZIP pasó `testzip()` y contiene la base y los archivos subidos. La migración se aplicó a la base local después de respaldarla; Alembic confirmó `c8d4a1f2b690 (head)`, la tabla y sus cuatro índices existen, `PRAGMA foreign_key_check` no reporta violaciones y la tabla comenzó con cero pagos. La base operativa no recibió pagos de prueba. Después de la migración se creó el respaldo integral posterior `taller_completo_20261229_130314.zip`, con la tabla de pagos ya disponible, SQLite válido y 12 archivos de uploads.

**Validación:** 11 pruebas nuevas cubren pago parcial y saldo, rechazo de sobrepago y de segundo cobro excesivo, bloqueo por presupuesto no aprobado, compatibilidad CUP para órdenes antiguas, anulación con motivo y recálculo, rechazo de motivo insuficiente, separación USD/CUP incluso al cambiar la moneda de una nueva versión, permisos de técnico y auditoría de altas/anulaciones. Pruebas dirigidas y migraciones aprobadas; suite completa aprobada al 100% después de incorporar los 11 casos de pagos; la prueba de migración desde base vacía e idempotencia también pasó. Ruff, `compileall`, sintaxis JavaScript y `git diff --check` aprobados.

**Límite deliberado de esta entrega:** esto registra cobros por orden y cuentas por cobrar, no una caja contable completa. La tabla heredada `gastos` carece de moneda, categoría financiera y medio de desembolso; no se deben mezclar esos gastos con cobros multidivisa ni declarar utilidad neta todavía.

**Alcance actual:** se prioriza el flujo diario de reparación. Caja, egresos, arqueos y conciliación quedan aplazados fuera del alcance actual; no se implementarán salvo que el usuario los solicite expresamente.

### Fase 4 — Optimización y distribución

1. Optimizar imágenes y consultas.
2. Mejorar estrategia PWA según necesidad real de operación offline.
3. Revisar rendimiento y compatibilidad.
4. Preparar documentación de instalación y actualización.
5. Ejecutar pruebas de aceptación y preparar release.

**Criterio de salida:** instalación reproducible, restauración documentada, pruebas de aceptación aprobadas y versión lista para distribuir.

### Fase 5 — Acciones rápidas y flujo guiado de reparación (v1 implementada; mejoras pendientes)

Esta fase agrupa mejoras de interacción para que el técnico avance el trabajo desde el detalle sin depender del formulario completo. Las acciones reutilizan la máquina de estados existente y no sustituyen las validaciones del servidor.

1. Añadir acciones contextuales en el detalle según estado. **Implementado:** iniciar diagnóstico, guardar diagnóstico sin cambiar de etapa, esperar piezas, iniciar reparación, marcar listo, reabrir reparación y registrar entrega. La cancelación y los ajustes de piezas permanecen en edición completa.
2. Aplicar requisitos antes de avanzar. **Implementado:** el servidor exige diagnóstico antes de solicitar piezas, iniciar reparación o cerrar la orden; exige aprobación del último presupuesto para iniciar reparación, marcar listo o entregar. Guardar el diagnóstico sin cambiar de etapa no exige aprobación. La interfaz explica los requisitos; la foto de entrega se recomienda, pero no se impone como bloqueo.
3. Registrar observación breve asociada al cambio. **Implementado:** se guarda en `orden_notas` con usuario y fecha/hora, y se muestra en el detalle. El diagnóstico puede editarse/guardarse en línea desde la misma pantalla. Las acciones de cierre y reapertura muestran confirmación y resumen del efecto. La bitácora de auditoría registra el cambio de estado.
4. Mantener el formulario completo de edición como alternativa. **Implementado:** las acciones rápidas no sustituyen la edición ni duplican movimientos de inventario.
5. Validación funcional, responsive, permisos, doble envío, CSRF y transiciones válidas/prohibidas. **Validado:** 12 pruebas específicas de acciones rápidas, suite completa de 156 pruebas aprobada, Ruff, compilación Python, sintaxis JS y diff check limpios; Brave confirmó la transición real y la persistencia de observaciones a 390 × 844 y escritorio 1366 × 768, sin desbordamiento horizontal.

**Criterio de salida:** ninguna acción permite saltos de estado ni omite la aprobación requerida; cada observación queda vinculada al usuario y la orden.



### Fase 5.2 — Solicitudes/reservas de piezas y módulos opcionales (v1 implementada)

**Objetivo:** reducir pasos al técnico y evitar que una pieza reservada para una orden aparezca como libre para otra, sin descontar stock antes de utilizarla.

1. Solicitar piezas desde el detalle de la orden. **Implementado:** el técnico selecciona una pieza del catálogo, cantidad y nota; el sistema consulta stock físico, reservas activas y disponibilidad.
2. Reservar sin descontar. **Implementado:** si hay stock, se crea reserva activa; si no alcanza, se conserva una solicitud pendiente que puede reservarse después de reponer existencias.
3. Confirmar consumo o liberar. **Implementado:** al confirmar uso se registra la salida del inventario, se añade la pieza a la orden y se recalcula su total. Liberar no crea movimientos. No se permite consumir dos veces la misma reserva.
4. Mantener consistencia. **Implementado:** el inventario muestra físico/reservado/disponible; la edición manual no puede reducir stock por debajo de reservas; el cierre/cancelación de una orden libera solicitudes/reservas sin consumir. Las operaciones quedan en auditoría.
5. Configuración de módulos. **Implementado:** nueva sección `Configuración → Módulos` para activar/desactivar Presupuestos y aprobación, Pagos y saldos, y Solicitudes/reservas de piezas. La configuración se guarda en `configuracion`, todos vienen activos por defecto, se bloquean rutas en servidor y no se eliminan datos históricos. No se permite desactivar reservas con solicitudes/reservas activas. Órdenes, clientes, inventario base y técnicos permanecen esenciales.
6. Migración `d3f5a9b2c741`. **Aplicada:** tabla `reservas_piezas` e índices por orden, pieza, estado y fecha.

**Criterio de salida:** reservar no modifica el stock físico; solo confirmar uso genera movimiento de salida; la disponibilidad descuenta reservas; módulos apagados no admiten operaciones por URL directa y conservan historial.

### Fase 5.3 — Panel central de solicitudes de piezas (v1 implementada)

**Objetivo:** que el administrador pueda atender las solicitudes de piezas sin entrar una por una en las órdenes.

1. Crear el panel /inventario/solicitudes, enlazado desde el inventario y el menú de administración. **Implementado:** resumen de pendientes y reservas activas, filtros por estado y vista de hasta 300 registros recientes.
2. Mostrar contexto operativo. **Implementado:** número de orden, cliente, impresora/equipo, pieza, cantidad, observación, solicitante, fecha y stock físico/reservado/disponible.
3. Atender solicitudes pendientes. **Implementado:** acción Reservar ahora que vuelve a calcular la disponibilidad en el servidor; reserva cuando alcanza el stock y mantiene la solicitud pendiente si no alcanza. No descuenta inventario.
4. Permisos y módulos. **Implementado:** panel global solo para administradores; la ruta y la acción quedan bloqueadas si el módulo Reservas está desactivado. Acceso desde escritorio y menú móvil.
5. Pruebas. **Validado:** 6 pruebas nuevas cubren listado, reserva sin consumo, stock insuficiente, filtros, módulo desactivado y permisos. Suite completa de 377 pruebas aprobada; Ruff, compileall, JS y git diff --check limpios. Brave real verificó fila y acción, alerta de confirmación, estado reservado y layout móvil 390 × 844 sin overflow horizontal.
6. No requiere migración de base de datos. La prueba visual creó una pieza/reserva temporal en la DB local y ambos registros se eliminaron al terminar; al cierre quedan 2 órdenes, 0 piezas y 0 reservas.

**Criterio de salida:** el administrador puede revisar y reservar desde un único panel; la disponibilidad se recalcula en servidor; reservar no modifica el stock físico; el consumo sigue confirmándose desde la orden.

### Fase 6 — Caja, egresos y conciliación multidivisa (aplazada / fuera de alcance actual)

Esta fase se conserva documentada como posible ampliación futura, pero queda expresamente aplazada por decisión del usuario. La prioridad actual es facilitar la recepción, diagnóstico, reparación y entrega de equipos.

1. Definir saldos separados para CUP, USD y MLC; no convertir monedas automáticamente.
2. Registrar ingresos no asociados a órdenes, egresos, compras, retiros y ajustes con categoría, método, referencia, usuario y evidencia.
3. Incorporar apertura y cierre de caja por turno/usuario, arqueo esperado frente a efectivo contado y diferencias justificadas.
4. Separar efectivo, transferencias y otros medios; no asumir que una transferencia incrementa el efectivo físico.
5. Diseñar tratamiento explícito de gastos históricos sin moneda: conservarlos como históricos no clasificados hasta que el administrador los revise, sin inventar una moneda.
6. Añadir conciliación, informes por moneda/medio/categoría, permisos y auditoría append-only.
7. Probar anulaciones, ajustes, concurrencia, arqueos, respaldos y migraciones.

**Criterio de salida:** ningún reporte suma monedas distintas; cada movimiento es trazable; caja física concilia con ingresos y egresos en efectivo; las diferencias de arqueo requieren motivo y usuario.

---

## 7. Método de implementación

Para cada cambio se recomienda seguir este ciclo:

1. Crear una rama o punto de restauración antes de modificar.
2. Identificar archivos, modelos, rutas y pantallas afectadas.
3. Implementar un cambio pequeño y aislado.
4. Añadir o actualizar pruebas automatizadas.
5. Ejecutar `pytest` y `ruff check .`.
6. Probar manualmente el flujo afectado.
7. Actualizar este documento con estado, fecha y commit.
8. Confirmar con el usuario antes de pasar a cambios funcionales de mayor alcance.

### Registro de avance

| Fecha | ID / fase | Trabajo realizado | Resultado | Commit |
|---|---|---|---|---|
| 2026-12-29 | Auditoría inicial | Revisión estática, pruebas, Ruff, migraciones e integridad SQLite. | Auditoría completada; no se modificó código. | `35a578a` (HEAD revisado) |
| 2026-12-29 | Fase 1 | Ajuste de inventario por diferencias, respaldo ZIP integral, validación de tipo de cliente, mensajes de error genéricos, navegación por rol y limpieza de bytecode rastreado. | Implementada; suite `pytest` y Ruff aprobados; ZIP y restauración integral cubiertos por pruebas. El usuario confirmó que la pantalla de backup funciona correctamente. | Pendiente |
| 2026-12-29 | Fase 2 (en curso) | Estado de descarga ZIP corregido tras prueba real; tabla de órdenes compacta, tarjetas móviles, dashboard móvil a una columna, encabezados y navegación visual. | Suite completa, Ruff, JS, Jinja y diff aprobados. Brave real inspeccionado con OpenCode Browse; descarga HTTP 200 y ZIP íntegro; consola sin errores; no se observó overflow horizontal en listado/dashboard. | Pendiente |
| 2026-12-29 | Fase 2 (listados móviles) | Tarjetas responsivas para inventario, clientes y técnicos; tablas solo en escritorio; acciones táctiles de 42 px; pruebas de regresión y versionado CSS/SW. | Suite completa aprobada tras implementar; pruebas dirigidas, Ruff y diff aprobados tras ajuste final. OpenCode Browse verificó tarjetas visibles y ausencia de overflow horizontal a 390 × 844. | Pendiente |
| 2026-12-29 | Fase 2 (fotos y comprobantes) | Validación previa de selección de fotos; galería móvil optimizada; acción de compartir PDF con Web Share API y alternativa descarga + correo; pruebas de rutas y archivos. | Suite completa, Ruff, JS, Jinja y diff aprobados. PDF real HTTP 200; previsualización y límite de 10 fotos probados en Brave móvil. Compartir nativo pendiente de aceptación en teléfono real. | Pendiente |
| 2026-12-29 | Fase 2 (detalle y trazabilidad) | Línea de tiempo conectada a `audit_log`; endpoint de historial; seguimiento en comprobante HTML y PDF; estilos responsive y pruebas. | Suite completa, Ruff, JS, compilación y diff aprobados. PDF real HTTP 200 (~25 KB); detalle móvil a 390 × 844 sin overflow; comprobante HTML y API de historial HTTP 200. | Pendiente |
| 2026-12-29 | Fase 3 (garantías y reingresos v1) | Duración de garantía editable, cálculo desde entrega, reingreso vinculado a orden original, validación de vigencia y avisos de cobertura pendiente. | 5 pruebas nuevas; suite completa, Ruff, compileall y diff check aprobados; sin migración ni alteración de registros operativos. | Pendiente |
| 2026-12-29 | Fase 3 (historial por dispositivo) | Vista de expediente por equipo, acceso desde dispositivos y órdenes, historial ordenado, indicador de reingresos/garantía y diseño responsive. | 7 pruebas dirigidas y suite completa aprobadas; Ruff, compileall y diff check limpios; sin migración ni cambios en datos operativos. | Pendiente |
| 2026-12-29 | Fase 5 (acciones rápidas v1) | Acciones contextuales desde el detalle; diagnóstico editable/guardable en línea sin cambiar etapa; validación antes de solicitar piezas o iniciar/cerrar reparación; confirmaciones con resumen de efecto para listo, reapertura y entrega; observaciones vinculadas al usuario y fecha; notas visibles en el expediente. | 12 pruebas específicas y suite completa de 156 pruebas aprobadas en esa iteración; Ruff, compileall, JS y diff check aprobados; Brave confirmó guardar diagnóstico y observaciones desde el detalle a 390 × 844 y 1366 × 768, sin overflow horizontal. | Pendiente |
| 2026-12-29 | Fase 5.2 (reservas y módulos) | Solicitudes y reservas de piezas sin descontar stock; confirmación de consumo; liberación; disponibilidad física/reservada; protección de stock reservado; módulos opcionales de Presupuestos, Pagos y Reservas en Configuración de admin. | 51 pruebas dirigidas aprobadas; suite completa de 174 pruebas aprobada; Ruff, compileall, JS y diff check aprobados; OpenCode Browse confirmó el panel de módulos y el flujo de reserva/liberación en 390 × 844 y 1366 × 768 sin overflow; backup posterior con SQLite ok, FK vacío y 12 uploads; migración `d3f5a9b2c741` aplicada tras backup integral pre-migración verificado. | Pendiente |
| 2026-12-29 | Fase 3 (presupuestos v1) | Presupuestos versionados, conceptos congelados, CUP/USD/MLC, descuento/impuesto, aprobación/rechazo documentados, bloqueo de reparación sin aprobación, vista e impresión y migración Alembic. | Suite completa de pytest aprobada; Ruff, JavaScript, compilación Python y diff limpios; migración completa e idempotencia validadas en SQLite temporal y aplicadas tras backup integral; formulario inspeccionado en Brave móvil a 390 × 844 sin overflow; respaldo posterior a migración creado y verificado. Pendiente aceptación manual del ciclo de aprobación con un registro de prueba controlado. | Pendiente |

---

## 8. Alcance y limitaciones

- Los resultados de pruebas y análisis corresponden a la ejecución realizada durante esta auditoría; deben repetirse después de cada modificación.
- Los hallazgos identificados como posibles riesgos deben confirmarse con pruebas dirigidas antes de corregirlos.
- No se realizó una prueba de penetración ni una auditoría de seguridad formal.
- La inspección visual con OpenCode Browse cubrió el listado, dashboard, formularios, respaldos, historial por dispositivo y detalle de orden en los tamaños probados; no equivale todavía a una aceptación visual de todas las páginas, roles y dispositivos.
- Las recomendaciones de nuevas funcionalidades requieren definir reglas de negocio antes de implementarse.

**Conclusión actualizada (29/12/2026):** la Fase 1 está implementada y validada. La Fase 2 cuenta con mejoras sustanciales de experiencia móvil, órdenes, dashboard, fotografías y comprobantes; sigue pendiente la aceptación visual global y la prueba de compartir en un teléfono real. La Fase 3 incluye presupuestos versionados, expediente histórico por dispositivo, garantías/reingresos y pagos parciales/cuentas por cobrar v1. La Fase 5 tiene implementadas las acciones rápidas, la Fase 5.2 incorpora solicitudes/reservas de piezas y módulos opcionales con controles de servidor, y la Fase 5.3 añade el panel central de solicitudes para administración (suite completa de 377 pruebas aprobada). La migración actual es `d3f5a9b2c741`. Caja, egresos, compras y rentabilidad quedan aplazados y fuera del alcance actual.


## Fase 6.1 — Portal de clientes y solicitudes de acceso (29/12/2026)

- El registro público ya no crea fichas de cliente ni activa cuentas automáticamente.
- Se añadió migración `e4b7c2d91a60` con campos temporales de solicitud en `usuarios`.
- Las solicitudes quedan como usuarios `cliente`, `activo=0`, sin `cliente_id`; no pueden iniciar sesión.
- Panel administrativo `/usuarios/solicitudes`: aprobar vinculando una ficha activa existente o creando una ficha a partir de la solicitud; también permite rechazar sin modificar clientes.
- Portal de consulta `/ordenes/mis-ordenes`: listado paginado, filtro por estado y tarjetas de equipos/órdenes.
- Detalle `/ordenes/mis-ordenes/<id>` muestra datos públicos, notas para el cliente, historial de estados y fotos; no presenta notas internas ni importes/costes.
- Las rutas del portal filtran siempre por `current_user.cliente_id`; una orden de otra empresa responde 404.
- Las fotos de órdenes pasan a almacenamiento privado bajo `instance/uploads/ordenes` (o `FOTOS_UPLOAD_DIR`); la entrega se hace mediante `/ordenes/foto/<id>` con comprobación de pertenencia. Los archivos heredados de `static/uploads/ordenes` se movieron al almacenamiento privado local.
- El respaldo integral utiliza ahora el directorio privado de fotos.
- Pruebas añadidas en `tests/test_portal_cliente.py`; pruebas dirigidas de registro, aprobación, aislamiento, fotos, respaldos y migraciones aprobadas.
- Pendiente: completar revisión visual real de las pantallas de técnico y recepción, documentar y ensayar despliegue PythonAnywhere, y validar restauración de respaldos en un entorno limpio.
- Validación integral posterior a Fase 6.1: suite completa `pytest -q` aprobada; Ruff, `compileall`, `node --check` para `app.js`, `utils.js`, `sw.js` y `git diff --check` aprobados. La suite solo conserva warnings heredados de SQLAlchemy y un warning conocido de borrado ORM; no hay fallos.
- Se añadió `PYTHONANYWHERE_DEPLOYMENT.md` y `pythonanywhere_wsgi.example.py` como preparación; no se ha publicado ni conectado una cuenta de PythonAnywhere.


## Fase 6.2 — Espacios de trabajo por rol: técnico y recepción (29/12/2026)

**Objetivo:** simplificar la operación cotidiana del taller sin modificar el panel ni los permisos administrativos existentes.

- **Técnico:** la cuenta de usuario se vincula desde administración con una ficha de técnico. El dashboard y el listado muestran solo órdenes asignadas, ordenadas por fecha prevista de entrega y con alertas de vencimiento; los accesos por URL, detalle, edición, acciones, fotos, piezas, historial y presupuestos se comprueban también en servidor. Las cuentas técnicas antiguas sin vínculo muestran un aviso y no reciben órdenes globales.
- **Recepción:** nuevo rol independiente y panel `/recepcion/` con búsqueda, filtros, estados, datos básicos del cliente/equipo, alta de clientes y equipos, recepción de órdenes con fotos y registro de entrega únicamente cuando la orden está lista. No se muestran diagnóstico, notas internas ni importes; no puede abrir el detalle técnico ni usar acciones de reparación.
- **Administración:** mantiene el control de altas de usuarios, asignación de técnicos y gestión global. El formulario de usuario permite vincular la ficha técnica; recepción no obtiene permisos de administración.
- **Base de datos:** migración `f6a2c9d1e830` agrega `usuarios.tecnico_id` nullable e índice, sin reconstruir la tabla ni alterar cuentas existentes.
- **Validación automatizada:** suite completa `pytest` con 195 pruebas aprobadas (incluye 8 pruebas nuevas de espacios por rol); además Ruff, `compileall`, `node --check` para los JS del proyecto y `git diff --check` aprobados. Migración aplicada localmente tras respaldo SQLite previo.
- **Pendiente visual:** aceptación manual en Brave de las pantallas de técnico y recepción en escritorio y móvil; las rutas y los permisos sí están cubiertos por pruebas automatizadas.

## Revisión visual y límites de rol — 29/12/2026

- Recepción: cabecera corregida, búsqueda por número de orden, cliente, teléfono, modelo y serie; tarjetas y acciones con distribución responsive; accesos directos a alta de cliente, equipo, recepción y entrega.
- Técnico: dashboard de carga de trabajo con órdenes asignadas y prioridad por fecha; se retiran accesos a listados globales de dispositivos y altas de órdenes, que corresponden a recepción/administración.
- Seguridad: la cuenta de recepción no puede asignar técnicos manipulando el POST de alta; solo puede marcar como entregadas las órdenes listas. Las cuentas técnicas operan sobre órdenes asignadas.
- Validación tras estos cambios: `pytest -q tests/test_role_workspaces.py tests/test_migrations.py` aprobado; Ruff, `compileall`, comprobaciones JS y `git diff --check` aprobados. La suite completa también finalizó con código 0 antes del último ajuste de seguridad, que quedó cubierto por la batería dirigida.
- Cuentas de demostración: pendiente de crear tras autorización de la ejecución de preparación en la base local. Los registros se etiquetarán explícitamente como datos ficticios y estarán separados de los clientes existentes.

### Actualización de validación visual y aislamiento de roles (29/12/2026)

- Se crearon y verificaron las cuentas locales `demo_tecnico` y `demo_recepcion`, junto con un cliente QA, siete dispositivos y siete órdenes `OT-QA-001` a `OT-QA-007`. Las credenciales son exclusivamente de demostración y no deben reutilizarse en producción.
- OpenCode Browse verificó el espacio del técnico en escritorio y móvil: cinco órdenes asignadas; sin acceso a recepción ni a las rutas de alta/listado global de dispositivos. En el listado se ocultó el enlace «Nueva Orden» y el filtro de clientes quedó limitado a clientes con órdenes asignadas al técnico.
- Prueba real de interfaz a 390 px: `document.documentElement.scrollWidth` quedó en 375 px; no hay desbordamiento horizontal. El listado técnico contiene cinco filas de órdenes QA.
- La búsqueda de recepción por serie `QA-MP-003` reveló una relación incorrecta entre orden y dispositivo. Se corrigió el `outerjoin` para usar la relación `Orden.dispositivo`; verificación con cliente de pruebas: HTTP 200, una tarjeta coincidente y ninguna serie ajena.
- Se añadió una prueba de regresión para ocultar el alta de órdenes y excluir clientes sin órdenes asignadas del filtro técnico. La batería dirigida `tests/test_role_workspaces.py tests/test_migrations.py` terminó con código 0.
- Ruff, `compileall`, `node --check` de `app.js`, `utils.js`, `sw.js` y `git diff --check` aprobados tras las últimas modificaciones.
- No se realizó commit ni push. La inspección de escritorio y móvil del perfil de recepción tras la última corrección de búsqueda queda pendiente de aceptación visual final; la consulta y sus permisos se verificaron con cliente de pruebas.
- Validación final ampliada: `venv/bin/pytest -q` completó al 100% con código de salida 0 (runtime 176.89 s). Se reportaron únicamente advertencias existentes de API legacy de SQLAlchemy y una advertencia de borrado de filas en `test_inventory.py`; no hubo fallos.
- Tras reiniciar Flask, la comprobación con clientes de prueba confirmó que el listado técnico devuelve HTTP 200, oculta «Nueva Orden» y solo incluye la MIPYME asociada en el filtro; la búsqueda de recepción por `QA-MP-003` devuelve una única tarjeta. Todas las verificaciones estáticas volvieron a pasar.


## Fase 6.3 — Registro público de clientes: interacción progresiva (29/12/2026)

**Objetivo:** hacer más claro el alta de una cuenta propia para clientes y MIPYMES, sin cambiar el contrato del POST ni activar cuentas automáticamente.

- El formulario público `/registro` se reorganizó en dos pasos: **Datos del titular** (razón social/nombre, tipo de cliente, teléfono y dirección) y **Acceso al portal** (usuario y contraseña).
- Se mantiene un único formulario y los nombres de campo que consume `routes/auth.py`; la solicitud continúa pendiente de aprobación administrativa y no crea ni vincula una ficha de cliente por sí sola.
- La transición conserva la cabecera, la barra de progreso y el marco de la tarjeta. El área de contenido adapta su altura al paso siguiente; el contenido entra con un desplazamiento/fade corto y termina en altura automática estable. Atrás restaura el paso anterior.
- Accesibilidad: navegación por botones y Enter, foco trasladado al primer campo del paso nuevo, validación por etapa, confirmación de contraseña, etiquetas y anuncio del paso mediante `aria-live`. Los controles tienen área táctil mínima de 48 px.
- Movimiento reducido: con `prefers-reduced-motion: reduce` se elimina el desplazamiento y la transición de altura; el paso cambia directamente.
- Se conserva la paleta, tipografía, radios, espaciado y estados de tema de los tokens existentes. Se incrementaron el cache-buster de `custom.css` y la versión del Service Worker.
- Referencias Open UI estudiadas (guías y grabaciones):
  - Family, **Sequence of Sheets Vary in Height**, ref. `1835634269`: el mismo contenedor permanece anclado mientras cambia su altura y el contenido interno avanza entre etapas. Se adaptó la continuidad del contenedor y el cambio de altura, no el estilo visual original.
  - X, **Create New Folder Sheet**, ref. `1129711171`: el panel mantiene el contexto mientras aparece una tarea de entrada; la guía destaca conservar el foco y el valor al abrir el teclado. Se adaptó el traslado explícito del foco y la continuidad del flujo, sin copiar el bottom sheet ni el tema oscuro.
- Validación: 15 pruebas dirigidas de registro/roles aprobadas; Ruff, `compileall`, `node --check` del script inline y del Service Worker, y `git diff --check` aprobados. Un harness DOM comprobó avance tipo tap, retroceso, envío implícito por teclado, foco y ruta de movimiento reducido.
- Limitación de QA: el navegador headless de este entorno termina con SIGTRAP al iniciarse, por lo que no se pudo completar una inspección visual automatizada real ni una prueba táctil en dispositivo físico. El viewport móvil y las áreas táctiles se revisaron en el CSS, pero la aceptación visual final en Brave queda pendiente.
- No se modificó el modelo ni el proceso de aprobación, no se creó ninguna cuenta de prueba en la base activa y no se realizó commit ni push.



## Fase 6.4 — Inventario propio y registro múltiple de equipos (29/12/2026)

**Objetivo:** permitir que una cuenta cliente/MIPYME mantenga el inventario de sus impresoras sin depender de que recepción cree una orden por cada equipo.

- Nueva vista `/ordenes/mis-equipos`: muestra únicamente los dispositivos cuyo `cliente_id` coincide con la ficha vinculada a la cuenta autenticada. Muestra marca, modelo, tipo, serie, observaciones y, si existe, el estado de la última orden asociada.
- Nuevo formulario `/ordenes/mis-equipos/registrar`: permite añadir de 1 a 20 equipos por envío, con tarjetas dinámicas para agregar o quitar impresoras sin recargar la página.
- Datos capturados por equipo: tipo, marca, modelo, número de serie, problema habitual y observaciones. Tipo y marca son obligatorios; modelo y serie pueden quedar sin informar.
- Seguridad: la ruta exige rol cliente y ficha vinculada; el propietario se toma siempre de `current_user.cliente_id`, nunca de un campo enviado por el navegador. Se comprueba la duplicación de series en el lote y contra el inventario global, sin distinguir mayúsculas/minúsculas. Los errores validan el lote completo y no guardan parcialmente.
- Separación operativa: registrar un equipo no crea una orden, no cambia su estado ni afirma que el taller lo haya recibido. Recepción conserva el control de la recepción física y de la creación de órdenes de servicio.
- Navegación: el dashboard del cliente, el portal de órdenes y la navegación móvil enlazan al inventario y al registro múltiple.
- Diseño y accesibilidad: se reutilizan Bootstrap y tokens/estilos existentes; controles táctiles con altura mínima de 48 px, labels asociados, contador anunciado con `aria-live`, foco en la nueva tarjeta y retorno del foco al quitarla. La animación de desplazamiento respeta `prefers-reduced-motion`.
- PWA: cache-buster CSS actualizado a `20261229-12` y Service Worker a `sgmegaprintlab-v1.2.10`.
- Validación: 26 pruebas dirigidas de portal, privacidad, duplicados, límite de 20, aislamiento y permisos aprobadas. El harness DOM aprobó 9 comprobaciones de alta/baja de tarjetas, foco, contador, límite y etiquetas. `node --check`, Ruff, `compileall` y `git diff --check` correctos. Suite completa `pytest -q` aprobada (runtime 307.53 s); permanecen advertencias legacy de `Query.get()` y una advertencia histórica de borrado de piezas en `test_inventory`.
- Limitación: no se pudo completar prueba visual en navegador real ni toque físico en dispositivo; el navegador headless del entorno sigue terminando con SIGTRAP. El flujo dinámico se verificó con DOM simulado y se verificó el HTML renderizado mediante Flask test client.
- No se crearon cuentas de prueba en la base activa. No se realizó commit ni push.
