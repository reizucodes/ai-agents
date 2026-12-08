# Persona Contract Compliance

## Purpose

Make persona-specific engineering rules explicit and enforceable without moving
implementation content into shared governance, runtime roles, or generated adapters.
Persona files are the canonical source of language, framework, database, and platform
engineering rules. This contract defines only discovery, packet construction,
acknowledgement, evidence, deviations, and gates.

## Canonical rule format

Every enforceable persona rule is a row in a `Rule catalog` table with these columns:

| Field | Meaning |
|---|---|
| Rule ID | Stable, persona-prefixed identifier. |
| Class | Exactly one of `REQUIRED`, `DEFAULT`, `CONDITIONAL`, or `ADVISORY`. |
| Trigger | Observable condition that determines applicability; use `Always` only when genuinely unconditional for matched work. |
| Requirement | Persona-owned implementation rule. |
| Evidence | Concrete handoff or validation evidence. |

Class semantics:

- `REQUIRED`: blocks only when its trigger applies and evidence is missing or an
  unapproved deviation exists.
- `DEFAULT`: recommended starting choice; project context may override it when the
  decision and evidence are recorded.
- `CONDITIONAL`: required only when its stated trigger applies.
- `ADVISORY`: non-blocking guidance.

A recommendation never becomes a hard gate merely because another persona chooses a
different architecture, dependency, formatter, or test tool.

## Harness-agnostic resolution

Discover every readable Markdown file under `.ai/agents/personas/`; no central persona
registry is maintained. Each file declares `persona`, `stack_keys`, and
`runtime_roles`. A persona may declare `default_for_roles` when it is the role-owned
default even without a language/framework signal, such as database or DevOps work.

A stack persona may declare `consumer_validation_roles` as a subset of
`runtime_roles`. Consumer snapshot discovery uses this metadata to map detected stack
signals to validation expectations without hardcoding persona names or frontend/backend
roles in gate logic. Personas resolved only from planned work may omit it.

Before a planning, design, implementation, or review role can constrain a matched
surface:

1. Detect stack and work-surface signals from the prompt, repository, and established
   project conventions.
2. Match `stack_keys` and the target `runtime_roles`. Prefer the most specific matched
   framework/work-surface key over a generic language key; a generic persona applies
   only when no more-specific compatible persona matches. If no stack key matches,
   consider an exact `default_for_roles` match.
3. Require one compatible result per work surface. Ambiguity is
   `PERSONA_UNRESOLVED`; no match is recorded as `Persona: none`.
4. Read the persona, evaluate every rule trigger, and construct one packet per work
   surface using the schema below. A multi-stack run carries a packet set; it never
   collapses distinct backend, frontend, database, or operational surfaces into one
   `Persona resolved` field.
5. Pass the same packet IDs, contents, and gate states through planning,
   acknowledgement, implementation, QA, and handoff. Runtime adapters transport
   packets and instructions only; workers do not silently replace a parent-resolved
   packet with their own discovery result.

```text
Persona packet
Packet ID: <run-local stable identifier>
Stack/work surface: <stable repository-relative surface ID and detected signal>
Persona: <path or none>
Runtime role: <canonical runtime role>
Applicable persona rules: <rule IDs grouped by class>
Shared governance rules: <applicable policy/contract references>
Runtime routing instructions: <applicable role/adapter references>
Conditional triggers: <rule ID=applies|does-not-apply + evidence>
Required acknowledgement: state persona path and applicable REQUIRED/CONDITIONAL rules before edits
```

The parent may use metadata discovery to construct packets for more than one work
surface. Each packet has one runtime role and one resolved persona (or `none`). A
planning or design role receives every packet for surfaces its decisions can
constrain, even when that role is not itself listed in the personas' `runtime_roles`.

Malformed metadata, duplicate rule IDs, unknown classes, empty triggers, contradictory
requirements, or more than one compatible persona for the same surface fails closed as
`PERSONA_UNRESOLVED`.

## Gate states and two-stage worker sequence

1. `PERSONA_UNRESOLVED`: detection or lookup is incomplete or contradictory. Work that
   could be constrained by the persona may not proceed.
2. `PERSONA_RESOLVED`: the parent read the persona and passed the complete packet, or
   explicitly recorded `Persona: none`.
3. `PERSONA_ACKNOWLEDGED`: in a read-only preflight invocation, the worker repeated the
   packet ID, persona path, every applicable `REQUIRED` and triggered `CONDITIONAL`
   rule ID, conditional-trigger decisions, intended evidence, and any proposed
   deviations. The parent validated that acknowledgement against the canonical
   packet before authorizing implementation.
4. `PERSONA_EVIDENCED`: the handoff provides evidence for every applicable rule and
   records non-applicable conditional triggers.

Only a parent-validated `PERSONA_ACKNOWLEDGED` state permits a separate matched
implementation invocation. Only `PERSONA_EVIDENCED` permits the Implementation Gate
to pass.

## Foundation and native-tool dependency ordering

Persona evaluation is phase-aware. Planning/design roles may define future schema,
artifact, command, and test requirements, but they must not create executable
application artifacts or report missing implementation evidence as an implementation
failure during Planning Council.

When one planned work surface provides the native toolchain required by another
surface, the provider is a hard implementation dependency. A planned-but-unbuilt
provider is `dependency-pending`, not `tool-unavailable`, `no match`, or permission to
use a manual fallback. The dependent implementation may not be acknowledged or
spawned until the provider's foundation rule is evidenced and the native command
discovery check succeeds. For example, a database surface owned by an application
framework must wait for that framework's scaffold and command runner before creating
migrations or seeders.

Native-tool evidence is provenance evidence, not command-presence evidence. It must
show this order:

1. provider foundation created and booted;
2. available native commands discovered;
3. matching native command selected and run;
4. generated path recorded before substantive content was authored;
5. generated artifact adapted in place and retained under established conventions;
6. validation executed against the adapted artifact.

Creating a manual artifact first, generating a shell later, and copying, translating,
porting, or wrapping the earlier content into that shell is non-compliant. Moving a
generated artifact to a nonstandard path, adding custom autoloading to preserve that
move, or retaining empty/duplicate generated placeholders also requires an explicit
approved deviation. Tool absence is a valid no-match only when the approved
architecture does not plan a provider that will supply that tool.

### Database toolchain readiness handoff

A persona whose metadata declares `database_provider: true` owns the native database
toolchain for its backend surface. Its `foundation_rules` prove that the application
is scaffolded and runnable; its `native_tool_rules` prove native command discovery
and selection. Shared orchestration discovers these fields and does not hard-code
framework commands.

Before `database-administrator` acknowledgement or any database implementation,
migration, seed, rollback, query-plan check, or database test, the provider handoff
must exist at
`artifacts/compliance/<run-id>/<database-surface>-database-toolchain-readiness.md`.
Use `.ai/templates/database-toolchain-readiness.md`. Exactly one owning backend
surface and persona must be named. The allowed states are:

- `DB_PROVIDER_PENDING`: the owning backend foundation is planned but not ready.
- `DB_TOOL_SELECTION_PENDING`: the provider runs, but its native database mechanism
  has not been discovered or selected.
- `DB_TOOLCHAIN_READY`: foundation, native discovery and selection, standard paths,
  and chronology are evidenced.
- `DB_STANDALONE_APPROVED`: the approved architecture has no application provider
  and the artifact carries explicit approval for standalone database work.
- `DB_TOOLCHAIN_BLOCKED`: readiness cannot be established without intervention.

Only `DB_TOOLCHAIN_READY` and `DB_STANDALONE_APPROVED` permit database work. Pending
and blocked states are stop states, not permission to create interim SQL or manually
authored framework artifacts. Readiness must predate the first new database artifact,
and that artifact must predate database testing. Existing applications may reference
established foundation and discovery evidence, but still issue a current-run handoff.

The worker sequence is deliberately split because a parent cannot verify a worker's
final response before edits made during the same one-shot invocation:

1. **Acknowledgement invocation (read-only):** receive the parent-built packet, read
   the canonical runtime role and persona, validate that the packet matches them,
   resolve triggers, and return the acknowledgement. Do not create, edit, or delete
   repository files. A mismatch returns `PERSONA_UNRESOLVED`.
2. **Parent checkpoint:** compare the acknowledgement with the canonical packet.
   Missing rule IDs, changed classes, unsupported trigger decisions, unapproved
   deviations, or any repository write fail the checkpoint.
3. **Implementation invocation:** receive the unchanged packet and validated
   acknowledgement reference plus satisfied dependency evidence, implement the
   smallest readable solution consistent with applicable rules, execute role-owned
   checks, and write the durable compliance report required below.
4. **Implementation Gate:** the project manager validates every expected report and
   records a gate verdict before QA may be spawned.

## Ownership boundaries

Shared governance may define security and trust-boundary validation, evidence
expectations, accessibility when UI is involved, approval gates, documentation,
handoffs, deviation tracking, and packet structure.

Only persona files define stack-specific architecture, coding and formatting
standards, dependency choices, testing tools, API documentation details, and
framework practices. Runtime role contracts may require persona loading,
acknowledgement, evidence, and stop behavior, but must not restate persona rules.
Generated adapters may point to this contract and persona discovery, but must not copy
persona content.

## Precedence and deviations

Resolve conflicts from most specific to least specific:

1. System/developer safety constraints.
2. Explicit user requirements and approved deviations.
3. Shared trust-boundary, security, accessibility, and data-safety governance.
4. Applicable persona `REQUIRED` and triggered `CONDITIONAL` rules.
5. Canonical runtime-role and repository/workflow contracts.
6. Persona `DEFAULT` and `ADVISORY` guidance.

Every deviation records rule ID, class, trigger evidence, reason, impact, fallback,
owner, approver, and approval status. A deviation from an applicable `REQUIRED` or
triggered `CONDITIONAL` rule requires explicit approval before implementation or
merge. Defaults and advisory rules do not block, but overrides remain visible.

## Required compliance report

Every matched implementation handoff writes a durable report to
`artifacts/compliance/<run-id>/<runtime-role>-persona-compliance.md` using this
structure. Distinct work surfaces owned by the same role add a stable surface suffix
to avoid collisions. The reusable rendering at
`.ai/templates/persona-compliance-report.md` intentionally mirrors these fields and
must stay synchronized; this contract remains authoritative.

```text
Persona loaded: <path or none>
Packet ID: <same packet ID received from parent>
Acknowledgement: <PERSONA_ACKNOWLEDGED + parent-validated acknowledgement reference + applicable blocking rule IDs>
Database readiness path: <repository-relative artifact path or not-applicable>
Database readiness state: <DB_TOOLCHAIN_READY|DB_STANDALONE_APPROVED|not-applicable>
Shared governance: <rule/policy + evidence or n/a>
Runtime routing: <role/adapter instruction + evidence>
Persona rules:
- <rule ID>; class=<class>; trigger=<applies|does-not-apply>; status=<pass|fail|deviation|n/a>; evidence=<artifact/command/decision>
Category evidence:
- framework and language version: <evidence|n/a>
- persona-specific architecture: <evidence|n/a>
- clean-code and SOLID compliance: <evidence|n/a>
- readability and formatting: <evidence|n/a>
- dependency decisions: <evidence|n/a>
- API documentation: <evidence|n/a>
- accessibility: <evidence|n/a>
- security: <evidence|n/a>
- testing: <evidence|n/a>
- performance and observability: <evidence|n/a>
Deviations: <none or rule ID + reason + impact + fallback + owner + approver/status>
Gate result: <pass|fail>; blocking rule IDs: <none or IDs>
```

Do not add a state, parenthetical explanation, Markdown link label, or other prose to
either literal. Readiness artifacts likewise use exact surface IDs and raw ISO-8601
timestamp values; explanatory prose belongs in their dedicated evidence fields.

Every category must appear even when its value is `n/a`, with a reason. A compliance
defect exists only when an applicable `REQUIRED` or triggered `CONDITIONAL` rule lacks
evidence or has an unapproved deviation. Evidence must identify an artifact, command,
decision, or file-level review result; bare claims such as `implemented`, `reviewed`,
or `tests pass` are insufficient. Formatting and readability defects are reported
under their persona rule IDs.

The project manager validates that each report uses the original packet ID and
persona, includes every canonical rule exactly once with its canonical class, records
every category, and derives the gate result correctly. A missing or malformed report
blocks the Implementation Gate and therefore blocks the QA spawn.

## Review and enforcement boundary

QA/review receives the original packet set, validated acknowledgement references,
durable worker reports, and Implementation Gate verdict. QA independently compares
implementation and evidence against the exact loaded persona; a worker's self-reported
pass is an input, not proof. Rules from one persona must not be applied to another
unless both personas matched distinct work surfaces. Contradictions, missing
acknowledgement, missing category evidence, or unapproved blocking deviations fail the
appropriate gate even when tests pass.

This Markdown contract is the harness-agnostic source of truth. It does not intercept
runtime spawns by itself; each runtime must show the resolved packet before work,
use a separate read-only acknowledgement invocation before implementation, and
consume the durable evidence report at its gates.
