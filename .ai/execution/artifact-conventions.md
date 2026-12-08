# Artifact Conventions Contract

## Purpose
Define lightweight, runtime-agnostic artifact conventions for planning, architecture, testing, review, and run-report outputs, and codify when artifacts are required.

## Artifact Requirement Matrix

| Work type | Required artifacts |
|---|---|
| Tiny / Small (non-sensitive) | none beyond conversation outputs |
| Medium feature | `feature-spec.md`, run-report |
| Major feature / major fix / major refactor | `feature-spec.md` + `technical-design.md` + run-report + proposal review package |
| Schema change | `technical-design.md` + migration/rollback notes |
| Security-sensitive | `threat-model.md` + proposal review package |
| Deployment-impacting | `release.md` workflow + run-report |
| PR/release handoff | PR description by `pr-manager` + run-report |

Persona-matched code-changing work additionally requires one durable compliance report
per implementation role and work surface under
`/artifacts/compliance/<run-id>/<runtime-role>-persona-compliance.md`. Add a stable
surface suffix when one role owns more than one distinct packet. These reports are
gate artifacts, not optional documentation.

Database implementation also requires one current-run toolchain readiness handoff at
`/artifacts/compliance/<run-id>/<database-surface>-database-toolchain-readiness.md`,
using `.ai/templates/database-toolchain-readiness.md`. The owning backend provider
issues it after foundation and native-tool discovery. The parent completes its first
artifact/test chronology and validates an allowed ready state before the
Implementation Gate. Planning-only runs do not require this implementation artifact.

Medium/Major persona-matched implementation additionally requires a read-only
implementation compliance review based on
`.ai/templates/implementation-compliance-review.md` before the Implementation Gate.

The parent records the approved implementation packet inventory as JSON objects with
`persona`, `role`, and canonical repository-relative `surface` fields at
`artifacts/compliance/<run-id>/persona-plan.json`. Include planned roles even when no
manifest can reveal them. Supply this plan to consumer validation.

Every passing persona-matched Implementation Gate also requires a generated consumer
validator result under `/artifacts/compliance/<run-id>/` with a unique filename,
written by `tools/validate_persona_contracts.py --validator-run-id <run-id>
--write-validator-result <path>`. The gate references that exact path; test-command
prose, copied output, or a hand-authored result does not substitute for the artifact.
Use a fresh validator-result filename for every attempt; archive superseded gate
records under `artifacts/history/<run-id>/`. QA records exact paths and digests for
the gate and result reviewed. Runtime SQLite database files and sidecars are excluded
from the input digest; source, migrations, seeders, manifests, the persona plan, and
current compliance/readiness reports remain covered. Keep intentional database
fixtures elsewhere in a non-database format if they must participate in this digest.

Risk tier → matrix mapping lives in `.ai/policies/risk-classification.md`.

## Definitions
- **Code-changing run**: any run that changes repository files (source, tests, configs, docs, workflow contracts, generated artifacts). Pure Q&A / explanation / search / planning-only runs with no file changes are not code-changing.
- **Run report (audit) artifact**: required when the matrix says "run-report". Path: `/artifacts/docs/YYYYMMDD-HHMMSS-run-report.md`. Contents:
  - run ID, task summary, run type, `code_changing: true|false`, classification,
    `proposal_required: true|false`, execution mode,
  - approved scope baseline ID and proposal approval reference when proposal-gated,
  - parent-session work (orchestration / preflight / merge / final validation),
  - delegated child agents actually invoked,
  - per-surface persona packet IDs and persona paths,
  - read-only acknowledgement invocations and parent-validated references,
  - durable persona compliance-report paths,
  - consumer-validator result artifact path and validated result,
  - PM's Implementation Gate verdict and blocking rule IDs,
  - QA's independent persona-verification status,
  - files changed, tests run, artifacts produced,
  - final result/status, unresolved risks/blockers,
  - whether `documentation-writer` produced the report or parent/main produced it.
- Participation accuracy: do not list an agent as used/completed unless it was actually spawned/invoked.
- Runtime trace exports are separate artifacts and do not replace the run report.
- Run closure: blocked and failed code-changing runs still require a run report. A
  planning-only report cannot close a run that later produced implementation artifacts.

## Filename Convention
Timestamp-first for chronological sortability:
`YYYYMMDD-HHMMSS-<artifact-name>.<ext>`

- Filename-safe numeric timestamp, generated at creation time, placed before the descriptive name.
- Applies under `specs`, `architecture`, `tests`, `reviews`, `docs`, `reports`.
- Historical artifacts are not retroactively renamed.

Examples:
- `/artifacts/specs/20260528-221530-feature-spec.md`
- `/artifacts/architecture/20260528-221545-technical-design.md`
- `/artifacts/tests/20260528-221610-test-report.md`
- `/artifacts/reviews/20260528-221630-review.md`
- `/artifacts/docs/20260528-221700-run-report.md`

## Artifact Directories
- `/artifacts/<workflow-or-task-name>/` — preferred root for planning/proposal artifacts for a specific workflow run.
- `/artifacts/specs/` — feature specs, consolidated specs, spec diagrams.
- `/artifacts/architecture/` — technical-design handoff artifacts, technical diagrams.
- `/artifacts/tests/` — test plans, traceability, validation evidence.
- `/artifacts/reviews/` — review findings, approvals, remediation summaries.
- `/artifacts/docs/` — run reports, parent fallback audit reports, documentation handoff summaries.

Directory creation rule: artifact directories are expected outputs and should be created on demand when a phase runs and the directory is missing. Code-changing runs require the run report even when `documentation-writer` is not invoked.

Proposal-gate rule: chat-only planning summaries do not satisfy proposal artifact requirements when the matrix requires artifacts. Required proposal artifacts must be actual repository files before implementation begins. Parent uses `.ai/templates/proposal-review-package.md` to present artifact paths and consolidated planning output before requesting approval. The package records a run ID, structured pending/approved state, scope baseline ID, requirement traceability, and durable approval evidence. Any approved-scope change returns the package to pending.

## Diagram Source Format
- Mermaid (`.mmd` or fenced Markdown blocks) is canonical.
- PNG/SVG rendering is optional and must not be required.

## Diagram Generation Rules
Generate for Medium/Major when they improve clarity: async flows, payment/auth/order systems, multi-service interactions, stateful workflows.
Skip for Tiny tasks, isolated bugfixes, straightforward CRUD.

## Phase Ownership
- `project-manager` / `project-owner` — optional high-level planning/workflow diagrams for Medium/Major.
- `dev-team-lead` — technical/system/sequence/component/integration diagrams as implementation handoff artifacts.
- `ui-ux-designer` — user/state/flow diagrams as specification artifacts.
- `documentation-writer` / `doc-team-lead` — run-specific docs reports + documentation handoff status.
- Executors consume approved diagrams/specs; they do not redefine business/process flows.

## Preflight Output Template

Before any `targeted` or `delegated` execution, parent/main records the following preflight result (internal record or emitted artifact, per runtime):

```yaml
runtime_spawn_supported: true|false|unknown
execution_mode_input:
  value: auto|sequential|targeted|delegated
  source: runtime_metadata|prompt_body_fallback|default
classification:
  size: tiny|small|medium|major
  code_changing: true|false
  artifact_generating: true|false
required_roles: [<canonical role names>]
available_adapters: [<role names with usable adapters>]
missing_adapters: [<role names with missing/stale adapters>]
delegation_decision:
  main_runtime_allowed: true|false
  targeted_required: true|false
  delegated_allowed: true|false
  fallback_requires_approval: true|false
fallback_action: none|parent_main|sequential_role_simulation_pending_approval|sequential_role_simulation_approved|stop_for_missing_capability
persona_packets:
  - packet_id: <run-local stable identifier>
    surface: <work surface>
    role: <canonical runtime role>
    persona: <path or none>
    gate_state: PERSONA_RESOLVED|PERSONA_UNRESOLVED
    applicable_rules: [<canonical rule IDs>]
    conditional_triggers: {<rule ID>: <applies|does-not-apply + evidence>}
```

When persona resolution is not triggered, use `persona_packets: []`. When it is
triggered, one entry per constrained work surface is required; a single PM-level
`Persona: none` value cannot replace downstream backend/frontend/database/operational
packets.

Role selection examples:
- Frontend Tiny code change: `required_roles: [frontend-developer]`.
- Backend Tiny code change: `required_roles: [backend-developer]`.
- Test-only code change: `required_roles: [qa-specialist]`.
- Pure review / no artifact: `required_roles: []`, `pr-manager` optional.
- Review artifact: `required_roles: [pr-manager, documentation-writer]`.
- Medium feature implementation after approval: planning roles plus implementation, `qa-specialist`, `pr-manager`, `documentation-writer`.

## Canonical Rule
- `.ai/*` remains canonical for process and role contracts.
- Artifacts are versionable execution outputs stored in the repository.
- Diagram artifacts are outputs, not new agent types.
