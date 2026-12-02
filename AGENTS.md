# EVAU · Expediente Vivo de Atención USAER/UDEEI — ficha para cualquier IA
> Ficha oficial, aprobada por Eduardo el 01/12/2026. Solo Eduardo autoriza cambiar sus reglas.

Propósito: sustituir la carpeta física de la maestra de apoyo (registros, planes, informes, documentos por área).
Usuarios: el equipo de USAER (maestra de apoyo, psicología, comunicación, dirección). **Ya se usa con datos reales de niñas y niños**, que viven solo en los aparatos del equipo (IndexedDB) y en sus respaldos.

## Cómo está hecho
- El código fuente está en `src/`. `index.html` SE GENERA con `python3 herramientas/construir.py .`; nunca se edita a mano.
- Al cambiar código: subir `VERSION` en `src/01-nucleo.js` y `CACHE` en `sw.js` (los dos iguales).
- Pruebas propias: `herramientas/prueba.py` (114), `prueba_accesibilidad.py`, `prueba_instalar.py`, `auditoria_visual.py`.

## Reglas de la app (no cambiar sin permiso de Eduardo)
R1. Ningún dato real en el repositorio (es público): solo datos ficticios de ejemplo.
R2. Combinar respaldos nunca pierde datos: si el mismo dato cambió en dos aparatos, gana el más reciente (`_m`); lo borrado deja marca (`borrados`).
R3. CURP: formato revisado, en mayúsculas, sin repetirse; al combinar, la misma CURP une las carpetas.
R4. Clave personal: 0000 hasta que cada quien la cambie; se guarda solo su huella SHA-256.
R5. Aviso en portada cuando pasan 7 días o más sin descargar respaldo.
R6. El dictado no debe enviar datos de niños a servicios de terceros sin que la usuaria lo sepa; avisar claramente cuándo el micrófono necesita internet.
R7. Documentos con el formato de la USAER: tamaño carta, Arial 12 (tablas 11), justificado, márgenes 1.27 cm, encabezado oficial.

## Cómo verificar un cambio
- Guardián 4D en verde (incluye: `index.html` idéntico a lo que sale de `src/` y las 114 pruebas).
- Casos de `tests/casos.md` con resultado real pegado.

## Nunca
- Usar datos reales en pruebas o ejemplos: las CURP y personas que aparecen en el repositorio son ficticias (confirmado por Eduardo, 01/12/2026).
- Editar `index.html` directamente, ni las pruebas de `herramientas/` sin la marca `[pruebas-aprobadas]`.
- `catch` vacío al guardar en IndexedDB: si no se guardó, la usuaria debe saberlo.
- Cambios de más de 400 líneas de `src/` en un solo paso. Excepción: Eduardo puede aprobar un cambio grande (p. ej. una actualización del motor de voz) con la marca `[cambio-grande-aprobado]` en el título al integrarlo; la IA nunca escribe esa marca.

## Trabajo con varias IA
Leer esta ficha, `TRASPASO.md` y `docs/PROMPT_CONTINUIDAD.html` antes de empezar; actualizar `TRASPASO.md` al terminar.
