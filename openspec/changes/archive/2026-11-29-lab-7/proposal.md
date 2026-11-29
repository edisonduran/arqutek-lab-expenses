## Why

Se añade `gastos buscar TEXTO [--mes AAAA-MM]` al CLI existente. Muestra los gastos cuya nota o categoría contiene el texto, sin distinguir mayúsculas y del más antiguo al más reciente. Es de solo lectura y sigue el estilo de `listar` y `meses`. Se añadieron las historias US-22 a US-26 y los supuestos de `buscar` a docs/requirements.md. US-22: as persona que controla sus finanzas, I want ejecutar `gastos buscar TEXTO` para ver los gastos cuya nota o categoría contiene un texto, so that encuentre rápido en qué gasté y cuánto sumó, sin revisar todo el listado. US-23: as usuario del CLI de gastos, I want que la búsqueda ignore mayúsculas y pueda limitarse con `--mes AAAA-MM`, so that encuentre gastos sin recordar cómo escribí la nota y pueda acotar el resultado a un mes. US-24: as usuario del CLI de gastos, I want que `buscar` avise claramente cuando nada coincide o la entrada es inválida, so that no confunda una búsqueda sin resultados con un fallo, con el mismo estilo que `listar` y…

## What Changes

- US-22: Buscar gastos por texto
- US-23: Búsqueda sin distinguir mayúsculas y filtro por mes
- US-24: Sin coincidencias y errores en buscar
- US-25: buscar es de solo lectura y robusto
- US-26: Documentar buscar y probarlo
