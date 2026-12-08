# Implementation Gate

- Run ID: `<run-id>`
- Gate: `Implementation Gate`
- Gate owner: `<project-manager|root orchestrator>`
- Decision: `<PASS|FAIL>`
- Approved scope baseline: `<scope-id|not-applicable>`
- Decision timestamp: `<ISO-8601 timestamp>`
- Consumer validator artifact: `<exact repository-relative validator-result artifact path>`
- Persona plan: `<exact repository-relative persona-plan.json path>`

## Persona surface evidence

| Packet ID | Runtime role | Stack/work surface | Compliance report | Database readiness | Validator result |
|---|---|---|---|---|---|
| `<packet-id>` | `<role>` | `<surface>` | `<exact repository-relative report path>` | `<exact readiness path|not-applicable>` | `<pass|fail>` |

A `PASS` decision is an exact literal (no bolding, parenthetical explanation, or other
Markdown decoration) and requires one row for every current-run implementation report. Every
row must pass, each report path must exist and belong to the gate run, and database
rows must carry the exact readiness artifact path. The consumer validator artifact
is proven only by a valid `consumer-validator-result` artifact generated after the
current source/compliance inputs are complete. A missing, stale, malformed, or non-zero
validator artifact makes this gate `FAIL`.

Use the approved packet inventory as the validator's `--plan` input. Archive each
superseded gate at `artifacts/history/<run-id>/` before reissuing it, and use a new
validator-result filename for every invocation. QA records the exact gate and
validator-result paths and digests it reviewed. Never overwrite historical results.
