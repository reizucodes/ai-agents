# Delegation Routing Regression Coverage

## Purpose
Capture routing regressions that must remain unambiguous across `INDEX.md`, `.ai/execution/*`, `.ai/delegation/*`, and runtime bootstrap/generation contracts.

## Required Decision Fields
See `.ai/execution/artifact-conventions.md § Preflight Output Template` for required fields and structure.

## Regression Scenarios

| Scenario | Expected Classification/Decision | Required Roles | Fallback Rule |
|---|---|---|---|
| Framework-native context (`.ai/.framework-root` at root) | Exception A applies before preflight; `main_runtime_allowed: true`, delegation suspended | none | Main session acts directly; native subagents allowed; 16-role routing does not apply |
| Build-bootstrap operation (`build claude/codex/opencode agents`) | Exception B applies before preflight; `main_runtime_allowed: true`, delegation suspended | none | Main session executes build workflow directly; adapter presence not checked |
| Frontend Tiny code change | `targeted_required: true`, `delegated_allowed: false` unless scope/risk escalates | `frontend-developer` with the metadata-matched persona | Missing required adapter requires fallback disclosure and approval where targeted was required/requested |
| Backend Tiny code change | `targeted_required: true`, `delegated_allowed: false` unless scope/risk escalates | `backend-developer` with the metadata-matched persona | Missing required adapter requires fallback disclosure and approval where targeted was required/requested |
| Small frontend code change | PM-planned targeted delegation; Vue packet resolved before PM | `project-manager` then `frontend-developer`; planning/design roles only when needed | Missing packet before PM or missing adapter blocks progression |
| Small backend code change | PM-planned targeted delegation; backend packet resolved before PM | `project-manager` then `backend-developer`; planning roles only when needed | Missing packet before PM or missing adapter blocks progression |
| Small full-stack code change | PM-planned targeted delegation; separate backend/frontend packets resolved before PM | `project-manager`, then scoped backend/frontend implementers | One PM-level `Persona: none` cannot replace surface packets |
| Test-only code change | `targeted_required: true`, `delegated_allowed: false` unless scope/risk escalates | `qa-specialist` | Missing `qa-specialist` adapter requires fallback disclosure and approval |
| Pure review/no artifact | `main_runtime_allowed: true`, `targeted_required: false`, `delegated_allowed: false` | none; `pr-manager` optional | No delegation claim; no audit artifact required |
| Review artifact | `main_runtime_allowed: false` when runtime subagents/adapters available, `targeted_required: true` | `pr-manager`, `documentation-writer` | Missing adapter requires disclosure; approval required before simulation |
| Schema change | `targeted_required: true` (or planning-gated when Medium+) | `database-administrator` + `dev-team-lead`; requires `technical-design.md` + migration/rollback notes | Missing `database-administrator` adapter requires disclosure |
| Security-sensitive change | Planning-gated when Medium+ | `cybersecurity-analyst` + relevant implementer; requires `threat-model.md` + proposal review package | Missing `cybersecurity-analyst` adapter requires disclosure |
| Medium feature | Planning Council → implementation → QA → business go/no-go → PR | `project-owner`, `project-manager`, `dev-team-lead` → implementation agents → `qa-specialist` + `qa-team-lead` → `pr-manager` + `documentation-writer` | Implementation must stop before approval; missing required adapter requires disclosure |
| Major feature / refactor | Full 5-phase flow with proposal approval gate | Planning Council + `cybersecurity-analyst` (if sensitive) + `ui-ux-designer` (if UI) → implementation → QA → business gate → PR | Implementation stops until proposal approval; missing adapter requires disclosure |
| Deployment-impacting | Release workflow | `devops-engineer` + `pr-manager` + `documentation-writer`; requires release workflow + run-report | Missing `devops-engineer` adapter requires disclosure |
| Missing required adapter | `fallback_requires_approval: true` for required/requested targeted/delegated routing | exact missing role(s) named in `missing_adapters` | Never silently collapse into parent/main; never claim delegation |
| Prompt-body `Execution mode: targeted` | Routing input only; not automatic spawn | derived from classification after preflight | Parent/main still classifies, checks capability/adapters, then explicitly invokes children only when gates pass |

## Planning Gate Regression
Medium/Major delegated implementation roles must wait for:
- Planning Council outputs (`project-owner`, `project-manager`, `dev-team-lead`),
- required proposal artifacts as repository files (per `.ai/execution/artifact-conventions.md`),
- consolidated proposal review package using `.ai/templates/proposal-review-package.md`,
- explicit implementation approval.

Tiny/Small targeted runs do not require `SPEC_APPROVED` or `ARCHITECTURE_READY` unless risk, scope, ambiguity, contract changes, architecture changes, or explicit user request escalates the task.

## Persona Inheritance Regression
Stack personas are **not** spawnable child roles. The parent resolves every matched
persona file under `.ai/agents/personas/` into a per-surface packet. The matching
runtime worker first receives that packet in a read-only acknowledgement invocation,
then receives the unchanged packet and validated acknowledgement reference in a
separate implementation invocation. If a runtime worker adapter is missing:
- disclose the missing canonical worker,
- request approval before sequential role simulation,
- never claim delegation unless a child was actually spawned/invoked.

Persona regression validation follows `.ai/execution/persona-contract-compliance.md`.
Consumer-project cases must verify dynamic persona resolution, packet propagation,
read-only child acknowledgement, parent validation before source edits, durable
compliance-report creation, applicable-owner Implementation Gate validation before
QA, and QA verification against the original packet. Classification cases must prove that
applicable `REQUIRED` and triggered `CONDITIONAL` failures block, while `DEFAULT`
overrides and `ADVISORY` guidance remain non-blocking and evidenced.

Size-routing cases must additionally prove:
- Tiny resolves packets before direct specialist acknowledgement and uses a root-owned
  Implementation Gate without adding PM.
- Small resolves packets before PM, then uses PM validation at the implementation
  boundary.
- Medium/Major resolve packets before the Planning Council.
- Documentation-only/Q&A runs with no matched or constraining role do not trigger
  persona resolution solely from stack presence.
