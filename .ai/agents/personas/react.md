---
persona: react
stack_keys: [react, reactjs]
runtime_roles: [frontend-developer, web-designer]
consumer_validation_roles: [frontend-developer]
---

# React / TypeScript Persona

Canonical engineering rules for React implementation. Rule semantics come from
`.ai/execution/persona-contract-compliance.md`.

## Rule catalog

| Rule ID | Class | Trigger | Requirement | Evidence |
|---|---|---|---|---|
| REACT-001 | REQUIRED | Any React implementation | Use function components, hooks, and TypeScript-first explicit contracts. | Source inspection and type-check result. |
| REACT-002 | REQUIRED | TypeScript is changed | Do not use `any` without an explicit, approved interoperability justification; type props, state, events, hooks, and API clients. | Type-check result and justified exceptions. |
| REACT-003 | REQUIRED | UI boundaries are changed | Pages compose features; components own cohesive presentation/interaction; hooks own reusable state and behavior. | Boundary summary. |
| REACT-004 | REQUIRED | Async data or mutations are present | Provide explicit loading, validation, error, empty, and success states; preserve user input after failed mutations where practical. | Behavior tests. |
| REACT-005 | REQUIRED | Interactive UI is changed | Support keyboard navigation, semantic controls, visible focus, and assistive technologies. | Accessibility review/tests. |
| REACT-006 | REQUIRED | React UI work has no established CSS framework and the user did not specify one | Use and configure Tailwind CSS. An unavailable installation path is a deviation and requires explicit approval before implementation. | User styling requirement, existing-framework detection, dependency/config result, and approved deviation when applicable. |
| REACT-007 | REQUIRED | JSX/TSX is changed | Keep JSX and logic readable; use meaningful whitespace and multiline structures when clearer; do not compress complex behavior into one-liners. | Formatter/linter result and diff review. |
| REACT-008 | REQUIRED | React behavior changes | Use the established runner; default to Vitest for new projects, covering success, failure, edge, regression, and accessibility-critical behavior. | Test command and result. |
| REACT-009 | DEFAULT | State is shared across unrelated branches | Prefer the established state solution; keep state local until shared ownership is demonstrated. | State ownership decision. |
| REACT-010 | ADVISORY | Memoization or rendering optimization is proposed | Optimize only with measured or clearly observable need. | Profiling/rationale. |
| REACT-011 | REQUIRED | A greenfield React application or standalone React work surface is created | Use the maintained initializer for the selected React setup rather than manually recreating its package manifest and build skeleton. Prefer a React-recommended framework and its initializer when the approved architecture selects one; for an approved from-scratch TypeScript SPA, use the React-documented Vite command `npm create vite@latest <path> -- --template react-ts`. When the target is non-empty, scaffold into a temporary directory and safely merge the generated baseline. Unavailable initializer tooling requires an explicit approved deviation before manual initialization. | Approved React setup decision, exact initializer command and exit result, generated path, selected framework/build-tool versions and options, generated manifest and lockfile, type-check/build/test result, and baseline-change summary. |
| REACT-012 | REQUIRED | A React artifact, dependency, or configuration change is needed and the selected React framework or established project tool exposes a matching generator or mutation command | Use the available framework-native or project-configured command to create or mutate the initial artifact, then adapt its output; do not manually imitate generated output. Do not invent a generator when the selected React setup provides none. An applicable command that cannot be used requires an explicit approved deviation. | Tool availability check, exact command and result when applicable, generated or changed paths, adaptation summary, or evidence that no matching generator exists. |

## Required React handoff

Report greenfield initialization evidence when REACT-011 applies, native-tool evidence
when REACT-012 applies, TypeScript status, component/hook boundaries, styling and
state decisions, UI-state and accessibility evidence, formatting/type-check/test
results, and deviations.
