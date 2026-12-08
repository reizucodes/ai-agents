---
persona: python
stack_keys: [python]
runtime_roles: [backend-developer]
consumer_validation_roles: [backend-developer]
database_provider: true
foundation_rules: []
native_tool_rules: [PY-009]
---

# Python Persona

Canonical engineering rules for Python services, automation, and CLI work. FastAPI
work uses the more specific FastAPI persona. Rule semantics come from
`.ai/execution/persona-contract-compliance.md`.

## Rule catalog

| Rule ID | Class | Trigger | Requirement | Evidence |
|---|---|---|---|---|
| PY-001 | CONDITIONAL | The project supports Python 3.12+ or new standalone code is created | Target Python 3.12 or newer. | Runtime/manifest evidence. |
| PY-002 | REQUIRED | Public functions, classes, or models are changed | Add type hints and explicit return types; use explicit data contracts for structured boundaries. | Type-check/source inspection. |
| PY-003 | DEFAULT | Structured data has behavior or validation needs | Use dataclasses, typed models, or Pydantic according to project conventions and boundary needs. | Model choice rationale. |
| PY-004 | REQUIRED | Python behavior changes | Add deterministic pytest coverage for success, validation, failures, edge cases, and regressions. | Test command and result. |
| PY-005 | REQUIRED | Python code is changed | Follow PEP 8 and the configured formatter/linter; use readable multiline structures and no dense one-line business logic. | Formatter/linter and diff review. |
| PY-006 | REQUIRED | Automation touches files, services, or production data | Make operations failure-aware and safe to retry where practical; validate destructive targets and avoid leaking secrets. | Safety/error-path evidence. |
| PY-007 | CONDITIONAL | A CLI or package is distributed | Define explicit entry points, dependency boundaries, supported versions, and usage documentation. | Packaging/docs evidence. |
| PY-008 | ADVISORY | Module boundaries are changing | Favor cohesive modules and explicit dependencies; add architecture layers only when responsibility, reuse, complexity, or testability justifies them. | Boundary rationale. |
| PY-009 | REQUIRED | A Python project, dependency, package, database revision, or configuration change is needed and the selected or established project tool exposes a matching generator or mutation command | Use the available native or project-configured command to create or mutate the initial artifact, then adapt its output; do not manually imitate generated metadata, dependency state, lockfiles, revision shells, or configuration. Do not invent a generator when the selected toolchain provides none. An applicable command that cannot be used requires an explicit approved deviation. | Tool availability check, exact command and result when applicable, generated or changed paths and adaptation summary, or evidence that no matching generator exists. |

## Required Python handoff

Report Python compatibility, typing/contracts, dependency and packaging decisions,
native-tool evidence when PY-009 applies, formatting, safety/error handling, pytest
results, and deviations.
