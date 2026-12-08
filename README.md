# AI Agent Library

## Purpose
A reusable, runtime-agnostic agent and workflow library for AI coding assistants (Claude Code, Codex, OpenCode). It defines 16 canonical roles, 8 inheritable technology personas, 4 workflows, and a governance layer for moving work from idea to commit.

## Installation
### Option 1: Bootstrap a New Project
Use this when starting a brand-new project from the framework.

```bash
git clone <repo-url> <project-folder>
cd <project-folder>

rm -rf .git
rm .ai/.framework-root
git init
```

After initialization, the new project owns its own Git history. The framework repository is no longer required.

> **Important:** `.ai/.framework-root` is a sentinel that marks the ai-agents source repo as framework-native. It must not exist in consumer projects — delete it immediately after cloning.

Runtime assets retained in the project:

```txt
AGENTS.md
INDEX.md
CLAUDE.md
opencode.json
.ai/
.claude/
.codex/
.opencode/
tools/validate_persona_contracts.py
tests/fixtures/persona_compliance_cases.json
```

The framework `README.md` may be replaced with project-specific documentation.

### Option 2: One-Stop Runtime Installation
Use this when you want the full runtime payload in an existing repository: Claude, Codex, OpenCode, shared contracts, and runtime command entrypoints.

Preview first:

```bash
rsync -avh --dry-run --itemize-changes \
  --exclude='.DS_Store' \
  --exclude='.ai/.framework-root' \
  --exclude='.claude/agents/' --exclude='.codex/agents/' --exclude='.opencode/agents/' \
  AGENTS.md \
  INDEX.md \
  CLAUDE.md \
  opencode.json \
  .ai \
  .claude \
  .codex \
  .opencode \
  /path/to/existing-project/
```

Then perform the sync:

```bash
rsync -avh \
  --exclude='.DS_Store' \
  --exclude='.ai/.framework-root' \
  --exclude='.claude/agents/' --exclude='.codex/agents/' --exclude='.opencode/agents/' \
  AGENTS.md \
  INDEX.md \
  CLAUDE.md \
  opencode.json \
  .ai \
  .claude \
  .codex \
  .opencode \
  /path/to/existing-project/
```

Always run the dry-run command first. `.ai` intentionally does not use a trailing slash (in `rsync`, a trailing slash copies directory contents; no trailing slash copies the directory itself).

For the one-stop installation and each runtime-specific installation below, also
preview and install the validator and its fixture without replacing consumer tests:

```bash
rsync -avhnR tools/validate_persona_contracts.py tests/fixtures/persona_compliance_cases.json /path/to/existing-project/
rsync -avhR tools/validate_persona_contracts.py tests/fixtures/persona_compliance_cases.json /path/to/existing-project/
```

For persona-matched implementation, create a current-run JSON plan at
`artifacts/compliance/<run-id>/persona-plan.json` containing an array of objects
with `persona`, `role`, and repository-relative `surface` fields. Include every
planned implementation role, including roles that cannot be discovered from a
manifest. From the consumer root run:

```bash
python3 tools/validate_persona_contracts.py --root . --consumer-root . \
  --plan artifacts/compliance/<run-id>/persona-plan.json \
  --validator-run-id <run-id> --run-scoped \
  --write-validator-result artifacts/compliance/<run-id>/validator-result-001.md
```

Replace the placeholders with actual paths and the run ID. Each retry must use a
new result filename. The plan is an approved packet inventory, not a replacement for
persona resolution or its acknowledgement. A pass checks it against detected stacks.

Included in the one-stop payload:
- `AGENTS.md` is the canonical instruction source.
- `CLAUDE.md` is the Claude Code runtime entrypoint.
- `opencode.json` is the OpenCode runtime configuration entrypoint.
- `.ai/*` is the canonical workflow / agent / runtime library.
- `.claude/commands/*`, `.codex/commands/*`, and `.opencode/commands/*` are committed runtime command entrypoints.

Generated later, not copied by default:
- `.claude/agents/*.md`
- `.codex/agents/*.toml`
- `.opencode/agents/*.md`

Use the runtime-specific install snippets below only when you intentionally want a narrower payload.

### Claude Code Runtime Installation

```bash
rsync -avh \
  --exclude='.DS_Store' \
  --exclude='.ai/.framework-root' \
  --exclude='.claude/agents/' \
  AGENTS.md \
  INDEX.md \
  CLAUDE.md \
  opencode.json \
  .ai \
  .claude \
  ../your-project/
```

Notes:
- `.claude/commands/*.md` are committed runtime entrypoints, including the native ponytail commands.
- `.claude/agents/*.md` is not installed by default.
- Claude adapters are generated later through `build-claude-agents` (16 adapters).

### Codex Runtime Installation

```bash
rsync -avh \
  --exclude='.DS_Store' \
  --exclude='.ai/.framework-root' \
  --exclude='.codex/agents/' \
  AGENTS.md \
  INDEX.md \
  opencode.json \
  .ai \
  .codex \
  ../your-project/
```

Notes:
- `.codex/commands/*.toml` are committed runtime entrypoints, including the native ponytail commands.
- `.codex/agents/*.toml` is not installed by default.
- Codex adapters are generated later through `build-codex-agents` (16 adapters).

#### Test a fresh Codex project

Run this from the `ai-agents` checkout that contains the files you want to test. A remote clone reflects the version committed to that remote.

```bash
smoke_project=$(mktemp -d /tmp/ai-agents-smoke.XXXXXX)
rsync -aR --exclude='.DS_Store' --exclude='.ai/.framework-root' \
  --exclude='.codex/agents/' \
  AGENTS.md INDEX.md opencode.json .ai .codex \
  tools/validate_persona_contracts.py tests/fixtures/persona_compliance_cases.json \
  "$smoke_project/"
git -C "$smoke_project" init -q
cd "$smoke_project"
test ! -e .ai/.framework-root
python3 -B tools/validate_persona_contracts.py
codex
```

1. Ask Codex to **build codex agents**. Check for 16 `.codex/agents/*.toml` files and `.ai/reports/codex-adapter-run-report.md`.
2. Give it a small, disposable task such as: “Create `SMOKE.md` with a one-paragraph description of this test project. Limit the change to that file and report which named worker did the work. Do not commit.”
3. Check that the named worker ran and that only the requested file changed during the task. If the runtime cannot invoke the named adapter, record that as a runtime issue. A generated adapter file alone does not establish successful delegation.

This exercises the standard consumer setup and routing. Historical evaluation reports and per-run evidence are retained as local development artifacts and are not part of this branch's staged framework payload.

### OpenCode Runtime Installation

```bash
rsync -avh \
  --exclude='.DS_Store' \
  --exclude='.ai/.framework-root' \
  --exclude='.opencode/agents/' \
  AGENTS.md \
  INDEX.md \
  opencode.json \
  .ai \
  .opencode \
  ../your-project/
```

Notes:
- `opencode.json` is the OpenCode runtime configuration (16-role `agent:` block, `project-manager` primary, other 15 subagents).
- `.opencode/commands/*` are committed runtime entrypoints.
- `.opencode/agents/*` is generated later through `build-opencode-agents`.

The following are not part of the runtime installation payload:

```txt
README.md
docs/
```

Existing source code, Git history, CI/CD, and project documentation remain untouched.

### First Steps
1. Read `INDEX.md`.
2. Provide a goal (vague or specific).
3. Keep the main session orchestration-only (`project-manager`) and let it delegate matching work.
4. Pause only when a Recommendation or Approval gate is triggered.

## Usage
1. Start from `INDEX.md` and let the main session classify the task.
2. The main session walks the 5-phase flow (Planning Council → Implementation → QA → Business Go/No-Go → Commit/PR) and delegates per phase.
3. Run a workflow from `.ai/workflows/` (feature, bugfix, refactor, release).
4. Use templates from `.ai/templates/` for required artifacts.

## Available Commands
| Command | Purpose |
| --- | --- |
| `build-claude-agents` | Generate the 16 Claude subagent adapters from `.ai/agents/runtime/*`. |
| `build-codex-agents` | Generate the 16 Codex agent adapters from `.ai/agents/runtime/*`. |
| `build-opencode-agents` | Generate the 16 OpenCode subagent adapters from `.ai/agents/runtime/*`. |
| `build-project-intelligence` | Generate or refresh repository context so agents understand the codebase, architecture, conventions, integrations, testing strategy, and technical debt. |

## Agents

The framework defines **16 canonical runtime roles** in `.ai/agents/runtime/` and **8 inheritable technology personas** in `.ai/agents/personas/`. The runtime files are the only source for adapter generation. Personas are read on demand and never spawned as adapters.

Role groupings:

- **Planning Council** — `project-owner`, `project-manager`, `junior-project-manager`, `dev-team-lead`, `ui-ux-designer`, `cybersecurity-analyst`
- **Implementation** — `backend-developer`, `frontend-developer`, `database-administrator`, `devops-engineer`, `web-designer`
- **QA** — `qa-specialist`, `qa-team-lead`
- **Commit / PR** — `pr-manager`, `documentation-writer`, `doc-team-lead`

Persona inheritance: `backend-developer` inherits `.ai/agents/personas/<laravel|fastapi|node-express|python>.md` when the task matches the stack. `frontend-developer` inherits `.ai/agents/personas/<vue|react>.md`. `web-designer` may inherit relevant frontend personas. Stack files are skill inheritance, not separate workers.

## Workflows

Four workflows, all following the same 5-phase flow:
- `feature.md` — new behavior / new capability
- `bugfix.md` — defect repair with regression coverage
- `refactor.md` — internal improvement with behavior preserved
- `release.md` — production rollout with rollback and monitoring

Tiny work routes directly to the matching specialist and skips planning roles. Major work runs the full Planning Council.

## Artifact Requirements

The general artifacts below scale with the change. Persona-matched code changes also require the run-scoped persona evidence described in [artifact conventions](.ai/execution/artifact-conventions.md).

| Work type | Required artifacts |
|---|---|
| Tiny / Small (non-sensitive) | none beyond conversation outputs |
| Medium feature | `feature-spec.md` + run-report |
| Major feature / major fix / major refactor | `feature-spec.md` + `technical-design.md` + run-report + proposal review package |
| Schema change | `technical-design.md` + migration / rollback notes |
| Security-sensitive | `threat-model.md` + proposal review package |
| Deployment-impacting | `release.md` workflow + run-report |
| PR / release handoff | PR description by `pr-manager` + run-report |

## Governance

Three gate types defined in `.ai/policies/approval-levels.md`:
- **Auto** — runtime proceeds, no human input.
- **Recommendation** — runtime presents options, defaults to the safe path, logs the decision.
- **Approval** — runtime halts and requires explicit user approval before proceeding.

Surviving policies under `.ai/policies/`:
- `approval-levels.md` — three gate types + risky-action templates
- `quality-gates.md` — Quality Gate (owned by `qa-team-lead`) and Release Gate (owned by `pr-manager`)
- `risk-classification.md` — Tiny / Small / Medium / Major + schema / deploy / security tiers
- `definition-of-done.md` — per-role and per-work-item completion criteria
- `secrets-management.md` — credential and sensitive-data handling

## Runtime Adapters

The framework is runtime-agnostic. Each runtime build workflow reads sources **only** from `.ai/agents/runtime/*` and emits **16** adapter files:

| Runtime | Adapter Output | Build Workflow |
|---|---|---|
| Claude Code | `.claude/agents/*.md` | `build-claude-agents` |
| Codex | `.codex/agents/*.toml` | `build-codex-agents` |
| OpenCode | `.opencode/agents/*.md` | `build-opencode-agents` |

Persona files under `.ai/agents/personas/*` are never generated as adapters; runtime roles inherit them on demand when the task matches the stack.

Repository default state:
- ships with `AGENTS.md`, `INDEX.md`, `CLAUDE.md`, `opencode.json`, and runtime contracts under `.ai/runtimes/{claude,codex,opencode}/*`
- ships with committed runtime command entrypoints under `.claude/commands/*`, `.codex/commands/*`, and `.opencode/commands/*`
- does not ship with `.claude/agents/*`, `.codex/agents/*`, or `.opencode/agents/*`

Generated adapters are derivative artifacts. Canonical sources remain `.ai/agents/runtime/*`.

## First Claude Code Session
1. Open Claude Code in the project.
2. Claude reads `CLAUDE.md`, `AGENTS.md`, `INDEX.md`.
3. Claude discovers runtime contracts under `.ai/runtimes/claude/*`.
4. Claude can execute `build-claude-agents`.
5. Generated adapters appear under `.claude/agents/*.md` (16 files).

## OpenCode Runtime Usage

OpenCode reads `AGENTS.md` and `opencode.json` `instructions` to load canonical `.ai/*` contracts. `.opencode/commands/*.md` are source-level entrypoints. Natural invocation `build opencode agents` is handled by `.opencode/commands/build-opencode-agents.md`, which routes to `.ai/workflows/build-opencode-agents.md` and generates static markdown adapters.

In the `ai-agents` source repository, `build-opencode-agents` refuses generation by default. Use a consumer/test project; source-repo generation requires explicit override: `override: generate opencode agents in source repo`.

OpenCode may also create runtime-managed dependency artifacts under `.opencode/` during startup or command execution (e.g. `.opencode/package.json`, `.opencode/node_modules/`). Those are OpenCode-owned and not generated by `ai-agents`.

Consumer/test generation flow:

```bash
mkdir ../opencode-framework-test

rsync -avh \
  --exclude='.git' \
  --exclude='.DS_Store' \
  --exclude='.ai/.framework-root' \
  AGENTS.md \
  INDEX.md \
  CLAUDE.md \
  opencode.json \
  .ai \
  .claude \
  .codex \
  .opencode \
  ../opencode-framework-test/
```

```bash
cd ../opencode-framework-test
opencode
```

Then run: `build opencode agents`.

### Runtime Routing Metadata
Runtime metadata may label the routing shape as `auto`, `sequential`, `targeted`, or `delegated`, but that metadata is secondary. Framework default behavior:
- the main session is not an implementation agent,
- matching specialist work is delegated by default,
- parent-only implementation requires explicit user instruction (`no subagent`, `main only`) or explicit approval after disclosed fallback,
- pure non-code-changing analysis/review work may remain parent-only.

Two pre-preflight exceptions suspend delegation before any routing runs (defined in `.ai/execution/modes.md`):
- **Exception A — Framework-Native Context:** `.ai/.framework-root` exists at repo root → main session acts directly; the 16-role delegation model does not apply. This sentinel is present only in the ai-agents source repo.
- **Exception B — Build-Bootstrap:** prompt matches `build claude/codex/opencode agents` → main session executes the build workflow directly; no adapter presence check runs.

### Agent Display Names
Generated agents self-identify as:

```text
<nickname> [<canonical-role>]
```

Examples:
- `Beacon [project-manager]`
- `Anchor [backend-developer]`
- `Canvas [frontend-developer]`
- `Scout [qa-specialist]`
- `Audit [pr-manager]`
- `Quill [documentation-writer]`

### Adapter Governance
- `AGENTS.md` remains canonical.
- Adapter drift validation (`.ai/execution/adapter-drift-validation.md`) applies to all three runtimes.
- Generated adapters under `.claude/agents/*`, `.codex/agents/*`, `.opencode/agents/*` are derived from `.ai/agents/runtime/*` only.

## Minimalism (Ponytail)

This framework embeds the [ponytail](https://github.com/DietrichGebert/ponytail) minimalism philosophy natively — no plugin install required.

Before writing any code, all implementation agents apply this decision ladder:

1. Does this need to exist? — skip if no (YAGNI)
2. Does stdlib provide it? — use it
3. Is there a native platform/framework feature? — use it
4. Is it already installed? — use the existing dependency
5. Can it be one line? — write one line
6. Only then: minimum viable implementation

Non-negotiables that are never cut: validation, auth, error handling, data safety, security, accessibility.

Mark intentional simplifications with a `ponytail:` comment. Use `/ponytail-review` to scan a diff, `/ponytail-audit` to scan the whole repo, and `/ponytail-debt` to harvest all `ponytail:` markers into a ledger. These commands are available natively in Claude, OpenCode, and Codex runtimes.

## Workflow Philosophy
Scale process according to risk:
- Tiny / Small work runs on the fast path with no required artifacts.
- Medium / Major work runs the full 5-phase flow with the artifacts the matrix demands.
- Security-sensitive and deployment-impacting work always engages the appropriate specialist (`cybersecurity-analyst`, `devops-engineer`).
- Pause for user input only at Recommendation or Approval gates.

## Templates
- `task.md` — Tiny / Small daily work items
- `feature-spec.md` — Medium and Major feature definition
- `technical-design.md` — Major work and schema changes
- `adr.md` — lightweight architecture decision record
- `pr-review.md` — structured review output consumed by `pr-manager`
- `test-plan.md` — test design and execution planning
- `threat-model.md` — security-sensitive change artifact

## Examples
- `laravel-project` — backend feature collaboration (`backend-developer` + laravel persona + `qa-specialist` + `pr-manager`)
- `vue-project` — frontend feature collaboration (`frontend-developer` + vue persona + `qa-specialist`)
- `react-project` — frontend feature collaboration (`frontend-developer` + react persona + `qa-specialist`)
- `fastapi-project` — API feature collaboration (`backend-developer` + fastapi persona + `qa-specialist` + `pr-manager`)

## Customization
- Keep role sections intact (`Role`, `Responsibilities`, `Constraints`, etc.).
- Add stack-specific rules to the relevant persona file under `.ai/agents/personas/`, not to runtime roles.
- Extend workflows by adding explicit handoff contracts, not vague instructions.

## Contribution Guidelines
1. Add or update one role / persona / workflow / template per change.
2. Preserve required section headers for compatibility.
3. Include at least one practical example update when behavior changes.
4. Ensure strong typing, testing, and API contract guidance remain explicit.
