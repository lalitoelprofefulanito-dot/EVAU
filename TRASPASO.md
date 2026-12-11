# TRASPASO · en qué se quedó el trabajo (máximo 40 líneas)
> Lo actualiza la IA al terminar cada sesión. La siguiente IA lo lee junto con AGENTS.md antes de empezar.

- 10/12/2026 · Claude (Puerta aprobada por Eduardo): 1.12.2. Nuevas guardarPreferencia/leerPreferencia en src/01-nucleo.js (si el navegador no deja guardar, recuerdan en la sesión y avisan una vez); las usan 05 (fecha del último respaldo: ya no hay aviso falso de 7 días), 08 (accesibilidad) y 09 (instalar). Eliminados sus try/catch vacíos. Guardián: prueba_guardado.py ya está protegida en «Disfraz»; auditar.py revisa la persistencia en toda la app, no archivo por archivo. README al día. Las 5 ramas ya integradas siguen en GitHub: el permiso de esta sesión no dejó borrarlas; Eduardo las borra desde la página de ramas.
- Pruebas: prueba.py 114/114 · accesibilidad 21/21 · guardado 13/13 · instalar 9/9 · ESLint 0 errores · casos «¿qué pasa si…?» 11/11 (fuera del repositorio).
- Pendiente: las alertas «altas» que quedan son de src/00-voz-accesible.js (motor común): se corrigen en Organizatones con sincronizar.py, no aquí. No se sabe si auditar.py es copia del de otras apps.

- 05/12/2026 · Claude: motor de voz Voz Accesible 2.5.1 → 2.5.2 con voz-accesible/sincronizar.py de Organizatones («scroll up» sube; «avanza la pantalla», «siguiente pantalla», «hasta el inicio» desplazan). Solo src/00-voz-accesible.js, index.html y caché de sw.js. Pruebas: prueba.py 114/114 · apps.py 45/45 · trampas 69/69.
- Fecha y quién trabajó: 01/12/2026 (noche) · Claude
- Qué se pidió: que EVAU avise cuando no puede guardar (1.12.1).
- Qué se cambió: src/01-nucleo.js (aviso fijo «No se pudo guardar en este aparato», errores y abortos de IndexedDB ya no se ignoran, pide almacenamiento permanente), src/03-expediente.js (aviso si la base no abre), estilos.css, prueba nueva herramientas/prueba_guardado.py y su paso en el guardián.
- Decisiones: el aviso se vuelve a poner en cada pantalla mientras no se pueda guardar y se quita solo cuando vuelve a funcionar.
- Pendiente: proteger prueba_guardado.py en el guardián → resuelto el 10/12/2026.
- Qué NO tocar: index.html a mano; se genera con herramientas/construir.py.
- Pruebas: prueba_guardado 13/13 (la versión anterior falla 6) · prueba.py 114/114 · accesibilidad 21/21 · instalar 9/9 · ESLint 0 errores.
