# TRASPASO · en qué se quedó el trabajo (máximo 40 líneas)
> Lo actualiza la IA al terminar cada sesión. La siguiente IA lo lee junto con AGENTS.md antes de empezar.

- Fecha y quién trabajó: 01/12/2026 · Claude
- Qué se pidió: publicar la voz 2.5.1 (PR #1, versión 1.12.0) y oficializar AGENTS.md y tests/casos.md.
- Qué se cambió: la rama voz-2.4 se juntó con la rama principal sin conflictos; src/00-voz-accesible.js es idéntico al motor común 2.5.1.
- Decisiones: las CURP y personas del repositorio son ficticias (confirmado por Eduardo).
- Pendiente urgente: avisar a la usuaria cuando IndexedDB no guarda (hoy falla en silencio).
- Qué NO tocar: index.html a mano; se genera con herramientas/construir.py.
- Pruebas: prueba.py 114/114 · prueba_accesibilidad.py 21/21 · index.html = src/.
