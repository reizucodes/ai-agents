# Quality Gates Policy

## Purpose
Prevent unsafe workflow progression with mandatory gate validation for the gates selected by workflow and risk path.

Workflow files determine gate depth/applicability by risk level (low/medium/high). Once a gate is selected, its requirements are mandatory.
For low-risk work, evidence may be lightweight (for example: focused checks, targeted tests, concise validation notes) while still meeting Definition of Done and applicable safety policies.

## Architecture Gate
### Requirements
- Feature specification exists.
- Acceptance criteria defined.
- Risks identified.
- Architecture documented.
- API contracts defined when applicable.

### Failure Behavior
Stop progression and request missing inputs before implementation starts.

### Example
A new endpoint is proposed without response/error contract. Gate fails until contract is defined.

## Proposal Gate
### Requirements
- Planning outputs are complete for required planning roles.
- Required proposal artifacts exist as repository files.
- Parent/orchestrator consolidated planning outputs into a proposal review package.
- The proposal contains a run ID, scope baseline ID, structured gate state, and a
  requirement traceability row for every explicit user requirement.
- Every `deferred`, `excluded`, or `changed` requirement has explicit approval
  evidence; unresolved scope deltas keep the gate pending.
- User explicitly approved implementation.
- The proposal is updated to `Proposal Gate: approved` with approval reference,
  approver, and timestamp. Handoff prose cannot override a pending proposal artifact.

### Failure Behavior
Stop progression and block implementation handoff until artifacts, consolidation, and explicit approval are complete.
Any approved-scope change returns the Proposal Gate to pending and invalidates later
implementation handoffs until the revised baseline is explicitly approved.

### Example
Planning notes exist in chat but required proposal files are missing. Proposal gate fails.

## Implementation Gate
### Owner
For Tiny direct-spawn work, the root orchestrator validates this gate before
completion, review, or QA when QA applies. For Small/Medium/Major PM-planned work,
`project-manager` validates the gate and the root enforces its verdict. On OpenCode,
root PM performs both responsibilities. Progression is forbidden until the applicable
owner records a passing verdict.

### Requirements
- Feature implementation complete for agreed scope.
- Every included requirement in the approved scope baseline has concrete
  implementation and test evidence; no unapproved scope delta exists.
- Tests added for changed behavior.
- Documentation updated.
- No compilation/build errors.
- No failing required tests.
- For persona-matched work, each implementation role completed a separate read-only
  acknowledgement invocation and the parent validated it before source edits.
- The parent handoff contains one complete, unchanged persona packet per work surface,
  or explicitly records `Persona: none` for that surface.
- Every expected durable report exists at
  `artifacts/compliance/<run-id>/<role>-persona-compliance.md` (with a surface suffix
  when required), and the gate manifest has one passing persona-surface row for every
  current-run implementation report, including database-administrator when database
  work occurred.
- The canonical compliance report includes every applicable rule and all categories:
  version, architecture, clean code/SOLID, readability/formatting, dependencies, API
  documentation, accessibility, security, testing, performance/observability, and
  deviations.
- Only an applicable `REQUIRED` or triggered `CONDITIONAL` persona rule blocks for
  missing evidence or an unapproved deviation. `DEFAULT` and `ADVISORY` rules do not
  block.
- Report packet IDs, persona paths, rule IDs, and rule classes match the original
  packet and canonical persona. Every applicable rule appears exactly once.
- Evidence is concrete and reviewable; bare pass claims or generic successful build,
  formatter, or test commands do not prove architecture, readability, accessibility,
  or test-depth rules.
- Native-tool evidence proves chronology and provenance: provider foundation and
  command discovery preceded generation, generation preceded substantive content,
  and adaptation remained at the generated conventional path. Post-hoc shell
  generation around earlier manual content, custom path/autoload workarounds, empty
  placeholders, or a missing provider dependency fails the applicable blocking rule
  unless explicitly approved.
- Database work has exactly one current-run readiness artifact for its surface. Its
  metadata-derived owner is unambiguous, its state is `DB_TOOLCHAIN_READY` or
  `DB_STANDALONE_APPROVED`, and its chronology proves readiness preceded the first
  new database artifact, which preceded database testing.
- Readability evidence includes changed-file inspection of dense chains, payloads,
  validation arrays, callbacks, constructors, migrations, and fixtures. Formatter
  success alone cannot pass a readability rule.
- For Medium/Major work, a separate read-only implementation-compliance review checks
  worker claims against source, tests, and the exact persona packets before PM derives
  the verdict. The review records each rule ID, worker claim, independent evidence,
  result, and contradiction status. PM rejects malformed or contradicted reports and
  must not rewrite worker evidence into a pass.
- The framework consumer validator succeeds for the run's packet/report set. A
  passing gate references a valid result artifact generated by
  `tools/validate_persona_contracts.py --validator-run-id <run-id>
  --write-validator-result <path>` using `.ai/templates/consumer-validator-result.md`.
  A missing, stale, malformed, or non-zero result is a hard failure and cannot be
  overridden by report prose or an independent review.
- The approved persona plan includes all implementation packets and is reconciled
  against discovered work surfaces; each result records its plan and validator hash.
  Archive superseded gates and retain each validator result. QA identifies the exact
  gate and result it reviewed, including their digests.
- The applicable gate owner records a consolidated pass/fail verdict and blocking
  rule IDs before completion, review, or QA.

### Failure Behavior
Return implementation deficiencies to their owning implementation roles and block QA
handoff until resolved. Missing acknowledgement/report evidence is an orchestration
defect even when the implementation and tests otherwise pass.

### Example
Feature compiles locally but integration tests fail on validation edge case. Gate fails.

## Quality Gate
### Requirements
- `qa-specialist` review complete; `qa-team-lead` consolidates results.
- `cybersecurity-analyst` review complete when risk is Medium+ or auth/data boundaries changed.
- Critical defects resolved.
- Acceptance criteria satisfied.
- QA/review compares the implementation against the loaded persona and runtime
  contract and records contradictions as contract defects, even when tests pass.
- QA received the original packet set, validated acknowledgement references, durable
  reports, and passing Implementation Gate, and independently verified persona-rule
  evidence rather than relying on worker self-attestation.
- No unapproved persona/runtime contradictions remain.

### Failure Behavior
Block merge/release progression.

### Example
QA finds authorization bypass (high severity). Gate remains blocked until fix + retest.

## Release Gate
### Requirements
- Documentation complete (`documentation-writer` / `doc-team-lead`).
- Required tests passing.
- PR review completed by `pr-manager`.
- Deployment plan documented by `devops-engineer`.
- Rollback plan documented and validated.

### Failure Behavior
Block release readiness status.

### Example
No rollback for schema migration is documented. Release gate fails.
