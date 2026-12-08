# Persona Compliance Report

Operational template for the authoritative structure in
`.ai/execution/persona-contract-compliance.md`. This template contains enforcement
fields only; persona implementation rules are referenced by ID and are not copied.

## Resolution and acknowledgement

- Run ID:
- Approved scope baseline ID: `<required for proposal-gated implementation>`
- Packet ID:
- Stack/work surface: `<stable repository-relative surface ID from the packet>`
- Persona loaded: `<path or none>`
- Runtime role:
- Database readiness path: `<exact repository-relative artifact path|not-applicable>`
- Database readiness state: `<DB_TOOLCHAIN_READY|DB_STANDALONE_APPROVED|not-applicable>`
- Gate state: `<PERSONA_RESOLVED|PERSONA_ACKNOWLEDGED|PERSONA_EVIDENCED|PERSONA_UNRESOLVED>`
- Acknowledgement invocation: `<read-only result/reference>`
- Parent validation: `<validated by project-manager + reference>`
- Applicable blocking rule IDs:

## Rule evidence

| Rule ID | Class | Trigger applies | Status | Evidence |
|---|---|---|---|---|
|  |  | `<yes|no>` | `<pass|fail|deviation|n/a>` |  |

Every canonical rule from the packet must appear exactly once using its canonical
class. Evidence must identify an artifact, command, decision, test, or file-level
review result; `implemented`, `reviewed`, and generic `tests pass` claims are not
sufficient by themselves.

## Category evidence

- Framework and language version:
- Persona-specific architecture:
- Clean-code and SOLID compliance:
- Readability and formatting:
- Dependency decisions:
- API documentation:
- Accessibility:
- Security:
- Testing:
- Performance and observability:

Use `n/a` with a reason; do not omit categories.

## Shared governance and runtime routing

- Shared governance rules and evidence:
- Runtime routing/inheritance instructions and evidence:

## Deviations and gate result

- Deviations: `<none or rule ID, class, trigger evidence, reason, impact, fallback, owner, approver, status>`
- Gate result: `<pass|fail>`
- Blocking rule IDs:

Expected path:
`artifacts/compliance/<run-id>/<runtime-role>-persona-compliance.md`, with a stable
surface suffix when the same role owns multiple work surfaces.

The implementation worker owns this report. Gate owners may validate or reject it but
must not rewrite its evidence or result into a pass.

`Database readiness path` and `Database readiness state` are single literals only.
Do not append parenthetical explanations or Markdown prose to either field.
