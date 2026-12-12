# Casos de prueba · EVAU (complementan las 114 pruebas de `herramientas/prueba.py`)
> Tabla de Eduardo: la IA la lee, no la cambia (marca `[pruebas-aprobadas]`). Solo datos ficticios.
> Casos aprobados por Eduardo el 01/12/2026.

| # | Situación | Datos de entrada | Resultado esperado | ✔ |
|---|---|---|---|---|
| 1 | Guardar y recargar | Nuevo registro de un alumno ficticio; recargar | El registro sigue en su expediente | ✔ |
| 2 | Combinar sin perder | Aparato A con 3 registros, B con 2 distintos; combinar B en A | A queda con 5 | ✔ |
| 3 | Mismo dato en dos aparatos | Cambiar el mismo campo en A (10:00) y B (11:00); combinar | Queda el de las 11:00 | ✔ |
| 4 | Borrado que viaja | Borrar un registro en A; combinar A en B | En B también desaparece | ✔ |
| 5 | CURP repetida | Dar de alta dos alumnos con la misma CURP | El segundo se rechaza con aviso | ✔ |
| 6 | CURP en minúsculas | Escribir una CURP en minúsculas | Se guarda en mayúsculas | ✔ |
| 7 | Clave olvidada | Otra persona regresa la clave a 0000 | Entra con 0000; los datos siguen | ✔ |
| 8 | Aviso de respaldo | Último respaldo hace 7 días | Aparece el aviso en la portada | ✔ |
| 9 | Almacenamiento lleno o bloqueado | Simular falla al guardar en IndexedDB | Mensaje claro de que NO se guardó | ✔ |
| 10 | Documento oficial | Imprimir un plan de intervención | Carta, Arial 12, justificado, márgenes 1.27 cm, encabezado oficial | ✔ |
| 11 | Sin internet | Modo avión con la app instalada | Abre y permite registrar; el dictado solo se enciende si el navegador reconoce la voz dentro del aparato; si no, avisa que el micrófono queda apagado | ✓ |
