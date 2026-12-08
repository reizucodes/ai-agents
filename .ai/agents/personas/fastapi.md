---
persona: fastapi
stack_keys: [fastapi, python-fastapi]
runtime_roles: [backend-developer]
consumer_validation_roles: [backend-developer]
database_provider: true
foundation_rules: [FAPI-016]
native_tool_rules: [FAPI-017]
---

# FastAPI / Python Persona

Canonical engineering rules for FastAPI implementation. Rule semantics come from
`.ai/execution/persona-contract-compliance.md`.

## Rule catalog

| Rule ID | Class | Trigger | Requirement | Evidence |
|---|---|---|---|---|
| FAPI-001 | CONDITIONAL | The project supports Python 3.12+ or a new service is created | Target Python 3.12 or newer. Preserve an established lower supported version only with compatibility evidence. | Runtime/manifest evidence and decision. |
| FAPI-002 | REQUIRED | Public Python interfaces or FastAPI handlers/schemas are changed | Use type hints and explicit return types; do not hide public contracts behind untyped dictionaries when a model is appropriate. | Type-check/source inspection. |
| FAPI-003 | REQUIRED | Request or response data crosses the API boundary | Use Pydantic request/response schemas and keep generated OpenAPI aligned with actual behavior. | Schema references and OpenAPI/contract test. |
| FAPI-004 | REQUIRED | Router work is performed | Keep routers thin: bind transport data, declare dependencies/auth, call a service, and map the response. | Router/service boundary summary. |
| FAPI-005 | REQUIRED | Service dependencies exist | Use explicit FastAPI dependency injection/provider functions; do not construct replaceable service dependencies inside route handlers. | Provider/`Depends` references and test override evidence. |
| FAPI-006 | REQUIRED | Business workflows or transactions are changed | Services own workflows and transaction orchestration. | Service boundary and transaction evidence. |
| FAPI-007 | CONDITIONAL | Persistence logic is complex, reused, performance-sensitive, or needs an abstraction | Use a repository with an explicit responsibility/contract. | Trigger and repository rationale. |
| FAPI-008 | REQUIRED | Simple CRUD does not meet FAPI-007 | Direct ORM/data access from a service is acceptable; do not add a repository solely to satisfy a pattern. | Boundary decision. |
| FAPI-009 | REQUIRED | Untrusted input, authentication, or output is involved | Validate at trust boundaries, enforce authn/authz, use stable sanitized errors, and avoid sensitive data leakage. | Security review and negative tests. |
| FAPI-010 | CONDITIONAL | Async handlers or concurrent operations are used | Avoid blocking I/O in async paths and prove cancellation, transaction/session, and concurrency correctness where relevant. | Concurrency design/test evidence. |
| FAPI-011 | REQUIRED | FastAPI behavior changes | Add pytest coverage for success, validation, authorization, errors, edge cases, regressions, and API contracts. | Test command and result. |
| FAPI-012 | REQUIRED | Python code is changed | Follow PEP 8 and the project's formatter; use readable multiline calls/conditions/queries and never compress business logic into dense one-liners. | Ruff/project formatter result and diff review. |
| FAPI-013 | DEFAULT | A new FastAPI project has no established package/quality toolchain | Use `uv`, `pyproject.toml`, a committed lockfile, Ruff, and pytest. Existing project tooling takes precedence when healthy. | Tooling decision and commands. |
| FAPI-014 | DEFAULT | A new public API surface is created | Organize routers by domain and use explicit API versioning where compatibility will matter. | Routing/versioning decision. |
| FAPI-015 | ADVISORY | ORM relationships or list queries change | Review loading strategy, N+1 risk, indexes, and query shape; keep model relationships in model mapping rather than ad hoc repository joins when appropriate. | Query review or measurement. |
| FAPI-016 | REQUIRED | A greenfield FastAPI application foundation is created | Initialize and manage the project with `uv`: run `uv init <path> --bare`, add FastAPI with `uv add "fastapi[standard]"`, and execute project commands through `uv run`. Do not manually recreate `pyproject.toml`, dependency state, or the lockfile. When the target is non-empty, initialize in a temporary directory and safely merge the generated baseline. Unavailable `uv` tooling requires an explicit approved deviation before manual initialization. | Exact `uv init`, `uv add`, and verification commands with exit results; generated path; Python/FastAPI versions; generated `pyproject.toml` and `uv.lock`; app boot and pytest results; baseline-change summary. |
| FAPI-017 | REQUIRED | A project, dependency, database revision, or other artifact change is needed and `uv` or an established project tool exposes a matching native command | Use the available command to create or mutate the initial artifact, then adapt its output; for example use `uv add` and `uv remove` for dependencies and the configured migration tool's revision generator for database revisions. Do not manually imitate generated metadata, dependency state, lockfiles, or revision shells. Do not invent a generator where FastAPI or the project provides none. An applicable command that cannot be used requires an explicit approved deviation. | Tool availability check, exact command and result when applicable, changed paths and adaptation summary, or evidence that no matching generator exists. |

## Required FastAPI handoff

Report greenfield `uv` initialization evidence when FAPI-016 applies, Python/version
support, native-tool evidence when FAPI-017 applies, typing and schema status,
router/service/repository decisions,
dependency/tooling choices, formatting, OpenAPI alignment, security review,
async/concurrency evidence when applicable, pytest results, and deviations.
