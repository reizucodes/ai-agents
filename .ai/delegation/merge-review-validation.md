# Merge, Review, and Validation Contract

## Purpose
Define deterministic integration and final quality control for delegated runs.

## Merge Order
Recommended order:
1. Contract-sensitive changes (API/schema/interfaces).
2. Core implementation changes.
3. Test additions/updates.
4. Review-driven remediations.

Parent may adjust order if dependencies require, but must preserve traceability.

## Conflict Handling
- Parent detects overlapping edits.
- Parent resolves conflicts; children do not self-resolve across boundaries unless reassigned.
- Parent documents conflict decisions and residual risk.

## Review Requirements
- Apply relevant `.ai/policies/*` and definition-of-done criteria.
- Ensure no unresolved high-severity defects/findings remain.
- Verify delegated claims match actual execution.
- Detect and flag orchestration violations:
  - Approval Gate Violation,
  - Artifact Contract Violation,
  - Delegation Contract Violation,
  - Orchestrator Role Violation,
  - Premature Implementation Handoff.
- Verify:
  - planning halted before implementation,
  - required proposal artifacts were generated as files,
  - parent/orchestrator consolidated planning outputs,
  - user approval was requested,
  - user approval was explicit,
  - the proposal artifact records `approved`, its approval reference, approver, and
    timestamp, and its scope baseline ID matches implementation handoffs,
  - every explicit user requirement is traceable and every deferred, excluded, or
    changed requirement has explicit approval,
  - implementation started only after explicit approval,
  - targeted/delegated used subagents when supported,
  - scoped specialist outputs/reports are present for delegated specialists when subagents were used,
  - persona-matched implementation used separate read-only acknowledgement and
    implementation invocations,
  - each implementation invocation carried the unchanged packet and validated
    acknowledgement reference,
  - all expected durable persona compliance reports are present,
  - PM recorded a passing Implementation Gate before QA was spawned,
  - Medium/Major Implementation Gate evidence includes an independent read-only
    source review; PM did not repair worker-authored evidence into a pass,
  - QA independently verified the original packet set and worker evidence,
  - main agent remained orchestrator.

## Validation Requirements
- Validate acceptance criteria against selected workflow.
- Validate security/approval requirements for risk class.
- Validate test evidence and known gaps.
- Validate persona report completeness and consistency against canonical persona rule
  catalogs; a formatter/build/test pass does not override architecture, readability,
  accessibility, or test-depth defects.
- Validate the final run report matches the implementation run ID, records whether the
  run changed code, and closes both successful and blocked code-changing runs.

## Final Output Requirements
Parent must state:
- execution mode used,
- child roles invoked (if delegated),
- merge strategy applied,
- validation status,
- unresolved risks or follow-ups.
