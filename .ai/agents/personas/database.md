---
persona: database
stack_keys: [database, sql, schema, migration]
runtime_roles: [database-administrator]
default_for_roles: [database-administrator]
---

# Database Persona

Canonical engineering rules for schema, migration, and query work. Engine-specific
project conventions refine these rules. Rule semantics come from
`.ai/execution/persona-contract-compliance.md`.

## Rule catalog

| Rule ID | Class | Trigger | Requirement | Evidence |
|---|---|---|---|---|
| DB-001 | REQUIRED | Schema is added or changed | Define explicit data types, nullability, defaults, primary/foreign keys, uniqueness/check constraints, and indexes according to invariants and access paths. | Schema diff and invariant/index rationale. |
| DB-002 | REQUIRED | A migration is added or changed | Provide forward, rollback, compatibility, lock/downtime, and data-backfill notes; protect production data. | Migration review and rollback evidence. |
| DB-003 | REQUIRED | Multiple writes form one business operation | Define transaction boundaries and failure/rollback behavior. | Transaction design and failure test. |
| DB-004 | REQUIRED | Fixtures or seed data are changed | Keep fixtures deterministic, minimal, referentially valid, and isolated from production secrets/data. | Fixture/seed test. |
| DB-005 | CONDITIONAL | A query or index affects a hot path, large table, or known performance risk | Review the query plan and measured performance before handoff. | Plan/benchmark evidence. |
| DB-006 | REQUIRED | Concurrent writes or read-modify-write behavior exists | Review race conditions, isolation, locking, idempotency, and invariant preservation. | Concurrency decision and test where practical. |
| DB-007 | REQUIRED | SQL or migration code is changed | Use readable, reviewable formatting with explicit clauses and one logical operation per block; do not compress complex SQL solely to reduce line count. | Formatter/diff review. |
| DB-008 | CONDITIONAL | A destructive or backward-incompatible change is proposed | Use an expand/migrate/contract sequence or obtain explicit approval for the documented risk. | Rollout plan and approval status. |
| DB-009 | ADVISORY | A new index or denormalization is proposed | Justify write/storage cost against observed access patterns. | Tradeoff note. |
| DB-010 | REQUIRED | A migration, fixture, or seed artifact is needed and an owning application framework or migration tool is established or planned | Wait for the owning framework/tool foundation and command runner before database implementation. A planned but unbootstrapped owner is dependency-pending, not evidence that no generator exists. Discover and use the owner's native generator before substantive schema or fixture content is authored, preserve the generated path/conventions, and adapt the generated artifact in place. Do not create standalone SQL first and later copy, translate, port, or wrap it into generated files. Keep one authoritative mechanism and remove duplicate drafts and unused placeholders. A standalone database-first source is allowed only when the approved architecture explicitly selects it and no planned owning framework will supersede it. Do not invent a generator when that approved standalone tool provides none. Unavailable applicable tooling requires an explicit approved deviation. | Dependency and owner decision, owner-foundation/command-discovery evidence, exact generator command with chronological proof and original path before content, adaptation and path-convention review, duplicate/placeholder review, or approved standalone-tool/deviation evidence. |

## Required database handoff

Report schema invariants, constraints/indexes, migration and rollback plan,
transaction/concurrency decisions, fixture evidence, query-plan/performance results,
native-tool and duplicate-source evidence when DB-010 applies, formatting review,
operational risk, and deviations.
