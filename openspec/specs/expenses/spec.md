# expenses Specification

## Purpose

Created by Arqutek when it archived the change lab-7. A person may rewrite this purpose: Arqutek only adds requirements to this file.

## Requirements

### Requirement: Buscar gastos por texto
The system SHALL meet every scenario of story US-22.

**Story**: US-22
**Priority**: must
**As a**: persona que controla sus finanzas
**I want**: ejecutar `gastos buscar TEXTO` para ver los gastos cuya nota o categoría contiene un texto
**So that**: encuentre rápido en qué gasté y cuánto sumó, sin revisar todo el listado

#### Scenario: US-22.1 · imprime una línea por gasto coincidente, del más antiguo al…
- **Given** gastos 2026-11-20 ocio 20.00 nota "Cine con Ana", 2026-09-03 comida 10.00 nota "pizza", 2026-10-10 transporte 3.50 nota "taxi al cine" y 2026-10-12 comida 5.00 sin nota,
- **when** ejecuto `gastos buscar cine`,
- **then** imprime una línea por gasto coincidente, del más antiguo al más reciente (`2026-10-10 transporte 3.50 taxi al cine`, `2026-11-20 ocio 20.00 Cine con Ana`) con fecha, categoría, monto con dos decimales y nota, y el código es 0.

#### Scenario: US-22.2 · también coinciden por categoría los gastos de comida aunque…
- **Given** los mismos gastos,
- **when** ejecuto `gastos buscar comida`,
- **then** también coinciden por categoría los gastos de comida aunque la nota no contenga el texto, y se listan en orden de fecha.

#### Scenario: US-22.3 · la última línea indica cuántos gastos y su total (`2…
- **Given** los mismos gastos,
- **when** termina el listado de `gastos buscar cine`,
- **then** la última línea indica cuántos gastos y su total (`2 gastos, total: 23.50`).

#### Scenario: US-22.4 · se buscan en todos los meses y años, no solo en el mes…
- **Given** gastos en varios meses y años,
- **when** ejecuto `gastos buscar` sin `--mes`,
- **then** se buscan en todos los meses y años, no solo en el mes actual.

#### Scenario: US-22.5 · salen en el orden en que fueron registrados
- **Given** dos gastos coincidentes con la misma fecha,
- **when** ejecuto el comando,
- **then** salen en el orden en que fueron registrados.

### Requirement: Búsqueda sin distinguir mayúsculas y filtro por mes
The system SHALL meet every scenario of story US-23.

**Story**: US-23
**Priority**: must
**As a**: usuario del CLI de gastos
**I want**: que la búsqueda ignore mayúsculas y pueda limitarse con `--mes AAAA-MM`
**So that**: encuentre gastos sin recordar cómo escribí la nota y pueda acotar el resultado a un mes

#### Scenario: US-23.1 · ambos comandos encuentran su gasto sin distinguir mayúsculas
- **Given** un gasto con nota "Cine con Ana" y otro con categoría "ocio",
- **when** ejecuto `gastos buscar CINE` y `gastos buscar OcIo`,
- **then** ambos comandos encuentran su gasto sin distinguir mayúsculas.

#### Scenario: US-23.2 · solo se listan y suman los de octubre
- **Given** gastos con la nota "taxi" en 2026-09 y 2026-10,
- **when** ejecuto `gastos buscar taxi --mes 2026-10`,
- **then** solo se listan y suman los de octubre.

#### Scenario: US-23.3 · se muestra en stderr el mismo mensaje de mes inválido que…
- **Given** `--mes 2026-13` o `--mes abc`,
- **when** ejecuto `gastos buscar taxi`,
- **then** se muestra en stderr el mismo mensaje de mes inválido que `resumen` y el código es 1.

#### Scenario: US-23.4 · se buscan los gastos que contienen `taxi`
- **Given** un TEXTO con espacios en los extremos (`"  taxi  "`),
- **when** ejecuto el comando,
- **then** se buscan los gastos que contienen `taxi`.

### Requirement: Sin coincidencias y errores en buscar
The system SHALL meet every scenario of story US-24.

**Story**: US-24
**Priority**: must
**As a**: usuario del CLI de gastos
**I want**: que `buscar` avise claramente cuando nada coincide o la entrada es inválida
**So that**: no confunda una búsqueda sin resultados con un fallo, con el mismo estilo que `listar` y `meses`

#### Scenario: US-24.1 · se imprime en stdout `No hay gastos que coincidan con…
- **Given** gastos que no contienen `viajes`,
- **when** ejecuto `gastos buscar viajes`,
- **then** se imprime en stdout `No hay gastos que coincidan con "viajes"`, sin líneas de gastos ni pie, y el código es 0.

#### Scenario: US-24.2 · se muestra en stderr `Error: el texto de búsqueda no puede…
- **Given** un TEXTO vacío (`gastos buscar ""`) o solo de espacios (`gastos buscar "   "`),
- **when** ejecuto el comando,
- **then** se muestra en stderr `Error: el texto de búsqueda no puede estar vacío` y el código es 1.

#### Scenario: US-24.3 · error de uso en stderr y código 1
- **Given** que no se indica TEXTO (`gastos buscar`) o se pasa un argumento desconocido (`gastos buscar taxi --foo`),
- **when** ejecuto,
- **then** error de uso en stderr y código 1.

### Requirement: buscar es de solo lectura y robusto
The system SHALL meet every scenario of story US-25.

**Story**: US-25
**Priority**: must
**As a**: usuario del CLI de gastos
**I want**: que `buscar` nunca cambie ni cree mis datos y respete archivos dañados
**So that**: no pierda información al consultar

#### Scenario: US-25.1 · imprime el mensaje de sin coincidencias, el código es 0 y…
- **Given** que gastos.json no existe,
- **when** ejecuto `gastos buscar taxi`,
- **then** imprime el mensaje de sin coincidencias, el código es 0 y gastos.json sigue sin existir.

#### Scenario: US-25.2 · el archivo queda byte a byte idéntico
- **Given** un gastos.json válido,
- **when** ejecuto `gastos buscar taxi`,
- **then** el archivo queda byte a byte idéntico.

#### Scenario: US-25.3 · se informa el error en stderr, el código es 1 y el archivo…
- **Given** un gastos.json con JSON corrupto,
- **when** ejecuto `gastos buscar taxi`,
- **then** se informa el error en stderr, el código es 1 y el archivo queda byte a byte intacto.

### Requirement: Documentar buscar y probarlo
The system SHALL meet every scenario of story US-26.

**Story**: US-26
**Priority**: should
**As a**: usuario y miembro del equipo
**I want**: README y CHANGELOG actualizados y pruebas pytest del comando
**So that**: descubra el comando y se eviten regresiones

#### Scenario: US-26.1 · la sección Uso incluye `gastos buscar cine` y `gastos…
- **Given** el README,
- **when** se revisa,
- **then** la sección Uso incluye `gastos buscar cine` y `gastos buscar taxi --mes 2026-10`, y la lista de garantías menciona `buscar` junto a `resumen`, `categorias`, `listar`, `meses` y `exportar`.

#### Scenario: US-26.2 · la entrada de `buscar` está en `[Sin publicar]` y la…
- **Given** el CHANGELOG,
- **when** se revisa,
- **then** la entrada de `buscar` está en `[Sin publicar]` y la versión `0.1.0` no cambia.

#### Scenario: US-26.3 · hay pruebas de orden por fecha, coincidencia por nota y por…
- **Given** la suite,
- **when** ejecuto `pytest`,
- **then** hay pruebas de orden por fecha, coincidencia por nota y por categoría, mayúsculas, filtro de mes, pie con cantidad y total, sin coincidencias, texto vacío, mes inválido, sin crear archivo, sin modificar datos y JSON corrupto, y las pruebas existentes siguen pasando sin modificarse.
