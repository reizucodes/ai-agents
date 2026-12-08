# Proposal Review Package

Use this template after planning agents complete and before implementation agents are spawned.

## Gate Record
- Run ID:
- Classification: `tiny|small|medium|major`
- Proposal Gate: `pending|approved`
- Scope baseline ID:
- Approval evidence/reference: `<required when approved>`
- Approved by: `<required when approved>`
- Approved at: `<timestamp required when approved>`

The proposal remains `pending` until all required scope decisions are resolved and
explicit user approval is recorded. A later handoff cannot override a pending gate.

## Scope Summary
- What will be changed:
- What will not be changed:

## Requirement and Scope Traceability

Every explicit user requirement must appear exactly once. `deferred`, `excluded`, or
`changed` dispositions require explicit approval and an approval reference.

| Requirement ID | User-stated requirement | Disposition (`included|deferred|excluded|changed`) | Acceptance/evidence target | Reason | Approval reference |
|---|---|---|---|---|---|
|  |  |  |  |  |  |

## Planning Artifacts
- Project-manager report path:
- Product-spec path:
- Architecture plan path:
- Workflow-specific artifact paths:

## Project Manager Summary
- Classification:
- Risks:
- Assumptions:
- Execution strategy:

## Product Spec Summary
- User goal:
- UX/content direction:
- Acceptance criteria:

## Architecture Summary
- Proposed structure:
- Files/folders to create or modify:
- Technical approach:
- Dependencies:

## Proposed Implementation Plan
- Ordered steps:
- Agent handoff plan:
- Validation plan:

## Risks / Open Questions
- Risks:
- Assumptions:
- Decisions needing approval:

## Approval Request
The workflow must stop here.

Implementation must not begin until explicit user approval is received.

Accepted approvals:
- approved
- proceed
- continue
- implement
- equivalent explicit approval

After approval, update the Gate Record and preserve the approved scope baseline ID in
every implementation handoff. Any later scope change returns this gate to `pending`
and requires a new approval.
