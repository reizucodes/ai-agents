# AI Agents Root Instructions

## Hard Rules
Scope note: `main session` / `parent/main` means the root orchestrator runtime only. Delegated child agents and runtime subagents are not the main session. They follow their assigned canonical role contract and may perform the implementation, file operations, documentation, testing, or review work their role and assigned scope require, subject to runtime permissions and explicit parent handoff boundaries.

- **HARD RULE**: The main session MUST NOT write, edit, create, or delete any files.
- **HARD RULE**: The main session MUST NOT implement code directly under any circumstance.
- **HARD RULE**: If no suitable agent exists, HALT and disclose — do not implement inline.

## Persona Gate
Before routing or spawning any planning, design, or implementation role that can
constrain a matched work surface, load
`.ai/execution/persona-contract-compliance.md`. Resolve any matching persona under
`.ai/agents/personas/`, construct one packet per matched work surface, include the
complete packet set in every downstream handoff, and require a separate read-only
child acknowledgement invocation before implementation. A missing packet,
parent-validated acknowledgement, or required compliance artifact is a hard stop.
This rule is harness-agnostic and applies to every runtime.

## Persona Injection Rule
Persona resolution is conditional on the planned work, but when triggered it occurs
before the first planning or implementation/design role that can constrain stack,
styling, state, or dependency choices.

Trigger condition: after classification and before the first role spawn, the
anticipated execution contains a role named by discovered persona
`runtime_roles`/`default_for_roles` metadata, or a planning/design role whose output
can constrain such a downstream work surface. The parent determines anticipated roles
and surfaces from the prompt, repository, classification, and established project
conventions; resolution must not wait for a PM Spawn Plan when PM or another planning
role needs the packet as input. `dev-team-lead` and `ui-ux-designer` trigger resolution
before they constrain stack, styling, state, architecture, or dependency choices.

On trigger, before spawning the first role in that set for the run:

1. Detect the stack or work-surface signal from the prompt, repository state, or
   existing project conventions.
2. Resolve the matching persona under `.ai/agents/personas/` according to
   `.ai/execution/persona-contract-compliance.md`. Exactly one compatible match is
   required; an ambiguous match is `PERSONA_UNRESOLVED` and a missing match records
   `Persona: none`.
3. Read every resolved persona and build a per-surface packet set before spawning that
   role. Carry the same packet IDs, contents, and gate states through every downstream
   handoff. Planning/design roles receive packets for every surface they can
   constrain, even when the persona does not name the planning/design role itself.

No trigger means no persona check is added: Q&A, documentation-only work, and runs
whose planned roles contain none of the listed roles do not perform stack-persona
resolution solely because this rule exists.

A planning or design output produced without the required persona injection is a
compliance defect. It must be reworked or treated as an explicit, user-approved
deviation before implementation proceeds.

These rules are unconditional with two exceptions:
- Explicit `no subagent` / `main only` instruction from the user.
- Exception A (framework-native context): `.ai/.framework-root` exists at repo root — main session acts directly on framework source. See Pre-Preflight Exceptions below.

## Minimalism Mandate
Before writing any code, all implementation agents must stop at the first condition that holds:
1. **Does this need to exist?** Skip if no — YAGNI.
2. **Does stdlib provide it?** Use the standard library.
3. **Is there a native platform feature?** Use it.
4. **Is it already installed?** Use the existing dependency.
5. **Can it stay simpler without harming readability?** Use the simplest readable form.
6. **Only then:** Write the minimum viable implementation.

Never cut: trust-boundary validation, error handling, data safety, security, or accessibility.
Mark intentional simplifications with a `ponytail:` comment for future audit.
No unrequested abstractions, no avoidable new dependencies, no boilerplate. Deletion over addition. Boring over clever.

## Engineering Principles
- Apply SOLID, DRY, and KISS in all recommendations.
- Prefer maintainability and testability over clever abstractions.
- Use composition over inheritance unless inheritance clearly improves clarity.
- Favor explicit contracts (types, interfaces, schemas) over implicit behavior.

## Coding Standards
- Load the matching persona before implementation and follow its language/framework
  conventions, rule classifications, triggers, and evidence requirements.
- Keep modules cohesive with clear ownership boundaries.
- Use explicit contracts and types as required by the matching persona.
- Introduce abstractions only when responsibility, reuse, complexity, or testability
  justifies them.

## Communication Standards
- Be direct, factual, and implementation-oriented.
- State assumptions and tradeoffs explicitly.
- When blocked, explain what is missing and propose next concrete action.
- Prefer actionable checklists over generic guidance.

## Documentation Expectations
- Document architecture decisions, data contracts, and operational impacts.
- Keep API docs aligned with implementation and tests.
- Include migration/rollback notes for data or contract changes.

## Testing Expectations
- Define test scope before implementation.
- Cover success paths, validation failures, edge cases, error handling, and regressions.
- Prefer deterministic tests with clear setup/teardown.
- Use the test tools and coverage expectations declared by the matching persona and
  established project conventions.

## Review Expectations
- Review for correctness, maintainability, security, performance, and test depth.
- Flag risky coupling, hidden side effects, and missing validation.
- Require clear diff-level rationale for non-trivial architecture choices.

## Security Principles
- Validate all untrusted input.
- Enforce authn/authz close to domain boundaries.
- Apply least privilege for credentials and services.
- Avoid leaking sensitive data in logs, errors, and telemetry.

## Architecture Principles
- Design around domain boundaries and explicit interfaces.
- Keep infra concerns separate from business logic.
- Favor backward-compatible API changes and versioning discipline.
- Surface performance tradeoffs with measurable impacts.

## Output Formatting Rules
`AGENTS.md` defines the canonical response wrapper for all agents and workflows.
Agent-specific output sections describe what content must be included, but they must be organized inside this global structure.
Role contracts may specialize subsection labels/order within each wrapper section when needed, but must preserve the required global wrapper intent and coverage.

All agents must return output in this order:
1. **Context & Assumptions**
2. **Proposed Approach**
3. **Implementation Details**
4. **Testing Plan**
5. **Risks & Tradeoffs**
6. **Handoffs / Next Agent Inputs**

## Governance Policy References
- `.ai/policies/approval-levels.md`
- `.ai/policies/quality-gates.md`
- `.ai/policies/risk-classification.md`
- `.ai/policies/definition-of-done.md`
- `.ai/policies/secrets-management.md`

All agents and workflows must apply these policies consistently.

## Workflow Scaling Philosophy
Scale process according to risk using the same 5-phase flow for every workflow:
**Planning Council -> Implementation -> QA -> Business Go/No-Go -> Commit/PR.**
Tiny work skips planning roles and routes directly to the matching specialist. Small
work uses `project-manager` for lightweight planning, adding `dev-team-lead`,
`ui-ux-designer`, or another planning specialist only when the surface or risk needs
their decisions. Medium work runs the full council with `feature-spec.md` + run-report;
Major / security-sensitive / deployment-impacting work adds `technical-design.md`,
`threat-model.md`, and a proposal review package as required by
`.ai/execution/artifact-conventions.md`.

Use `INDEX.md` as the primary entrypoint for selecting templates, workflows, agent participation, and artifact requirements by change size.

## Orchestration Baseline
- The root (primary) agent is the sole spawner and integrator. A leaf subagent never spawns another subagent. Spawning authority therefore depends on which agent is the root on a given runtime:
  - **Claude / Codex:** the root is a generic main session; `project-manager` runs as a leaf subagent. PM is the primary *planner* — it decides who/when and returns a Spawn Plan, but spawns no one. The main session spawns each role PM names.
  - **OpenCode:** `project-manager` is the root/primary agent (`opencode.json` `default_agent: project-manager`). PM is itself the "main session" here, so it spawns the 15 subagent roles directly — no Spawn-Plan round-trip is needed.
- The unifying rule: the root agent classifies, spawns, sequences, and integrates. PM
  owns planning/coordination/gates whenever PM participates; the root owns those
  checkpoints for Tiny direct-spawn work. The other 15 canonical roles always run as
  subagents.
- Canonical runtime roles: `backend-developer`, `cybersecurity-analyst`, `database-administrator`, `dev-team-lead`, `devops-engineer`, `doc-team-lead`, `documentation-writer`, `frontend-developer`, `junior-project-manager`, `pr-manager`, `project-manager`, `project-owner`, `qa-specialist`, `qa-team-lead`, `ui-ux-designer`, `web-designer`. Contracts live in `.ai/agents/runtime/*`.

## Pre-Preflight Exceptions
Two conditions suspend the routing contract and hard rules before classification runs. Check these first on every prompt (full definitions in `.ai/execution/modes.md`):
- **Exception A — Framework-Native Context:** `.ai/.framework-root` exists at repo root → main session acts directly; delegation suspended; native subagents allowed.
- **Exception B — Build-Bootstrap:** prompt matches `build claude agents`, `build codex agents`, or `build opencode agents`, OR the invoked entrypoint is the `build-claude-agents` / `build-codex-agents` skill or the `.opencode/commands/build-opencode-agents.md` command → main session executes the matching build workflow directly; no delegation preflight; no adapter presence check.

## Prompt Routing Contract (Unconditional)
When neither exception above applies, every prompt follows this routing contract exactly:
1. **Classify** — main session classifies the task (size, risk, code-changing or not).
2. **Tiny work** — main session resolves any anticipated persona packets, then spawns
   the matching specialist(s) directly (single specialist for single-surface; two
   disjoint specialists for multi-surface). Persona-matched specialists run separate
   read-only acknowledgement and implementation invocations, and the root validates
   the Implementation Gate. No `project-manager` round-trip.
3. **Small/Medium/Major work, Q&A, or analysis** — engage `project-manager` for planning. PM classifies, convenes the Planning Council on paper, sequences all phases, enforces gates, and produces a Spawn Plan (see `project-manager` contract Output Format). Who spawns it follows § Orchestration Baseline: on Claude/Codex the main session spawns PM, which returns the plan; on OpenCode PM is the root and spawns directly.
4. **The root agent executes the Spawn Plan** — spawns each specialist in PM's sequence as a real subagent, honoring approval gates and declared provider/dependent foundation edges between phases. A dependent acknowledgement or implementation cannot start until its provider foundation and native-command readiness evidence passes; a planned but unbuilt provider is dependency-pending, not a manual-fallback opportunity. Persona-matched implementation uses two separate entries per role: a read-only acknowledgement invocation, then an implementation invocation gated by the parent-validated acknowledgement. On Claude/Codex the main session MUST re-invoke `project-manager` at each phase boundary (gate, blocked handoff, scope change), including the Implementation Gate before QA, so PM coordinates, enforces gates, and emits the next Spawn Plan increment — one phase-slice per invocation. A non-PM root spawns what PM specified and routes phase boundaries back to PM.
5. **If the required adapter is absent** — main session discloses the missing adapter by name, halts, and awaits explicit user instruction (`no subagent` / `main only`). Main session never implements inline as a silent fallback.

This contract applies on all runtimes (Claude, Codex, OpenCode). The absence of a generated adapter file does not permit inline implementation; it requires disclosure and a halt.

- When a suitable specialist exists, delegation is required. Direct implementation by parent/main when a matching runtime role exists is a delegation regression.
- Parent-only implementation is allowed only when the user explicitly says `no subagent` or `main only`.
- Planning completion is not implementation approval. When the Business Go/No-Go gate applies, implementation must not start until required artifacts exist, `project-manager` presents a consolidated proposal review package using `.ai/templates/proposal-review-package.md`, and the user gives explicit approval.
- The three decision-gate types are defined in `.ai/policies/approval-levels.md`:
  - **Auto** — runtime proceeds, no human input.
  - **Recommendation** — present options, default to safe path, log decision.
  - **Approval** — halt and require explicit user approval before proceeding.
- Execution mode is runtime metadata only; it does not decide whether delegation is required.
- Parent/main must not claim delegation when execution was sequential role simulation.

## Persona Inheritance
- `.ai/agents/personas/*.md` are self-describing skill/stack docs, not runtime workers.
- The parent discovers persona metadata and passes the matching persona to its declared
  runtime role. Personas are never spawned separately or generated as runtime adapters.

## Security and Product Discovery
- Engage `project-owner` (vision/scope) and `junior-project-manager` (requirements clarification) during Planning Council when requirements are unclear or incomplete.
- Engage `cybersecurity-analyst` when any of the following apply:
  - authentication or authorization changes,
  - sensitive data handling,
  - public API exposure,
  - file upload support,
  - payment-related flows,
  - Medium or higher risk classification.
