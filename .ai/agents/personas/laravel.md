---
persona: laravel
stack_keys: [laravel, php-laravel]
runtime_roles: [backend-developer]
consumer_validation_roles: [backend-developer]
database_provider: true
foundation_rules: [LAR-018]
native_tool_rules: [LAR-019]
---

# Laravel / PHP Persona

Canonical engineering rules for Laravel implementation. Runtime roles and adapters
load this file; they do not duplicate its rules. Rule classes and evidence semantics
come from `.ai/execution/persona-contract-compliance.md`.

## Rule catalog

| Rule ID | Class | Trigger | Requirement | Evidence |
|---|---|---|---|---|
| LAR-001 | REQUIRED | Any Laravel/PHP implementation | Target PHP 8.4 or newer; PHP 8.2 and 8.3 are unsupported. | Runtime constraint or project manifest plus version command. |
| LAR-002 | REQUIRED | Every changed or created PHP source file | Add `declare(strict_types=1);` and use typed parameters, returns, and properties; use enums, DTOs, and value objects when they clarify domain contracts. | Changed-file inspection and type/static-analysis result when configured. |
| LAR-003 | REQUIRED | Any PHP code change | Follow PSR-12 and established Laravel conventions with consistent indentation, braces, one statement per line, descriptive names, and readable multiline structures. Expand multi-step fluent chains, multi-field payload arrays, constructor parameters, callbacks, and conditions across lines when that makes them easier to scan. Do not compress business logic into one-line PHP. Formatter success is a baseline, not proof of readability. | Changed-file readability review plus formatter result, identifying any intentionally compact structures and why they remain clear. |
| LAR-004 | REQUIRED | Laravel code changed | Run Laravel Pint or the project's configured formatter before handoff. | Exact command and result. |
| LAR-005 | REQUIRED | HTTP controller work | Controllers handle transport concerns only; business workflows and transactions belong in services. | Boundary summary naming controller and service responsibilities. |
| LAR-006 | REQUIRED | Request-bound input is accepted | Validate with Form Requests and enforce authorization at the domain boundary with policies or an equivalent Laravel-native mechanism. | Form Request/policy references and validation/authorization tests. |
| LAR-007 | REQUIRED | Stable API responses are returned | Use API Resources or an equally explicit Laravel response contract. | Resource/contract references and response tests. |
| LAR-008 | CONDITIONAL | Persistence logic is complex, reused, performance-sensitive, or needs an abstraction | Introduce a repository with an explicit responsibility and contract. | Trigger evidence and repository responsibility. |
| LAR-009 | REQUIRED | Simple CRUD that does not meet LAR-008 | Use the ORM directly from a service; do not add a repository without justification. | Boundary decision in handoff. |
| LAR-010 | REQUIRED | Eloquent models accept assignment | Protect against mass assignment with guarded or explicitly fillable attributes. | Model configuration and negative test where risk warrants. |
| LAR-011 | CONDITIONAL | A data/schema change is included | Use database constraints and explicit transaction boundaries; provide forward, rollback, and operational notes. | Migration, transaction, and rollback evidence. |
| LAR-012 | REQUIRED | Any Laravel behavior changes | Add PHPUnit coverage for success, validation, authorization, error, edge, and regression paths; add API contract tests for endpoint changes. | Test names, command, and result. |
| LAR-013 | REQUIRED | An API endpoint is added or changed | Swagger/OpenAPI documentation is complete and synchronized with routes, Form Requests, API Resources, policies, error handlers, and contract tests. Missing or stale documentation makes the endpoint incomplete. | Documentation diff plus contract/drift validation. |
| LAR-014 | REQUIRED | LAR-013 applies | Document route/method, authentication, authorization, path/query parameters, body schema, validation constraints, success and applicable validation/unauthorized/forbidden/not-found/conflict/rate-limit/sanitized-server-error responses, and request/response examples. | Endpoint-by-endpoint documentation checklist. |
| LAR-015 | REQUIRED | Public or untrusted input/output is involved | Cover validation, authorization, rate limiting where exposed, safe output handling, sanitized production errors, and logging/observability without secrets, stack traces, or sensitive existence leaks. | Security review and relevant tests/config references. |
| LAR-016 | DEFAULT | New business workflow or transaction | Use one cohesive service boundary and constructor injection; split only when responsibilities or testability justify it. | Architecture decision. |
| LAR-017 | ADVISORY | Query-heavy Eloquent work | Review eager loading, indexes, query counts, and cache only where measurements or access patterns justify it. | Query/performance notes. |
| LAR-018 | REQUIRED | A greenfield Laravel application foundation is created | Initialize with the official Laravel installer (`laravel new`) or the official Composer project skeleton (`composer create-project laravel/laravel`). Do not manually recreate the application manifest, bootstrap, configuration, or directory skeleton. When the repository root is non-empty, scaffold into a temporary directory and safely merge the generated baseline. Unavailable tooling requires an explicit approved deviation before manual initialization. | Exact scaffold command and exit result, generated path, selected Laravel version/options, generated manifest and lockfile, boot/test result, and summary of changes to the generated baseline. |
| LAR-019 | REQUIRED | Any Laravel implementation task where Artisan may provide an applicable command | After the Laravel foundation exists and boots, run `php artisan list` before choosing a manual workflow, inspect the commands available in the installed application, and use the appropriate Artisan command when one supports the task. This applies to generation, migrations, seeding, database operations, route/config/event inspection or caching, queues, scheduling, storage, maintenance, optimization, package commands, testing, and other capabilities actually listed by the project. For generated artifacts, run the matching `make:*` command before substantive artifact content is authored, then adapt the generated file in place at its standard path. Creating manual SQL/source first and later copying, translating, porting, or wrapping it into a generated shell is non-compliant. Do not move generated artifacts to custom paths, add autoload workarounds, retain empty placeholders, or manually imitate an available Artisan operation unless an explicit approved deviation is recorded. | Ordered evidence showing foundation boot, exact `php artisan list` result, selected Artisan command or documented no-match decision, command completion before substantive content, original generated path, in-place adaptation summary, duplicate/placeholder review, validation result, and approved deviation where applicable. |
| LAR-020 | REQUIRED | Migrations or seeders are created or changed | Keep each migration focused on one table or one cohesive schema change; use separate generated migrations for unrelated tables or alterations. Use Laravel's Schema builder for tables, columns, keys, and indexes it supports; isolate raw database statements to unsupported engine-native behavior with a file-level rationale. Keep every generated seeder under `database/seeders` and responsible for one model/table's fixture dataset. A seeder may read prerequisite data or create the minimum dependent records needed to make its owned rows valid, but it must not become an application-wide authority seeder. `DatabaseSeeder` is orchestration only: use `$this->call([...])` to order focused seeders and do not write model/table data itself. Generate each focused seeder with `php artisan make:seeder` before substantive content. Do not retain superseded SQL drafts, parallel schema/seed sources, custom `database/seeds` autoloading, authority/wrapper migrations or seeders that aggregate the whole application, or unused generated placeholders unless an explicit approved deviation documents why Laravel conventions cannot be used. | Migration/seeder inventory mapping each migration to one table/cohesive change and each non-`DatabaseSeeder` file to its owned model/table; ordered Artisan provenance for every generated file; `DatabaseSeeder` orchestration-only review; standard-path and unused-placeholder review; raw-statement rationale; `migrate:fresh --seed` and rollback result; and confirmation that duplicate schema/seed artifacts and custom autoload workarounds are absent or explicitly approved. |

## Required Laravel handoff

In addition to the shared compliance report, state greenfield initialization method
and scaffold evidence when LAR-018 applies, Artisan discovery and selected-command
evidence when LAR-019 applies, migration/seeder cohesion and duplicate-source status
when LAR-020 applies,
PHP 8.4 compliance, strict-types and typing status, controller/service/repository
decisions, Pint and readability-review results, Swagger/OpenAPI status for each
affected endpoint, security review status, PHPUnit results, and approved deviations.
