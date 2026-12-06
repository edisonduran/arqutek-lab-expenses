# ADR-010 · Desempate en empates exactos (mismo monto y misma fecha)

**Status:** accepted · **Decided by:** E. Muñoz · **Request:** REQ-architecture-arq-1

## Context

¿Qué criterio contractual usamos para resolver empates sin agregar nuevos campos al archivo?

- Impact: Afecta comportamiento público del comando `mayor` y reproducibilidad de resultados.

## Alternatives

- **Orden estable de registro en `gastos.json`** (chosen): Pros: No cambia esquema; simple; consistente con comportamiento actual de `listar`/`buscar`. · Cons: Depende del orden físico del archivo.
- Orden alfabético por categoría y luego nota — recommended by the agent: Pros: Determinista incluso si cambia el orden del archivo. · Cons: No refleja el criterio pedido en historias; introduce regla nueva no solicitada.
- Agregar metadato de secuencia al modelo: Pros: Determinismo explícito e independiente del orden físico. · Cons: Irreversible sobre datos (cambio de esquema), fuera de alcance actual.

## Decision

Orden estable de registro en `gastos.json`

The idea and US-28 say: same amount, the oldest date; same date, the first registered. That is the stable order of gastos.json, with no new fields (out of scope). Option 2 contradicts the idea.
