# Implementation Compliance Review

Use for the independent, read-only Medium/Major verification required before the
project manager derives the Implementation Gate verdict.

- Run ID:
- Approved scope baseline ID:
- Reviewer role: `dev-team-lead`
- Invocation: `read-only`
- Review result: `<pass|fail>`
- Contradictions: `<none or blocking rule IDs>`

| Rule ID | Worker claim | Independent source/test evidence | Result (`pass|fail`) | Contradiction (`yes|no`) |
|---|---|---|---|---|
|  |  |  |  |  |

Every rule from every resolved implementation packet must appear exactly once. The
reviewer does not edit implementation files or worker compliance reports. Any failed
or contradicted blocking rule returns to its owning implementer.

For native-tool rules, independently verify provider readiness, command chronology,
the original generated path, in-place adaptation, and absence of earlier manual
sources, copied/ported content, custom path/autoload workarounds, duplicate sources,
or empty placeholders. A command appearing in a report is not sufficient provenance.

For readability rules, inspect changed source directly. Record concrete file/line
evidence for dense fluent chains, multi-field payload or validation arrays,
constructors, callbacks, migrations, and fixtures. Formatter success is supporting
evidence only.
