---
persona: vue
stack_keys: [vue, vuejs]
runtime_roles: [frontend-developer, web-designer]
consumer_validation_roles: [frontend-developer]
---

# Vue / TypeScript Persona

Canonical engineering rules for Vue implementation. Rule semantics come from
`.ai/execution/persona-contract-compliance.md`.

## Rule catalog

| Rule ID | Class | Trigger | Requirement | Evidence |
|---|---|---|---|---|
| VUE-001 | REQUIRED | Any Vue implementation | Use Vue 3 Composition API and TypeScript-first code. | Component/script inspection and type-check result. |
| VUE-002 | REQUIRED | TypeScript is changed | Do not use `any` without an explicit, approved interoperability justification; type props, emits, models, stores, and API clients. | Type-check result and any justified exceptions. |
| VUE-003 | REQUIRED | Views or components are changed | Views compose features; components own one cohesive presentation or interaction responsibility; composables own reusable state and behavior. | Boundary summary and changed-file review. |
| VUE-004 | CONDITIONAL | A view/component has multiple unrelated responsibilities or is difficult to test/scan | Split it along cohesive ownership boundaries; do not use arbitrary line-count limits. | Responsibility/testability rationale. |
| VUE-005 | REQUIRED | Async data or mutations are present | Render explicit loading, validation, error, empty, and success states; preserve user-entered data after failed mutations where practical. | Behavior tests and UI-state evidence. |
| VUE-006 | REQUIRED | Interactive UI is changed | Support keyboard navigation and assistive technologies, visible focus, semantic labels, and live-region announcements where needed. | Accessibility test/review evidence. |
| VUE-007 | REQUIRED | Vue UI work has no established CSS framework and the user did not specify one | Use and configure Tailwind CSS. An unavailable installation path is a deviation and requires explicit approval before implementation. | User styling requirement, existing-framework detection, dependency/config result, and approved deviation when applicable. |
| VUE-008 | REQUIRED | Vue templates or scripts are changed | Preserve readable formatting, meaningful whitespace, braces, and multiline structures when clearer; do not compress complex template/script logic or business behavior into one-liners. | Formatter/linter result and diff review. |
| VUE-009 | REQUIRED | Vue behavior changes | Use Vitest for success, failure, error, edge, regression, and accessibility-critical behavior unless the established project test runner supersedes it. | Test command and result; override evidence if applicable. |
| VUE-010 | DEFAULT | Shared state is required across unrelated component branches | Use the project's established store; use Pinia in a new Vue project. Keep local state local. | State ownership decision. |
| VUE-011 | ADVISORY | Performance concerns are suspected | Lazy-load heavy routes/components and optimize reactivity only with observable need or measurements. | Performance rationale or measurement. |
| VUE-012 | REQUIRED | A greenfield Vue application or standalone Vue work surface is created | Initialize with the official `create-vue` scaffolder (`npm create vue@latest` or its documented pnpm, Yarn, or Bun equivalent). Do not manually recreate the package manifest, Vite configuration, TypeScript setup, or directory skeleton. When the target is non-empty, scaffold into a temporary directory and safely merge the generated baseline. Unavailable tooling requires an explicit approved deviation before manual initialization. | Exact scaffold command and exit result, generated path, selected create-vue options, generated manifest and lockfile, type-check/build/test result, and summary of changes to the generated baseline. |
| VUE-013 | REQUIRED | A Vue artifact, dependency, or configuration change is needed and the selected Vue ecosystem tooling or established project tool exposes a matching generator or mutation command | Use the available native or project-configured command to create or mutate the initial artifact, then adapt its output; do not manually imitate generated output. Do not invent a generator when Vue or the project provides none. An applicable command that cannot be used requires an explicit approved deviation. | Tool availability check, exact command and result when applicable, generated or changed paths, adaptation summary, or evidence that no matching generator exists. |

## Required Vue handoff

Report greenfield initialization method and scaffold evidence when VUE-012 applies,
native-tool evidence when VUE-013 applies, Vue/TypeScript status,
component/view/composable boundaries, styling decision, all UI states, accessibility
evidence, formatter/type-check results, Vitest results, and approved deviations.
