# Requisitos: gastos (CLI de gastos personales)

Herramienta de línea de comandos en Python 3.11, solo biblioteca estándar. Persistencia en `gastos.json` en la carpeta actual.

## Supuestos (interpretaciones propuestas, el PO puede corregirlas)
- Los montos usan Decimal con exactamente dos decimales (redondeo ROUND_HALF_UP si se dan más de dos; se rechaza si no es numérico).
- Se guarda la categoría normalizada en minúsculas (casefold/lower).
- Errores: mensaje claro en stderr y código de salida 1. Éxito: código 0.
- Fecha inválida o mes inválido se rechazan con código 1.
- El JSON guarda el monto como cadena (p. ej. "12.50") para evitar errores de coma flotante.
- Resumen/exportación sin gastos en el mes: éxito, total 0.00, CSV solo con cabecera.
- CSV: cabecera `fecha,categoria,monto,nota`, codificación UTF-8, ordenado por fecha.
- `categorias`: formato de línea `categoria: 0.00` y `total: 0.00` (igual que `resumen`); orden por total descendente, empate por nombre ascendente; mes vacío imprime `No hay gastos en AAAA-MM` en stdout con código 0 (a diferencia de `resumen`, que imprime total 0.00).

- `listar`: línea por gasto `AAAA-MM-DD categoria monto nota` (separados por espacio, monto con dos decimales, nota al final y vacía si no hay); pie `N gastos` y `total: 0.00` (formato igual a `resumen`); orden por fecha ascendente, empate por orden de registro; mes sin gastos (o filtro sin coincidencias) imprime `No hay gastos en AAAA-MM` con código 0, como `categorias`. El formato exacto del pie lo fija el Arquitecto/Desarrollador siguiendo el estilo existente.
- `meses`: línea por mes `AAAA-MM: N gastos, total: 0.00` (mismo estilo que el pie de `listar`, "gastos" también si N=1) y última línea `total: 0.00` con el total general; orden cronológico ascendente; solo meses con gastos, sobre todos los años; sin `--mes` (argumento desconocido, error de uso); sin gastos o filtro sin coincidencias imprime `No hay gastos` (sin mes, porque abarca todos) con código 0.

- `buscar`: `gastos buscar TEXTO [--mes AAAA-MM]`; coincide si TEXTO (sin espacios en los extremos, sin distinguir mayúsculas) está contenido en la nota o en la categoría; sin `--mes` busca en todos los meses y años (como `meses`), con `--mes` solo en ese mes; orden por fecha ascendente, empate por orden de registro; línea por gasto y pie con el mismo formato que `listar` (`AAAA-MM-DD categoria monto nota`, `N gastos, total: 0.00`); sin coincidencias imprime `No hay gastos que coincidan con "TEXTO"` en stdout con código 0; TEXTO vacío o solo espacios: error en stderr `Error: el texto de búsqueda no puede estar vacío` y código 1; falta de TEXTO es error de uso (código 1).

## Historias

### US-01 Registrar un gasto (must, 3 pts)
Como persona que controla sus finanzas quiero ejecutar `gastos registrar <monto> <categoria> [--fecha] [--nota]` para guardar un gasto y saber en qué gasto mi dinero.
- Given un gastos.json vacío, When ejecuto `gastos registrar 12.50 comida`, Then se guarda un gasto con monto "12.50", categoría "comida", fecha de hoy, y el código de salida es 0.
- Given que uso `--fecha 2026-10-15 --nota "taxi"`, When registro, Then el gasto se guarda con esa fecha y nota.
- Given `--fecha 2026-13-40`, When registro, Then se muestra un mensaje claro de fecha inválida, código 1 y no se modifica el archivo.

### US-02 Validar montos (must, 2 pts)
Como usuario quiero que montos inválidos se rechacen para que mis totales sean fiables.
- Given monto `-5`, When registro, Then mensaje claro y código 1, sin guardar.
- Given monto `0`, When registro, Then mensaje claro y código 1, sin guardar.
- Given monto `abc`, When registro, Then mensaje claro y código 1, sin guardar.
- Given monto `0.1` registrado tres veces, When veo el resumen, Then el total es exactamente 0.30 y se guarda con dos decimales.

### US-03 Categorías sin distinción de mayúsculas (must, 1 pt)
Como usuario quiero que "Comida" y "comida" sean la misma categoría para que el resumen no la duplique.
- Given gastos registrados con "Comida" y "COMIDA", When pido el resumen, Then aparecen en una sola línea "comida" con la suma.
- Given categoría "Comida", When se guarda, Then se almacena en minúsculas.

### US-04 Creación y robustez de gastos.json (must, 3 pts)
Como usuario quiero que el archivo se cree solo y no se pierda si está dañado, para no perder mis datos.
- Given que gastos.json no existe, When registro un gasto, Then se crea con ese gasto y código 0.
- Given que gastos.json contiene JSON corrupto, When ejecuto cualquier comando, Then se informa el error claramente, código 1 y el archivo queda byte a byte intacto.
- Given que gastos.json no existe, When ejecuto resumen o exportar, Then no falla y no crea el archivo.

### US-05 Resumen mensual (must, 3 pts)
Como usuario quiero `gastos resumen [--mes AAAA-MM]` para ver el total por categoría y el total general del mes.
- Given gastos en 2026-11 de comida 10.00 y 5.50, y transporte 3.00, When ejecuto `gastos resumen`, Then muestra comida 15.50, transporte 3.00 y total general 18.50 (mes actual 2026-11).
- Given gastos en octubre y noviembre, When ejecuto `gastos resumen --mes 2026-10`, Then solo suma los de octubre.
- Given un mes sin gastos, When pido el resumen, Then muestra total general 0.00 y código 0.
- Given `--mes 2026-13` o `--mes abc`, When ejecuto, Then mensaje claro y código 1.

### US-06 Exportar a CSV (must, 3 pts)
Como usuario quiero `gastos exportar <archivo.csv> [--mes AAAA-MM]` para analizar mis gastos en una hoja de cálculo.
- Given gastos registrados, When ejecuto `gastos exportar salida.csv`, Then se crea el CSV con cabecera `fecha,categoria,monto,nota` y una fila por gasto del mes actual.
- Given `--mes 2026-10`, When exporto, Then solo se incluyen los gastos de ese mes.
- Given una nota con comas o comillas, When exporto, Then el CSV la escapa correctamente.
- Given que la ruta de destino no es escribible, When exporto, Then mensaje claro y código 1.

### US-07 Pruebas automatizadas con pytest (must, 3 pts)
Como equipo quiero pruebas pytest de cada comando y de los errores para evitar regresiones.
- Given la suite, When ejecuto `pytest`, Then pasa sin red y usa directorios temporales, sin tocar el gastos.json real.
- Given la suite, When se revisa, Then hay pruebas de éxito para registrar, resumen y exportar.
- Given la suite, When se revisa, Then hay pruebas de monto negativo/cero/no numérico, fecha y mes inválidos, JSON corrupto sin sobrescribir, y comprobación del código de salida 1.

### US-08 Listar categorías del mes por total (must, 3 pts)
Como persona que controla sus finanzas quiero `gastos categorias [--mes AAAA-MM]` para ver qué categorías pesan más en el mes y decidir dónde recortar.
- Given gastos en 2026-11 de comida 10.00 y 5.50, transporte 3.00 y ocio 20.00, When ejecuto `gastos categorias` (mes actual 2026-11), Then imprime en este orden `ocio: 20.00`, `comida: 15.50`, `transporte: 3.00`, y al final `total: 38.50`, con código 0.
- Given gastos en octubre y noviembre, When ejecuto `gastos categorias --mes 2026-10`, Then solo se suman y listan los gastos de octubre.
- Given dos categorías con el mismo total, When ejecuto el comando, Then se ordenan alfabéticamente entre sí (orden determinista).
- Given categorías registradas como "Comida" y "COMIDA", When ejecuto el comando, Then aparecen en una sola línea `comida`.

### US-09 Mes sin gastos y errores en `categorias` (must, 2 pts)
Como usuario quiero que `categorias` avise claramente cuando no hay datos o la entrada es inválida, con el mismo estilo que `resumen` y `exportar`, para no confundir un mes vacío con un fallo.
- Given un mes sin gastos (o sin gastos.json), When ejecuto `gastos categorias --mes 2026-09`, Then se imprime en stdout el mensaje `No hay gastos en 2026-09`, sin líneas de categorías, y el código de salida es 0.
- Given `--mes 2026-13` o `--mes abc`, When ejecuto `gastos categorias`, Then se muestra el mismo mensaje de mes inválido que `resumen` en stderr y el código es 1.
- Given un argumento desconocido (`gastos categorias --foo`), When ejecuto, Then error de uso en stderr y código 1.

### US-10 `categorias` es de solo lectura y robusto (must, 2 pts)
Como usuario quiero que `categorias` nunca cambie ni cree mis datos y respete archivos dañados, para no perder información.
- Given que gastos.json no existe, When ejecuto `gastos categorias`, Then termina con código 0 y gastos.json sigue sin existir.
- Given un gastos.json válido, When ejecuto `gastos categorias`, Then el archivo queda byte a byte idéntico.
- Given un gastos.json con JSON corrupto, When ejecuto `gastos categorias`, Then se informa el error en stderr, código 1 y el archivo queda byte a byte intacto.

### US-11 Documentar `categorias` y probarlo (should, 2 pts)
Como usuario y como equipo quiero README actualizado y pruebas pytest del comando para descubrirlo y evitar regresiones.
- Given el README, When se revisa, Then la sección Uso incluye `gastos categorias` y `gastos categorias --mes 2026-10`, y la lista de garantías menciona `categorias` junto a `resumen` y `exportar`.
- Given la suite, When ejecuto `pytest`, Then hay pruebas de orden descendente, total, mes vacío, mes inválido, sin crear archivo, sin modificar datos y JSON corrupto, y las pruebas existentes siguen pasando sin modificarse.

### US-12 Listar los gastos de un mes (must, 3 pts)
Como persona que controla sus finanzas quiero `gastos listar [--mes AAAA-MM]` para ver cada gasto del mes, uno por línea y en orden de fecha, y revisar en qué gasté exactamente.
- Given gastos en 2026-11: 2026-11-20 ocio 20.00 nota "cine", 2026-11-03 comida 10.00 sin nota y 2026-11-10 transporte 3.5 nota "taxi", When ejecuto `gastos listar` (mes actual 2026-11), Then imprime una línea por gasto en orden de fecha ascendente (03, 10, 20) con fecha, categoría, monto con dos decimales y nota (vacía si no tiene), con código 0.
- Given los mismos gastos, When termina el listado, Then la última línea indica cuántos gastos se muestran y su total (`3 gastos`, `total: 33.50`).
- Given gastos de octubre y noviembre, When ejecuto `gastos listar --mes 2026-10`, Then solo se listan y suman los de octubre.
- Given dos gastos con la misma fecha, When ejecuto el comando, Then salen en el orden en que fueron registrados (orden determinista).
- Given `--mes 2026-13` o `--mes abc`, When ejecuto `gastos listar`, Then se muestra en stderr el mismo mensaje de mes inválido que `resumen` y el código es 1.

### US-13 Filtrar el listado por categoría (must, 2 pts)
Como usuario quiero `gastos listar --categoria NOMBRE` para ver solo los gastos de una categoría y comprobar cuánto gasto en ella.
- Given gastos de "comida" y "ocio" en 2026-11, When ejecuto `gastos listar --categoria comida`, Then solo se listan los de comida y el pie muestra su cantidad y total.
- Given gastos registrados como "Comida", When ejecuto `gastos listar --categoria COMIDA`, Then se incluyen (sin distinción de mayúsculas, igual que al registrar).
- Given `--mes 2026-10 --categoria comida`, When ejecuto, Then se aplican ambos filtros a la vez.
- Given una categoría sin gastos en el mes, When ejecuto el comando, Then se aplica el mensaje de "sin gastos" de US-14.

### US-14 Mes sin gastos y errores en `listar` (must, 2 pts)
Como usuario quiero que `listar` avise claramente cuando no hay gastos que mostrar o la entrada es inválida, con el mismo estilo que `categorias`, para no confundir un mes vacío con un fallo.
- Given un mes sin gastos (o sin gastos.json), When ejecuto `gastos listar --mes 2026-09`, Then se imprime en stdout `No hay gastos en 2026-09`, sin líneas de gastos ni pie, y el código es 0.
- Given un filtro `--categoria viajes` sin coincidencias en 2026-11, When ejecuto `gastos listar --categoria viajes`, Then se imprime `No hay gastos en 2026-11` y el código es 0.
- Given un argumento desconocido (`gastos listar --foo`), When ejecuto, Then error de uso en stderr y código 1.

### US-15 `listar` es de solo lectura y robusto (must, 2 pts)
Como usuario quiero que `listar` nunca cambie ni cree mis datos y respete archivos dañados, para no perder información.
- Given que gastos.json no existe, When ejecuto `gastos listar`, Then termina con código 0 y gastos.json sigue sin existir.
- Given un gastos.json válido, When ejecuto `gastos listar`, Then el archivo queda byte a byte idéntico.
- Given un gastos.json con JSON corrupto, When ejecuto `gastos listar`, Then se informa el error en stderr, código 1 y el archivo queda byte a byte intacto.

### US-16 Documentar `listar` y probarlo (should, 2 pts)
Como usuario y como equipo quiero README y CHANGELOG actualizados y pruebas pytest del comando para descubrirlo y evitar regresiones.
- Given el README, When se revisa, Then la sección Uso incluye `gastos listar`, `gastos listar --mes 2026-10` y `gastos listar --categoria comida`, y la lista de garantías menciona `listar` junto a `resumen`, `categorias` y `exportar`.
- Given el CHANGELOG, When se revisa, Then la entrada de `listar` está en la sección `[Sin publicar]` junto a la de `categorias` y la versión `0.1.0` no cambia.
- Given la suite, When ejecuto `pytest`, Then hay pruebas de orden por fecha, pie con cantidad y total, filtro de categoría, mes vacío, mes inválido, sin crear archivo, sin modificar datos y JSON corrupto, y las pruebas existentes siguen pasando sin modificarse.

### US-17 Listar los meses con gastos (must, 3 pts)
Como persona que controla sus finanzas quiero `gastos meses` para ver de un vistazo qué meses tienen gastos, cuántos y cuánto sumaron, y saber qué mes consultar con `resumen` o `listar`.
- Given gastos en 2026-11 (10.00 y 5.50), 2026-09 (20.00) y 2026-10 (3.50), When ejecuto `gastos meses`, Then imprime una línea por mes, del más antiguo al más reciente: `2026-09: 1 gastos, total: 20.00`, `2026-10: 1 gastos, total: 3.50`, `2026-11: 2 gastos, total: 15.50`, y el código es 0.
- Given los mismos gastos, When termina el listado, Then la última línea es el total general `total: 39.00`.
- Given gastos de diciembre 2025 y enero 2026, When ejecuto el comando, Then el orden es cronológico por año y mes (2025-12 antes que 2026-01), no alfabético por nombre.
- Given un mes sin ningún gasto entre dos meses con gastos, When ejecuto el comando, Then ese mes no aparece.

### US-18 Filtrar `meses` por categoría (must, 2 pts)
Como usuario quiero `gastos meses --categoria NOMBRE` para ver mes a mes cuánto gasto en una categoría.
- Given gastos de "comida" y "ocio" en 2026-10 y 2026-11, When ejecuto `gastos meses --categoria comida`, Then solo se cuentan y suman los de comida en cada mes, y el total general es el de esa categoría.
- Given gastos registrados como "Comida", When ejecuto `gastos meses --categoria COMIDA`, Then se incluyen (sin distinción de mayúsculas, igual que al registrar).
- Given una categoría que existe solo en 2026-10, When ejecuto el comando con ella, Then solo aparece 2026-10.

### US-19 Sin gastos y errores en `meses` (must, 2 pts)
Como usuario quiero que `meses` avise claramente cuando no hay gastos que mostrar o la entrada es inválida, con el mismo estilo que `listar`, para no confundir la ausencia de datos con un fallo.
- Given que no hay gastos (o gastos.json no existe), When ejecuto `gastos meses`, Then se imprime en stdout `No hay gastos`, sin líneas de meses ni total, y el código es 0.
- Given un filtro `--categoria viajes` sin coincidencias, When ejecuto `gastos meses --categoria viajes`, Then se imprime `No hay gastos` y el código es 0.
- Given un argumento desconocido (`gastos meses --foo`) o `--mes 2026-10` (no admitido), When ejecuto, Then error de uso en stderr y código 1.

### US-20 `meses` es de solo lectura y robusto (must, 2 pts)
Como usuario quiero que `meses` nunca cambie ni cree mis datos y respete archivos dañados, para no perder información.
- Given que gastos.json no existe, When ejecuto `gastos meses`, Then termina con código 0 y gastos.json sigue sin existir.
- Given un gastos.json válido, When ejecuto `gastos meses`, Then el archivo queda byte a byte idéntico.
- Given un gastos.json con JSON corrupto, When ejecuto `gastos meses`, Then se informa el error en stderr, código 1 y el archivo queda byte a byte intacto.

### US-21 Documentar `meses` y probarlo (should, 2 pts)
Como usuario y como equipo quiero README y CHANGELOG actualizados y pruebas pytest del comando para descubrirlo y evitar regresiones.
- Given el README, When se revisa, Then la sección Uso incluye `gastos meses` y `gastos meses --categoria comida`, y la lista de garantías menciona `meses` junto a `resumen`, `categorias`, `listar` y `exportar`.
- Given el CHANGELOG, When se revisa, Then la entrada de `meses` está en `[Sin publicar]` y la versión `0.1.0` no cambia.
- Given la suite, When ejecuto `pytest`, Then hay pruebas de orden cronológico, cantidad y total por mes, total general, filtro de categoría, sin gastos, argumento inválido, sin crear archivo, sin modificar datos y JSON corrupto, y las pruebas existentes siguen pasando sin modificarse.

### US-22 Buscar gastos por texto (must, 3 pts)
Como persona que controla sus finanzas quiero `gastos buscar TEXTO` para encontrar los gastos cuya nota o categoría contiene un texto y saber cuánto sumaron, sin revisar todo el listado.
- Given gastos 2026-11-20 ocio 20.00 nota "Cine con Ana", 2026-09-03 comida 10.00 nota "pizza", 2026-10-10 transporte 3.50 nota "taxi al cine" y 2026-10-12 comida 5.00 sin nota, when ejecuto `gastos buscar cine`, then imprime en una línea cada gasto coincidente, del más antiguo al más reciente (`2026-10-10 transporte 3.50 taxi al cine`, `2026-11-20 ocio 20.00 Cine con Ana`) con fecha, categoría, monto con dos decimales y nota, y el código es 0.
- Given los mismos gastos, when ejecuto `gastos buscar comida`, then también coinciden por categoría los gastos de comida (aunque la nota no contenga el texto) y se listan en orden de fecha.
- Given los mismos gastos, when termina el listado de `gastos buscar cine`, then la última línea indica cuántos gastos y su total (`2 gastos, total: 23.50`).
- Given gastos en varios meses y años, when ejecuto `gastos buscar` sin `--mes`, then se buscan en todos los meses y años, no solo en el mes actual.
- Given dos gastos coincidentes con la misma fecha, when ejecuto el comando, then salen en el orden en que fueron registrados.

### US-23 Búsqueda sin distinguir mayúsculas y filtro por mes (must, 2 pts)
Como usuario quiero que la búsqueda ignore mayúsculas y pueda limitarse a un mes con `--mes AAAA-MM` para encontrar gastos sin recordar cómo escribí la nota y acotar el resultado.
- Given un gasto con nota "Cine con Ana" y otro con categoría "ocio", when ejecuto `gastos buscar CINE` y `gastos buscar OcIo`, then ambos comandos encuentran su gasto sin distinguir mayúsculas.
- Given gastos con la nota "taxi" en 2026-09 y 2026-10, when ejecuto `gastos buscar taxi --mes 2026-10`, then solo se listan y suman los de octubre.
- Given `--mes 2026-13` o `--mes abc`, when ejecuto `gastos buscar taxi`, then se muestra en stderr el mismo mensaje de mes inválido que `resumen` y el código es 1.
- Given un TEXTO con espacios en los extremos (`"  taxi  "`), when ejecuto el comando, then se buscan los gastos que contienen `taxi`.

### US-24 Sin coincidencias y errores en `buscar` (must, 2 pts)
Como usuario quiero que `buscar` avise claramente cuando nada coincide o la entrada es inválida, con el mismo estilo que `listar` y `meses`, para no confundir una búsqueda sin resultados con un fallo.
- Given gastos que no contienen `viajes`, when ejecuto `gastos buscar viajes`, then se imprime en stdout `No hay gastos que coincidan con "viajes"`, sin líneas de gastos ni pie, y el código es 0.
- Given un TEXTO vacío (`gastos buscar ""`) o solo de espacios (`gastos buscar "   "`), when ejecuto el comando, then se muestra en stderr `Error: el texto de búsqueda no puede estar vacío` y el código es 1.
- Given que no se indica TEXTO (`gastos buscar`) o se pasa un argumento desconocido (`gastos buscar taxi --foo`), when ejecuto, then error de uso en stderr y código 1.

### US-25 `buscar` es de solo lectura y robusto (must, 2 pts)
Como usuario quiero que `buscar` nunca cambie ni cree mis datos y respete archivos dañados, para no perder información.
- Given que gastos.json no existe, when ejecuto `gastos buscar taxi`, then imprime el mensaje de sin coincidencias, el código es 0 y gastos.json sigue sin existir.
- Given un gastos.json válido, when ejecuto `gastos buscar taxi`, then el archivo queda byte a byte idéntico.
- Given un gastos.json con JSON corrupto, when ejecuto `gastos buscar taxi`, then se informa el error en stderr, el código es 1 y el archivo queda byte a byte intacto.

### US-26 Documentar `buscar` y probarlo (should, 2 pts)
Como usuario y como equipo quiero README y CHANGELOG actualizados y pruebas pytest del comando para descubrirlo y evitar regresiones.
- Given el README, when se revisa, then la sección Uso incluye `gastos buscar cine` y `gastos buscar taxi --mes 2026-10`, y la lista de garantías menciona `buscar` junto a `resumen`, `categorias`, `listar`, `meses` y `exportar`.
- Given el CHANGELOG, when se revisa, then la entrada de `buscar` está en `[Sin publicar]` y la versión `0.1.0` no cambia.
- Given la suite, when ejecuto `pytest`, then hay pruebas de orden por fecha, coincidencia por nota y por categoría, mayúsculas, filtro de mes, pie con cantidad y total, sin coincidencias, texto vacío, mes inválido, sin crear archivo, sin modificar datos y JSON corrupto, y las pruebas existentes siguen pasando sin modificarse.

## No funcionales
- Python 3.11, solo biblioteca estándar (pytest solo para pruebas).
- Decimal para dinero; nunca float.
- Escritura del JSON atómica (archivo temporal + reemplazo) para no corromper datos.
- Mensajes en español, claros, en stderr para errores.
- Ejecución en menos de 1 s con hasta 10 000 gastos.

## Fuera de alcance
- Editar o borrar gastos, múltiples monedas, sincronización, interfaz gráfica, presupuestos, importar CSV, cifrado.

---

## Incremento 2026-12: comando `mayor`

### Usuario objetivo y problema
- **Usuario objetivo:** persona que ya registra gastos en la CLI y revisa su mes con `resumen`/`listar`.
- **Problema:** hoy no existe una forma directa de ver el gasto individual más alto del mes para detectar rápidamente su mayor salida de dinero.

### MVP de este incremento (MoSCoW)
- **must:** US-27, US-28, US-29
- **should:** US-30

### Historias refinadas (Definition of Ready)

#### US-27
- **title:** Mostrar el gasto de mayor monto del mes
- **as_a:** persona que controla sus finanzas mensuales
- **i_want:** ejecutar `gastos mayor` y `gastos mayor --mes AAAA-MM`
- **so_that:** pueda identificar en segundos cuál fue mi gasto más alto del mes y tomar decisiones de control
- **acceptance_criteria:**
  - Given gastos en 2026-11 (2026-11-03 comida 10.00 "super", 2026-11-10 transporte 35.50 "taxi", 2026-11-20 ocio 20.00 "cine"), When ejecuto `gastos mayor --mes 2026-11`, Then la salida en stdout es una sola línea `2026-11-10 transporte 35.50 taxi` y el código de salida es 0.
  - Given gastos en 2026-11 y fecha del sistema fijada en noviembre de 2026 para pruebas, When ejecuto `gastos mayor` sin `--mes`, Then usa el mes actual y muestra el mayor gasto de ese mes en el mismo formato de una sola línea.
  - Given `--mes 2026-13` o `--mes abc`, When ejecuto `gastos mayor`, Then se muestra en stderr el mismo mensaje de mes inválido que `resumen` y el código de salida es 1.
- **priority:** must
- **size_points:** 3
- **dependencies:** `US-05`, `US-12`, contrato CLI existente de `resumen` para `--mes` y formato de error
- **open_questions:** []
- **test_data:** Gastos de prueba: (2026-11-03, comida, 10.00, "super"), (2026-11-10, transporte, 35.50, "taxi"), (2026-11-20, ocio, 20.00, "cine"), más casos de mes inválido `2026-13` y `abc`.
- **blocked_by:** null

#### US-28
- **title:** Desempate determinista para `mayor`
- **as_a:** usuario que necesita resultados consistentes
- **i_want:** que `gastos mayor` resuelva empates siempre igual
- **so_that:** pueda confiar en que el comando no cambia el resultado ante los mismos datos
- **acceptance_criteria:**
  - Given dos gastos del mismo mes con igual monto (2026-11-05 comida 50.00 "a" y 2026-11-02 ocio 50.00 "b"), When ejecuto `gastos mayor --mes 2026-11`, Then el resultado es el más antiguo por fecha: `2026-11-02 ocio 50.00 b`.
  - Given dos gastos del mismo mes con igual monto e igual fecha registrados en este orden: (2026-11-02 ocio 50.00 "primero"), luego (2026-11-02 comida 50.00 "segundo"), When ejecuto `gastos mayor --mes 2026-11`, Then se muestra el primero registrado: `2026-11-02 ocio 50.00 primero`.
- **priority:** must
- **size_points:** 2
- **dependencies:** `US-27`, orden estable ya usado por `listar`/`buscar`
- **open_questions:** []
- **test_data:** Gastos de empate por monto y fecha: (2026-11-05, comida, 50.00, "a"), (2026-11-02, ocio, 50.00, "b"), (2026-11-02, ocio, 50.00, "primero"), (2026-11-02, comida, 50.00, "segundo").
- **blocked_by:** null

#### US-29
- **title:** `mayor` de solo lectura y robusto ante archivo ausente/corrupto
- **as_a:** usuario que cuida su historial de gastos
- **i_want:** que `gastos mayor` nunca cree ni modifique `gastos.json` y falle de forma segura si está corrupto
- **so_that:** mis datos no se alteren por consultar información
- **acceptance_criteria:**
  - Given que `gastos.json` no existe, When ejecuto `gastos mayor --mes 2026-11`, Then imprime en stdout `No hay gastos en 2026-11`, termina con código 0 y `gastos.json` sigue sin existir.
  - Given un `gastos.json` válido, When ejecuto `gastos mayor --mes 2026-11`, Then el archivo queda byte a byte idéntico después del comando.
  - Given un `gastos.json` corrupto, When ejecuto `gastos mayor --mes 2026-11`, Then se informa error en stderr, el código es 1 y el archivo queda byte a byte intacto.
- **priority:** must
- **size_points:** 2
- **dependencies:** contrato de solo lectura existente en `resumen`, `listar`, `buscar` y `storage.cargar`
- **open_questions:** []
- **test_data:** 1) archivo ausente, 2) archivo válido con gastos del mes, 3) archivo corrupto con contenido `{"gastos": [`.
- **blocked_by:** null

#### US-30
- **title:** Documentar y probar `mayor`
- **as_a:** usuario y equipo de mantenimiento
- **i_want:** README y pruebas automatizadas para el comando `mayor`
- **so_that:** el comando sea descubrible y permanezca estable en futuras iteraciones
- **acceptance_criteria:**
  - Given el README, When se revisa la sección de uso, Then incluye `gastos mayor` y `gastos mayor --mes 2026-10` con una descripción coherente con `resumen`/`listar`.
  - Given el README, When se revisan las garantías de solo lectura, Then `mayor` aparece junto a los comandos que no crean `gastos.json` si no existe.
  - Given la suite de pruebas, When ejecuto `pytest`, Then existen pruebas de `mayor` para caso exitoso, desempates, mes sin gastos, mes inválido, archivo ausente, archivo corrupto y no modificación del archivo, sin tocar pruebas existentes.
- **priority:** should
- **size_points:** 2
- **dependencies:** `US-27`, `US-28`, `US-29`, pipeline de CI con pytest
- **open_questions:** []
- **test_data:** README actualizado + fixtures de gastos de US-27/US-28 + casos de archivo ausente y corrupto.
- **blocked_by:** null

### No funcionales (incrementales)
- El comando `mayor` debe responder en menos de 1 segundo con hasta 10 000 gastos.
- Debe mantener el mismo estilo de mensajes y códigos de salida que `resumen` y `listar` (errores por stderr con código 1; éxito con código 0).
- Debe mantener formato de monto con dos decimales y no usar `float`.

### Fuera de alcance (incremento `mayor`)
- Mostrar top-N gastos (solo se entrega el mayor).
- Agregar filtros nuevos distintos de `--mes` (por categoría, rango de fechas, etc.).
- Cambiar el formato de `gastos.json` o reglas de comandos existentes.
