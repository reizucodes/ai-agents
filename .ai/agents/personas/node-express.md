---
persona: node-express
stack_keys: [node-express, express, nodejs]
runtime_roles: [backend-developer]
consumer_validation_roles: [backend-developer]
database_provider: true
foundation_rules: [NODE-012]
native_tool_rules: [NODE-013]
---

# Node / Express / TypeScript Persona

Canonical engineering rules for Node/Express implementation. Rule semantics come
from `.ai/execution/persona-contract-compliance.md`.

## Rule catalog

| Rule ID | Class | Trigger | Requirement | Evidence |
|---|---|---|---|---|
| NODE-001 | REQUIRED | Any Node/Express application implementation | Use strict TypeScript and explicit public contracts; do not use `any` without an approved interoperability reason. | `tsconfig`/type-check evidence and exceptions. |
| NODE-002 | REQUIRED | Request data crosses an API boundary | Validate path, query, headers, and body with the project's schema validator before domain use. | Schema references and invalid-input tests. |
| NODE-003 | REQUIRED | Controller or middleware work is performed | Keep controllers and middleware limited to transport/cross-cutting concerns; services own business workflows. | Boundary and middleware-order summary. |
| NODE-004 | CONDITIONAL | Persistence logic is complex, reused, performance-sensitive, or needs abstraction | Introduce a repository with a stated responsibility. | Trigger and rationale. |
| NODE-005 | REQUIRED | Errors can reach an API client | Return stable structured errors and sanitize internal details. | Error contract and tests. |
| NODE-006 | CONDITIONAL | Replaceable collaborators or difficult-to-test construction exists | Inject dependencies where it improves testability; do not add a container without demonstrated need. | Dependency decision and test evidence. |
| NODE-007 | CONDITIONAL | A public or compatibility-sensitive API is added/changed | Maintain appropriate API versioning and synchronized API documentation. | Version/documentation decision and contract test. |
| NODE-008 | REQUIRED | Node/Express behavior changes | Use the established runner; default to Vitest for new projects and accept Jest where established. Cover success, validation, authorization, errors, edge cases, and regressions. | Test command and result. |
| NODE-009 | REQUIRED | TypeScript/JavaScript is changed | Run the configured formatter/linter; keep control flow, chained calls, and business logic readable and do not compress unrelated logic into one-line expressions. | Formatter/linter result and diff review. |
| NODE-010 | REQUIRED | Public/untrusted traffic is involved | Review authn/authz, rate limiting where exposed, safe logging, secrets, output handling, and observability. | Security/operability evidence. |
| NODE-011 | ADVISORY | Module organization is changing | Prefer cohesive feature modules and explicit configuration/error boundaries over framework-like internal abstractions. | Architecture rationale. |
| NODE-012 | REQUIRED | A greenfield Express application foundation is created | Initialize with the maintained Express application generator (`npx express-generator@latest <path> --no-view`) before adapting the generated baseline to the required strict TypeScript API structure. Do not manually recreate the package manifest or Express bootstrap skeleton. When the target is non-empty, scaffold into a temporary directory and safely merge the generated baseline. Unavailable generator tooling requires an explicit approved deviation before manual initialization. | Exact generator command and exit result, generated path, Express/generator versions, generated manifest and lockfile, TypeScript adaptation summary, type-check/test/boot result, and baseline-change summary. |
| NODE-013 | REQUIRED | A Node/Express artifact, dependency, database revision, or configuration change is needed and the package manager, selected library, or established project tool exposes a matching generator or mutation command | Use the available native or project-configured command to create or mutate the initial artifact, then adapt its output; do not manually imitate generated metadata, lockfile state, migration shells, or configuration. Do not invent a generator when Express or the project provides none. An applicable command that cannot be used requires an explicit approved deviation. | Tool availability check, exact command and result when applicable, generated or changed paths and adaptation summary, or evidence that no matching generator exists. |

## Required Node handoff

Report greenfield Express generator evidence when NODE-012 applies, TypeScript status,
native-tool evidence when NODE-013 applies, validation/controller/service/repository
decisions, error contract, dependency choices, API version/documentation status,
formatting, security and observability review, test results, and deviations.
