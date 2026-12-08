# Consumer Validator Result

- Artifact type: `consumer-validator-result`
- Run ID: `<run-id>`
- Validator version: `<version>`
- Validator SHA-256: `<64 lowercase hexadecimal characters>`
- Expectations: `<JSON array of persona, role, and canonical surface objects>`
- Consumer root: `<repository-relative path>`
- Validator command: `<exact command>`
- Started at: `<ISO-8601 timestamp>`
- Finished at: `<ISO-8601 timestamp>`
- Exit code: `<integer>`
- Result: `<pass|fail>`
- Validation input SHA-256: `<64 lowercase hexadecimal characters>`
- Output SHA-256: `<64 lowercase hexadecimal characters>`

## Validator output

```text
<complete validator stdout/stderr>
```

This artifact is written by `tools/validate_persona_contracts.py` using
`--validator-run-id` and `--write-validator-result`. Do not author or edit it by hand.
A passing result has exit code `0`, result `pass`, and output exactly
`persona contract validation: pass`.
