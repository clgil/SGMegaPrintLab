# Instrucciones obligatorias para agentes — SGMegaPrintLab

## Regla permanente: OpenCode Browse

**Antes de ejecutar cada tarea, prompt o fase de desarrollo, comprobar y utilizar OpenCode Browse para inspeccionar la aplicación en el navegador real del usuario.** No asumir que la UI funciona por el mero hecho de que compile o pasen las pruebas automatizadas.

### Flujo obligatorio para cada fase
1. Comprobar que el relay y la extensión están conectados:
   `browse status --json`
2. Consultar las pestañas disponibles:
   `browse tabs`
3. Abrir la URL local pertinente o reutilizar la pestaña del proyecto:
   `browse navigate http://127.0.0.1:5000/<ruta>`
4. Inspeccionar la estructura, controles, navegación y textos:
   `browse snapshot --tab <id>`
5. Capturar y revisar visualmente la página:
   `browse screenshot --tab <id> --fullPage`
6. Activar captura de consola antes de reproducir el flujo:
   `browse console <id> start`
   y revisar errores con:
   `browse console <id> read --errorsOnly`
   Detener la captura al terminar:
   `browse console <id> stop`
7. Probar interacciones reales relevantes: navegación, filtros, selectores de tema, formularios, diálogos, botones, carga de archivos y flujos de cada rol, según el alcance de la fase.
8. Verificar responsive en escritorio y móvil usando `browse emulate`, y revisar tanto tema claro como oscuro cuando corresponda.
9. Corregir los problemas visuales o funcionales encontrados y repetir las pruebas en el navegador.
10. Complementar siempre con pruebas automatizadas, validación de rutas, logs y `git diff --check`.

### Criterios de aceptación
- La inspección visual mediante OpenCode Browse es obligatoria para cambios de interfaz y debe intentarse también en fases funcionales cuando exista una pantalla afectada.
- Una captura o snapshot debe corresponder a la versión actual del código, no a una sesión o captura antigua.
- Revisar errores de consola y fallos de red relevantes; documentar los que no puedan corregirse.
- Probar tamaños de pantalla y roles pertinentes sin alterar ni borrar datos reales del taller.
- No declarar una fase visualmente validada si no se pudo inspeccionar el navegador real.
- Si OpenCode Browse no está disponible, diagnosticar la conexión y explicar el bloqueo. No sustituir silenciosamente esta validación por `curl`, tests de Flask o renderizado de plantillas.
- Nunca inventar capturas, resultados, interacciones ni pruebas.

### Herramientas y entorno conocidos
- CLI: `/home/megakaos/.local/bin/browse`
- Relay local: `http://127.0.0.1:19988`
- Navegador: Brave con la extensión OpenCode Browse.
- Aplicación local: `http://127.0.0.1:5000/`
- Proyecto: `/home/megakaos/Descargas/SGMegaPrintLab`

Estas instrucciones tienen prioridad en todas las fases futuras del proyecto y deben incluirse como requisito explícito al preparar cada prompt de trabajo para un agente de código.
