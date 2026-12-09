# Arquitectura — gastos

**Stack:** Python 3.11, stdlib (argparse, json, decimal, csv, datetime, pathlib, os) y `tabulate==0.10.0` (única dependencia de ejecución, solo para `tabla`); pytest solo para pruebas.
**Riesgo:** bajo (herramienta local, sin infraestructura ni seguridad; el único contrato público es el formato de gastos.json y la CLI).

## Capas y módulos
| Ruta | Responsabilidad |
|---|---|
| `gastos/domain.py` | Dominio puro: Gasto, validaciones, totales (Decimal) |
| `gastos/service.py` | Casos de uso: registrar, resumen, exportar, categorias, listar, meses, buscar, mayor |
| `gastos/storage.py` | Lectura/escritura atómica de gastos.json |
| `gastos/exporter.py` | Escritura CSV |
| `gastos/cli.py`, `__main__.py` | Interfaz argparse, stderr, códigos de salida |
| `tests/` | pytest con tmp_path |

Dependencias: cli → service → (domain, storage, exporter); domain no depende de nada.

## ADRs
1. **Decimal serializado como string** ("12.50") en JSON: exactitud, sin float. Cuantización `ROUND_HALF_UP` a 0.01 (10.005 → 10.01).
2. **Escritura atómica**: temporal en el mismo directorio + `os.replace`.
3. **Validar antes de tocar el archivo**: errores de entrada no modifican gastos.json; JSON corrupto/vacío => error, archivo intacto.
4. **Lectura sin creación**: resumen/exportar con archivo ausente tratan [] y no crean nada.
5. **Errores**: `GastoError` en dominio/servicio; `main` lo captura, imprime en stderr y devuelve 1. Errores de argparse también 1.
6. **Categoría** normalizada (strip+lower) al guardar.
7. **Reloj inyectable** (`hoy`) para pruebas deterministas.
8. **Ubicación**: `GASTOS_FILE` o `./gastos.json`.
9. **Rendimiento**: carga única, una pasada; 10 000 gastos << 1 s.
10. **Comando `categorias [--mes AAAA-MM]`** (US-08..11): solo lectura, sin módulos nuevos.
    - `domain.ordenar_categorias(totales) -> list[tuple[str, Decimal]]`: orden por total descendente y nombre ascendente en empates; función pura.
    - `service.categorias(ruta, mes=None, hoy=None) -> tuple[list[tuple[str, Decimal]], Decimal]`: reutiliza `_mes`, `filtrar_mes`, `totales_por_categoria`; agrupa por `categoria.strip().lower()` (defensivo ante archivos editados a mano).
    - `cli.py`: subparser `categorias` con `--mes`; mes sin gastos => stdout `No hay gastos en AAAA-MM` y código 0 (el mes mostrado es el efectivo, también si es el actual). Salida: `cat: 0.00` por línea y `total: X.XX`.
    - Errores (mes inválido, JSON corrupto, uso) por el mismo camino `GastoError` → stderr, código 1. No usa `storage.guardar`, por lo que nunca crea ni modifica gastos.json.
    - `service.categorias` devuelve el mes efectivo vía el vacío de la lista; la CLI necesita el mes para el mensaje: el Developer debe exponer `(año, mes)` (p. ej. devolviéndolo como tercer elemento o un helper `service.mes_efectivo`) sin cambiar `resumen`/`exportar`.
11. **Comando `listar [--mes AAAA-MM] [--categoria NOMBRE]`** (US-12..16): solo lectura, sin módulos nuevos.
    - `domain.ordenar_por_fecha(gastos) -> list[Gasto]`: `sorted` por `fecha` (estable => mismo día conserva el orden de registro); puro.
    - `domain.filtrar_categoria(gastos, categoria) -> list[Gasto]`: compara `strip().lower()` de ambos lados (Comida == COMIDA).
    - `service.listar(ruta, mes=None, categoria=None, hoy=None) -> tuple[list[Gasto], Decimal, tuple[int, int]]`: reutiliza `_mes` y `filtrar_mes`, aplica categoría y orden; total con `Decimal`. Devuelve el mes efectivo para el mensaje vacío. No usa `storage.guardar`.
    - `cli.py`: subparser `listar` con `--mes` y `--categoria`. Línea por gasto: `AAAA-MM-DD categoria monto.XX nota` separado por un espacio (sin espacio final si la nota es vacía). Pie: `N gastos, total: X.XX`. Sin resultados (mes o categoría) => stdout `No hay gastos en AAAA-MM`, sin pie, código 0.
    - Errores (mes inválido con el mismo mensaje de `resumen`, JSON corrupto, uso/`--foo`) por `GastoError` → stderr, código 1. Archivo ausente: no se crea.
    - Docs: README (Uso y garantías) y CHANGELOG en `[Sin publicar]`, sin tocar 0.1.0.
12. **Comando `meses [--categoria NOMBRE]`** (US-17..21): solo lectura, sin módulos nuevos ni cambios en el formato de gastos.json.
    - `domain.agrupar_por_mes(gastos) -> list[tuple[str, int, Decimal]]`: puro; agrupa por `AAAA-MM` (`f"{fecha.year:04d}-{fecha.month:02d}"`), devuelve (mes, cantidad, total) ordenado cronológicamente (orden por la cadena AAAA-MM equivale al cronológico). Solo meses con gastos.
    - `service.meses(ruta, categoria=None) -> tuple[list[tuple[str, int, Decimal]], Decimal]`: `storage.cargar`, `domain.filtrar_categoria` si hay categoría (Comida == COMIDA), `agrupar_por_mes`; total general con `Decimal`. No usa `storage.guardar`; archivo ausente => [] sin crear nada.
    - `cli.py`: subparser `meses` solo con `--categoria` (`--mes` y `--foo` => error de uso, código 1 vía `_Parser`). Línea por mes: `AAAA-MM: N gastos, total: X.XX` y última línea `total: X.XX`. Sin resultados (sin gastos, sin archivo o categoría sin coincidencias) => stdout `No hay gastos`, sin meses ni total, código 0.
    - Errores (JSON corrupto, uso) por `GastoError` → stderr, código 1; el archivo queda intacto.
    - Rendimiento: una carga y una pasada con dict; 10 000 gastos << 1 s.
    - Docs: README (Uso: `gastos meses`, `gastos meses --categoria comida`; garantías de solo lectura mencionan `meses`) y CHANGELOG en `[Sin publicar]`, sin tocar 0.1.0.
13. **Comando `buscar TEXTO [--mes AAAA-MM]`** (US-22..26): solo lectura, sin módulos nuevos ni cambios en gastos.json.
    - `domain.filtrar_texto(gastos, texto) -> list[Gasto]`: puro; `t = texto.strip().lower()`; coincide si `t in nota.lower()` o `t in categoria.lower()` (subcadena, sin distinguir mayúsculas).
    - `service.buscar(ruta, texto, mes=None) -> tuple[list[Gasto], Decimal]`: valida primero `texto.strip()` no vacío (`GastoError("Error: el texto de búsqueda no puede estar vacío")`), luego `storage.cargar`. Sin `--mes` busca en todos los meses y años (NO usa el mes actual por defecto); con `--mes` valida con `domain.parse_mes` (mismo mensaje que `resumen`) y aplica `filtrar_mes`. Orden con `ordenar_por_fecha` (estable: mismo día = orden de registro). Total con `Decimal`. No usa `storage.guardar`.
    - `cli.py`: subparser `buscar` con `texto` posicional y `--mes`. Línea por gasto idéntica a `listar`; pie `N gastos, total: X.XX`. Sin coincidencias (incluye archivo ausente) => stdout `No hay gastos que coincidan con "TEXTO"` (TEXTO ya sin espacios extremos), sin pie, código 0.
    - Errores (texto vacío, mes inválido, JSON corrupto, uso/`--foo`/sin TEXTO) por `GastoError` → stderr, código 1; archivo intacto/no creado.
    - Docs: README (Uso: `gastos buscar cine`, `gastos buscar taxi --mes 2026-10`; garantías de solo lectura mencionan `buscar`) y CHANGELOG en `[Sin publicar]`, sin tocar 0.1.0.
14. **Comando `mayor [--mes AAAA-MM]`** (US-27..31): solo lectura, sin módulos nuevos ni cambios en el esquema de `gastos.json`.
    - `service.mayor(ruta, mes=None, hoy=None) -> tuple[Gasto | None, tuple[int, int]]`: reutiliza `_mes` y `filtrar_mes`; devuelve el gasto de mayor `monto` del mes y el mes efectivo para mensajes de vacío.
    - Regla de desempate determinista (ADR-010, accepted): máximo por `monto`; en empate gana la fecha más antigua; si también empatan fecha y monto, gana el primero registrado en `gastos.json` (orden estable del archivo, sin campos nuevos).
    - `cli.py`: subparser `mayor` con `--mes`. Si hay resultado, imprime una sola línea con el formato de `listar`: `AAAA-MM-DD categoria monto nota` sin espacio final cuando `nota` está vacía. Si no hay gastos del mes (incluye archivo ausente): `No hay gastos en AAAA-MM` en stdout y código 0.
    - Errores (mes inválido, JSON corrupto/vacío, uso/`--foo`) por la misma ruta que `resumen`/`listar`: stderr y código 1; no usa `storage.guardar`.
    - Rendimiento: O(n) sobre los gastos del mes, sin estructuras extra; con 10 000 gastos queda muy por debajo de 1 s.
    - Docs: README (uso `gastos mayor`, `gastos mayor --mes 2026-10`; garantías de solo lectura mencionan `mayor`) y CHANGELOG en `[Sin publicar]`.
15. **Comando `tabla [--mes AAAA-MM]` y dependencia `tabulate==0.10.0`** (US-32..36): solo lectura, sin módulos nuevos ni cambios en gastos.json.
    - `pyproject.toml`: `dependencies = ["tabulate==0.10.0"]` (versión exacta, sin rangos); pytest sigue solo en el extra `test`. Dockerfile y CI ya usan `pip install`, no cambian.
    - `service.listar(ruta, mes, None, hoy)` se reutiliza tal cual (selección, orden por fecha estable, mes efectivo); no se añade función de servicio nueva.
    - `cli.py`: subparser `tabla` solo con `--mes`. `import tabulate` solo en `cli.py` (interfaz; dominio y servicio no dependen de ella). Filas `[fecha.isoformat(), categoria, f"{monto:.2f}", nota]`; `tabulate(filas, headers=["Fecha","Categoría","Monto","Nota"], tablefmt="simple", colalign=("left","left","right","left"))`. El monto va como cadena con dos decimales (Decimal, nunca float) para que tabulate no lo reformatee; `disable_numparse=True` evita que convierta las cadenas a número. Sin pie ni total.
    - Sin gastos (incluye archivo ausente) => stdout `No hay gastos en AAAA-MM`, sin cabeceras, código 0.
    - Errores (mes inválido, JSON corrupto, uso/`--foo`) por `GastoError` → stderr, código 1; no usa `storage.guardar`.
    - Docs: README (Uso: `gastos tabla`, `gastos tabla --mes 2026-10`; solo lectura menciona `tabla`; línea «tabulate es la única dependencia», ajustando mínimamente «solo biblioteca estándar») y CHANGELOG en `[Sin publicar]`, sin tocar 0.1.0.
    - Entorno: el Developer/DevOps debe instalar `tabulate==0.10.0` (`pip install -e ".[test]"`) para que las pruebas lo importen.

## Pruebas
pytest, ejecuta `main([...])` directamente con `capsys`; fixtures con tmp_path (ausente, válido, corrupto, vacío). Unitarias del dominio (montos, fechas, mes, categoría) + integración por comando, verificando código 1 y bytes intactos. Un test de rendimiento con 10 000 gastos.
Para `categorias`: nuevo `tests/test_categorias.py` (orden, empates, Comida/COMIDA, total, mes vacío, mes inválido, `--foo`, archivo ausente no creado, bytes idénticos, JSON corrupto); los tests existentes no se tocan.
Para `listar`: nuevo `tests/test_listar.py` (orden por fecha, mismo día en orden de registro, pie con cantidad y total, filtro categoría e insensibilidad a mayúsculas, ambos filtros, mes vacío, categoría sin coincidencias, mes inválido, `--foo`, archivo ausente no creado, bytes idénticos, JSON corrupto).
Para `meses`: nuevo `tests/test_meses.py` (orden cronológico incl. 2025-12 < 2026-01, cantidad y total por mes, total general, mes intermedio sin gastos ausente, filtro categoría e insensibilidad a mayúsculas, categoría en un solo mes, sin gastos/archivo ausente/sin coincidencias => `No hay gastos`, `--foo` y `--mes`, archivo no creado, bytes idénticos, JSON corrupto). QA lo escribe; los tests existentes no se tocan.
Para `buscar`: nuevo `tests/test_buscar.py` (orden por fecha, mismo día en orden de registro, coincidencia por nota y por categoría, mayúsculas, espacios extremos, filtro de mes, búsqueda en todos los meses/años sin `--mes`, pie, sin coincidencias, texto vacío/espacios, mes inválido, sin TEXTO y `--foo`, archivo ausente no creado, bytes idénticos, JSON corrupto). QA lo escribe.
Para `mayor`: nuevo `tests/test_mayor.py` (mayor monto del mes actual, filtro `--mes`, salida sin espacio final con nota vacía, desempate por fecha más antigua, desempate final por orden de registro en misma fecha, mes vacío/archivo ausente => `No hay gastos en AAAA-MM`, mes inválido, argumento desconocido `--foo`, archivo no creado, bytes idénticos, JSON corrupto o vacío). QA lo escribe.
Para `tabla`: nuevo `tests/test_tabla.py` (salida igual a `tabulate(..., tablefmt="simple")` con cabeceras, monto con dos decimales a la derecha, nota vacía, orden y empate de fecha, filtro `--mes`, sin pie, mes vacío/archivo ausente, mes inválido, `--foo`, archivo no creado, bytes idénticos, JSON corrupto). QA lo escribe; los tests existentes no se tocan.

## Ejecución
`python -m gastos registrar 12.50 comida` · tests: `python -m pytest`
