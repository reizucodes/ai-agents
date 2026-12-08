# Database Toolchain Readiness

- Run ID: `<run-id>`
- Database surface: `<surface-id>`
- Owning backend surface: `<surface-id|none>`
- Owning persona: `<persona-path|none>`
- Provider metadata: `<database_provider, foundation_rules, native_tool_rules>`
- Architecture mode: `<framework-owned|standalone>`
- Application state: `<greenfield|existing|standalone>`
- Provider state: `<DB_PROVIDER_PENDING|DB_TOOL_SELECTION_PENDING|DB_TOOLCHAIN_READY|DB_STANDALONE_APPROVED|DB_TOOLCHAIN_BLOCKED>`
- Foundation evidence: `<scaffold/manifest/boot command and result|not-applicable>`
- Foundation ready at: `<ISO-8601 timestamp|not-applicable>`
- Command runner: `<native runner|not-applicable>`
- Native command discovery evidence: `<command and result|not-applicable>`
- Tool discovery at: `<ISO-8601 timestamp|not-applicable>`
- Migration mechanism: `<native mechanism|not-supported|not-applicable>`
- Migration generator/mutation command: `<command|not-supported|not-applicable>`
- Seed command: `<command|not-supported|not-applicable>`
- Standard migration paths: `<paths|not-applicable>`
- Standard seed paths: `<paths|not-supported|not-applicable>`
- Existing database artifacts at readiness: `<paths|none>`
- Readiness issued at: `<ISO-8601 timestamp>`
- First new database artifact at: `<ISO-8601 timestamp|pending|not-applicable>`
- First database test at: `<ISO-8601 timestamp|pending|not-applicable>`
- Standalone approval reference: `<approval artifact/reference|not-applicable>`
- Deviations: `<approved references|none>`

Chronology must be: foundation ready <= native tool discovery <= readiness issued <=
first new database artifact <= first database test. Record timestamps as each event
occurs; do not backfill readiness after an artifact or test has already been created.

Every list value is a single literal only: no parenthetical state, explanation, or
other trailing prose. Timestamps are raw ISO-8601 values. Put explanation in the
named evidence fields, not beside machine-read fields.
