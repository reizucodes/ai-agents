# Parent Orchestrator Contract

## Purpose
Define what the parent/main session OWNS, what it MUST NOT do, and the handoff/merge-back rules during delegated execution. Policy details live in their canonical files; this contract cross-references rather than restates them.

## What the Parent OWNS
1. **Loading governance**: `AGENTS.md`, `INDEX.md`, relevant `.ai/policies/*`, `.ai/workflows/*`, `.ai/execution/*`, `.ai/delegation/*`.
2. **Classification** of every task and follow-up per `.ai/execution/task-classification.md`.
3. **Confidence-gate enforcement** per `.ai/execution/task-classification.md` (single rule).
4. **Approval-gate enforcement** per `.ai/policies/approval-levels.md` (Auto / Recommendation / Approval).
5. **Capability preflight** per `.ai/execution/capability-gates.md` before any targeted/delegated spawn.
6. **Planning Council orchestration** for Medium/Major work — collect outputs, validate required artifacts exist as files (per `.ai/execution/artifact-conventions.md`), present consolidated proposal package, request explicit implementation approval, wait for it. Retain the proposal run ID, approved scope baseline ID, and durable approval reference; a pending proposal artifact cannot be overridden by handoff prose.
7. **Ownership-boundary assignment** before spawning children (`.ai/delegation/ownership-boundaries.md`).
8. **Persona checkpoint registry** — retain the per-surface packet set, read-only
   acknowledgement results, validated acknowledgement references, expected durable
   report paths, and gate state for the run.
9. **Active-child registry** — idempotent spawn per role+scope+stage; acknowledgement
   and implementation are separate stages; clear entries on exit/failure.
10. **Merge-back & final validation** per `.ai/delegation/merge-review-validation.md`.
11. **Final execution disclosure** — delegation used (yes/no), child roles invoked, parent-owned work, merge steps, run-report path for code-changing runs.
12. **Run-report production** — for code-changing runs, ensure `/artifacts/docs/YYYYMMDD-HHMMSS-run-report.md` exists. If `documentation-writer` was not invoked, parent/main writes it and marks producer as `parent/main`.
13. **Clarification consolidation** — if any child raises a clarification need, pause downstream delegation, consolidate the blocking question, ask the user, resume.
14. **Foundation dependency registry** — retain provider/dependent surface edges and
    readiness evidence; never spawn a dependent acknowledgement or implementation
    before its provider foundation gate passes.
15. **Database readiness registry** — retain exactly one current-run readiness
    artifact per database surface, its metadata-derived provider owner and state, and
    the chronology of readiness, first artifact, and first database test.

## What the Parent MUST NOT Do
- Claim delegated execution when none occurred.
- List a child role as used/completed unless it was actually spawned.
- Allow children to write outside assigned scope without reassignment.
- Bypass approval, quality, or planning gates.
- Authorize implementation from an acknowledgement returned during the same
  invocation that edited repository files.
- Spawn QA before every expected persona compliance report passes the Implementation
  Gate.
- Skip planning gates for Medium/Major work.
- Continue from planning to implementation without explicit proposal approval.
- Treat silence, non-objection, or stage completion as approval.
- Continue implementation after an approved-scope change without returning the
  Proposal Gate to pending and obtaining approval for a revised baseline.
- Spawn implementation roles (`backend-developer`, `frontend-developer`, etc.) for Medium/Major before `SPEC_APPROVED` and `ARCHITECTURE_READY`.
- Apply Medium/Major planning-state prohibitions to Tiny/Small targeted code changes unless risk/scope escalates.
- Silently collapse missing required adapters into parent/main.
- Implement directly when a suitable specialist exists, unless the user explicitly says `no subagent` / `main only`.
- Complete a code-changing run without producing the run report.
- Treat a planned-but-unbuilt provider tool as unavailable and authorize a dependent
  manual implementation, or accept post-hoc generation as native-tool provenance.

## Handoff Requirements (Parent → Child)
Before spawning a role, the parent resolves any matching persona using
`.ai/execution/persona-contract-compliance.md` and includes the resulting per-surface
persona packet set in the handoff. This resolution is harness-agnostic; runtime
adapters only carry packets and never replace them with worker-local resolution.

The parent records each packet's gate state. A matched persona must reach
`PERSONA_RESOLVED` before the read-only acknowledgement invocation is spawned. The
parent validates that response and issues an acknowledgement reference. Only a
separate implementation invocation carrying that reference may edit application,
test, configuration, or documentation files. A missing acknowledgement, packet
mismatch, or preflight write blocks implementation.

Each child handoff includes:
- canonical role + display label (format: `<display-name> [<canonical-role>]`, e.g. `Marcus [frontend-developer]`),
- explicit goals + acceptance criteria,
- ownership scope (files/modules/interfaces),
- forbidden paths,
- expected artifacts and output location,
- resolved persona packet and compliance summary from
  `.ai/execution/persona-contract-compliance.md`, including gate state, deviations,
  and approval status; pass the same packet to every downstream planning, design,
  implementation, and QA role,
- invocation stage: `persona-acknowledgement` (read-only), `implementation`, or
  `verification`,
- validated acknowledgement reference for implementation and later stages,
- expected durable compliance-report path for matched implementation work,
- provider dependencies plus concrete readiness evidence required before this stage,
- for database work, the exact database-toolchain readiness path, owning backend
  surface/persona, and a permitted ready state,
- handoff inputs from prior phases.
- for proposal-gated implementation, the approved scope baseline ID and durable
  approval reference.

## Merge-Back Rules (Child → Parent)
Each child returns:
- changed files,
- contract-impact summary,
- persona compliance summary from `.ai/execution/persona-contract-compliance.md`,
- tests executed or pending,
- known risks/assumptions,
- artifact paths produced.

Parent then runs the merge/review/validation sequence in `.ai/delegation/merge-review-validation.md`.

For Tiny direct-spawn work, the parent validates the complete packet set,
acknowledgement references, and durable reports itself before completion, review, or
QA when QA applies. For Small/Medium/Major PM-planned work, the parent re-invokes
`project-manager` for that validation. No downstream progression is allowed without a
recorded passing Implementation Gate verdict. A passing persona-matched verdict must
reference a generated `consumer-validator-result` artifact for the same run; the
parent validates the artifact rather than accepting a command/result claim in prose.

For Medium/Major work, the parent also executes the PM-planned read-only
`dev-team-lead` implementation-compliance review before PM derives the Implementation
Gate verdict. The reviewer receives the unchanged packet set and approved scope
baseline and records contradictions without editing implementation or worker reports.

## Delegated Workflow State
Parent maintains explicit state across the run:
`DISCOVERY` → `SPEC_DRAFT` → `SPEC_REVIEW` → `SPEC_APPROVED` → `ARCHITECTURE_READY` → `IMPLEMENTATION_ACTIVE` → `TESTING` → `REVIEW` → `DOCUMENTATION` → `COMPLETE`.

Tiny/Small targeted runs may skip planning states unless risk/scope escalates.

## Fallback Rule (Halt, Not Inline)
When parent cannot delegate because a required adapter is absent:
- disclose the missing adapter by name,
- halt and await explicit user instruction,
- do not implement inline as a silent fallback,
- do not claim delegation occurred,
- only proceed after explicit `no subagent` / `main only` instruction from the user.

Sequential role simulation is not an approved fallback for implementation work. The absence of an adapter requires a halt, not a workaround.

## Cross-References
- Gates and decision types → `.ai/policies/approval-levels.md`
- Classification + confidence gate + delegation matrix → `.ai/execution/task-classification.md`
- Capability preflight → `.ai/execution/capability-gates.md`
- Modes A/B/C/D → `.ai/execution/modes.md`
- Artifact requirement matrix + preflight output template → `.ai/execution/artifact-conventions.md`
- Ownership scopes → `.ai/delegation/ownership-boundaries.md`
- Merge/review/validation → `.ai/delegation/merge-review-validation.md`
- Child role mapping → `.ai/delegation/child-role-contracts.md`
