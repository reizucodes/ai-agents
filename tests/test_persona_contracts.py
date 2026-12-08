from __future__ import annotations

import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from validate_persona_contracts import (  # noqa: E402
    ConsumerExpectation,
    REQUIRED_CATEGORIES,
    consumer_validation_input_digest,
    detect_consumer_expectations,
    duplicate_rule_ids,
    iso_now,
    load_personas,
    main as validator_main,
    normalize_surface,
    reconcile_expectations,
    resolve_persona,
    validate_adapter_boundaries,
    validate_acknowledgement,
    validate_cases,
    validate_compliance_report,
    validate_consumer_reports,
    validate_consumer_source_contracts,
    validate_database_toolchain_readiness,
    validate_implementation_gates,
    validate_consumer_workflow,
    validate_packet,
    validate_personas,
    validate_runtime_inheritance,
    validate_shared_ownership,
    validate_size_routing_contracts,
    write_consumer_validator_result,
)


class PersonaContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.personas = load_personas(ROOT)
        cls.by_name = {persona.name: persona for persona in cls.personas}

    def test_cli_rejects_invalid_consumer_roots_before_writing(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            missing = Path(directory) / "missing"
            regular_file = Path(directory) / "file"
            regular_file.write_text("original", encoding="utf-8")
            for root in (missing, regular_file):
                with self.subTest(root=root):
                    result = subprocess.run(
                        [sys.executable, "tools/validate_persona_contracts.py",
                         "--consumer-root", str(root), "--validator-run-id", "run",
                         "--write-validator-result", "artifacts/compliance/run/result.md"],
                        cwd=ROOT, capture_output=True, text=True,
                    )
                    self.assertEqual(2, result.returncode)
                    self.assertIn(f"--consumer-root must be an existing directory: {root}", result.stderr)
            self.assertFalse(missing.exists())
            self.assertEqual("original", regular_file.read_text(encoding="utf-8"))

    def test_surface_normalization_and_plan_reconciliation(self) -> None:
        discovered = [ConsumerExpectation("fastapi", "backend-developer", "api"), ConsumerExpectation("react", "frontend-developer", "client")]
        planned = [ConsumerExpectation("fastapi", "backend-developer", "api/"), ConsumerExpectation("react", "frontend-developer", "client/"), ConsumerExpectation("database", "database-administrator", "data/")]
        reconciled, errors = reconcile_expectations(discovered, planned)
        self.assertEqual([], errors)
        self.assertIn(ConsumerExpectation("database", "database-administrator", "data"), reconciled)
        self.assertTrue(reconcile_expectations(discovered, planned[:1])[1])
        self.assertTrue(reconcile_expectations(discovered, planned + [planned[0]])[1])
        for value in ("../outside", "/absolute", "api/../../outside", ""):
            with self.assertRaises(ValueError):
                normalize_surface(value)

    def test_digest_tracks_source_and_plan_but_not_runtime_sqlite(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            plan = root / "artifacts/compliance/run/persona-plan.json"
            plan.parent.mkdir(parents=True)
            plan.write_text("[]", encoding="utf-8")
            source = root / "app.py"
            source.write_text("original", encoding="utf-8")
            before = consumer_validation_input_digest(root)
            (root / "runtime.sqlite").write_text("mutable", encoding="utf-8")
            self.assertEqual(before, consumer_validation_input_digest(root))
            source.write_text("changed", encoding="utf-8")
            self.assertNotEqual(before, consumer_validation_input_digest(root))
            before = consumer_validation_input_digest(root)
            plan.write_text('[{"persona":"python"}]', encoding="utf-8")
            self.assertNotEqual(before, consumer_validation_input_digest(root))

    def write_replay_fixture(self, root: Path, run_id: str) -> tuple[Path, Path, str]:
        """Write synthetic persona evidence with Test08-style surface aliases."""
        plan_directory = root / "artifacts/compliance" / run_id
        plan_directory.mkdir(parents=True)
        readiness = self.write_database_readiness(
            root, surface="backend/", run_id=run_id, database_surface="backend/database/",
        ).relative_to(root).as_posix()
        expectations = [
            ("laravel", "backend-developer", "backend/"),
            ("vue", "frontend-developer", "frontend/"),
            ("database", "database-administrator", "backend/database/"),
        ]
        plan = plan_directory / "persona-plan.json"
        plan.write_text(json.dumps([
            {"persona": persona, "role": role, "surface": surface}
            for persona, role, surface in expectations
        ]), encoding="utf-8")
        gate_rows = []
        for persona, role, surface in expectations:
            report = plan_directory / f"{role}-persona-compliance.md"
            database_path = readiness if persona == "database" else "not-applicable"
            report_fields = [
                f"- Run ID: `{run_id}`",
                f"- Packet ID: `{persona}-packet`",
                f"- Stack/work surface: `{surface.rstrip('/')}`",
                f"- Runtime role: `{role}`",
                f"- Persona loaded: `.ai/agents/personas/{persona}.md`",
                "- Gate state: PERSONA_EVIDENCED",
                "- Acknowledgement invocation: read-only fixture",
                "- Parent validation: fixture checkpoint",
                "- Deviations: none",
                "- Gate result: pass",
                "- Blocking rule IDs: none",
            ]
            if persona == "database":
                report_fields.extend((
                    f"- Database readiness path: `{readiness}`",
                    "- Database readiness state: `DB_TOOLCHAIN_READY`",
                ))
            report_fields.extend(f"- {category}: synthetic source fixture" for category in sorted(REQUIRED_CATEGORIES))
            report_fields.extend((
                "| Rule ID | Class | Trigger applies | Status | Evidence |",
                "|---|---|---|---|---|",
            ))
            report_fields.extend(
                f"| {rule.rule_id} | {rule.classification} | yes | pass | synthetic source fixture |"
                for rule in self.by_name[persona].rules
            )
            report.write_text("\n".join(report_fields) + "\n", encoding="utf-8")
            report_reference = report.relative_to(root).as_posix()
            gate_rows.append(f"| {persona}-packet | {role} | {surface} | {report_reference} | {database_path} | pass |")
        run_report = root / "artifacts/docs" / f"{run_id}-run-report.md"
        run_report.parent.mkdir(parents=True, exist_ok=True)
        run_report.write_text(f"- Run ID: {run_id}\n- Code changing: true\n- Classification: small\n", encoding="utf-8")
        gate = root / "artifacts/reviews" / f"{run_id}-implementation-gate.md"
        gate.parent.mkdir(parents=True, exist_ok=True)
        return plan, gate, "\n".join(gate_rows)

    def test_fresh_consumer_gate_replay(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory).resolve()
            root = workspace / "consumer"
            root.mkdir()
            for relative in (".ai", ".claude", ".codex", ".opencode"):
                shutil.copytree(ROOT / relative, root / relative, ignore=shutil.ignore_patterns(".framework-root"))
            for relative in (
                "AGENTS.md", "INDEX.md", "CLAUDE.md", "opencode.json",
                "tools/validate_persona_contracts.py", "tests/fixtures/persona_compliance_cases.json",
            ):
                target = root / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ROOT / relative, target)
            self.assertFalse((root / ".ai/.framework-root").exists())
            (root / "frontend").mkdir()
            migrations = root / "backend/database/migrations"
            migrations.mkdir(parents=True)
            laravel_manifest = root / "backend/composer.json"
            laravel_manifest.write_text('{"require":{"laravel/framework":"*"}}', encoding="utf-8")
            (root / "frontend/package.json").write_text('{"dependencies":{"vue":"*"}}', encoding="utf-8")
            migration = migrations / "001_create_rentals.php"
            migration.write_text("<?php\nSchema::create('rentals', fn () => null);\n", encoding="utf-8")

            def run(*arguments: str, trusted: bool = True) -> subprocess.CompletedProcess[str]:
                framework = ROOT if trusted else root
                return subprocess.run(
                    [sys.executable, str(framework / "tools/validate_persona_contracts.py"),
                     "--root", str(framework), "--consumer-root", str(root), *arguments],
                    cwd=root, capture_output=True, text=True, timeout=20,
                )

            def scope(run_id: str, plan: Path) -> tuple[str, ...]:
                return ("--validator-run-id", run_id, "--plan", plan.relative_to(root).as_posix())

            def produce(run_id: str, plan: Path, result: Path) -> subprocess.CompletedProcess[str]:
                return run(*scope(run_id, plan), "--run-scoped", "--write-validator-result",
                           str(result), trusted=False)

            def write_gate(run_id: str, plan: Path, gate: Path, rows: str, result: Path) -> None:
                gate.write_text(
                    f"- Run ID: `{run_id}`\n- Gate: `Implementation Gate`\n"
                    f"- Decision: `PASS`\n- Decision timestamp: `{iso_now()}`\n"
                    f"- Persona plan: `{plan.relative_to(root).as_posix()}`\n"
                    f"- Consumer validator artifact: `{result.relative_to(root).as_posix()}`\n\n"
                    "| Packet ID | Runtime role | Stack/work surface | Compliance report | Database readiness | Validator result |\n"
                    "|---|---|---|---|---|---|\n" + rows + "\n",
                    encoding="utf-8",
                )

            old_plan, old_gate, old_rows = self.write_replay_fixture(root, "test08-prior")
            old_result = old_plan.with_name("validator-result-001.md")
            first = produce("test08-prior", old_plan, old_result)
            self.assertEqual(0, first.returncode, first.stdout + first.stderr)
            write_gate("test08-prior", old_plan, old_gate, old_rows, old_result)
            # Leave stale evidence in place as both an active prior run and archived history.
            old_plan.write_text("[]\n", encoding="utf-8")
            history = root / "artifacts/history/test08-prior"
            history.mkdir(parents=True)
            shutil.copy2(old_gate, history / old_gate.name)

            run_id = "test08-replay"
            plan, gate, rows = self.write_replay_fixture(root, run_id)
            result = plan.with_name("validator-result-001.md")
            args = scope(run_id, plan) + ("--verify-gate", gate.relative_to(root).as_posix())
            self.assertNotEqual(0, run(*args).returncode)
            write_gate(run_id, plan, gate, rows, result)
            self.assertIn("candidate validator result missing", run(*args).stdout)
            gate.unlink()
            current = produce(run_id, plan, result)
            self.assertEqual(0, current.returncode, current.stdout + current.stderr)
            self.assertNotEqual(0, produce(run_id, plan, result).returncode)
            write_gate(run_id, plan, gate, rows, old_result)
            self.assertNotEqual(0, run(*args).returncode)
            write_gate(run_id, plan, gate, rows, result)

            before_replay = {path: path.read_bytes() for path in root.rglob("*") if path.is_file()}
            original_modes = {}
            if os.name == "posix" and os.geteuid() != 0:
                original_modes = {path: path.stat().st_mode & 0o777 for path in [root, *root.rglob("*")]}
            try:
                for path, mode in original_modes.items():
                    path.chmod(mode & ~0o222)
                if original_modes:
                    with self.assertRaises(PermissionError):
                        (root / "write-probe").touch()
                    with self.assertRaises(PermissionError):
                        migration.open("ab").close()
                replay = run(*args)
            finally:
                for path, mode in original_modes.items():
                    path.chmod(mode)
            self.assertEqual(0, replay.returncode, replay.stdout + replay.stderr)
            self.assertEqual(before_replay, {path: path.read_bytes() for path in root.rglob("*") if path.is_file()})
            receipt = json.loads(replay.stdout)
            for artifact, label in ((gate, "gate"), (result, "result")):
                self.assertEqual(artifact.relative_to(root).as_posix(), receipt[f"{label}_path"])
                self.assertEqual(hashlib.sha256(artifact.read_bytes()).hexdigest(), receipt[f"{label}_sha256"])
            qa_receipt = workspace / "qa-receipt.json"
            qa_receipt.write_text(replay.stdout, encoding="utf-8")
            qa_args = args + ("--qa-receipt", str(qa_receipt))
            for suffix in (".sqlite", ".sqlite-wal", ".sqlite-shm", ".sqlite-journal"):
                (root / f"backend/database/runtime{suffix}").write_text("working data", encoding="utf-8")
            self.assertEqual(replay.stdout, run(*qa_args).stdout)

            report = plan.with_name("backend-developer-persona-compliance.md")
            run_report = root / "artifacts/docs" / f"{run_id}-run-report.md"
            for source in (migration, laravel_manifest, plan, report, run_report, gate, result):
                with self.subTest(stale_input=source.name):
                    original = source.read_bytes()
                    source.write_bytes(original + b"\n")
                    rejected = run(*qa_args)
                    self.assertEqual(1, rejected.returncode, rejected.stdout + rejected.stderr)
                    expected_error = (
                        "consumer_qa_receipt_mismatch" if source in (gate, result)
                        else "consumer_validator_artifact_input_digest_invalid"
                    )
                    self.assertIn(expected_error, rejected.stdout)
                    source.write_bytes(original)

            original_plan = plan.read_bytes()
            planned = json.loads(original_plan)
            for invalid_plan, error_code in (
                (planned[1:], "consumer_plan_missing_discovered"),
                (planned + [planned[0]], "consumer_plan_duplicate_or_conflicting"),
                (planned + [{**planned[0], "persona": "fastapi"}], "consumer_plan_duplicate_or_conflicting"),
                (planned + [{**planned[0], "surface": "../outside"}], "invalid surface"),
            ):
                plan.write_text(json.dumps(invalid_plan), encoding="utf-8")
                invalid = run(*args)
                self.assertEqual(1, invalid.returncode)
                self.assertIn(error_code, invalid.stdout)
            plan.write_bytes(original_plan)

            missing_report = plan.with_name("database-administrator-persona-compliance.md")
            duplicate_report = missing_report.with_name("duplicate-persona-compliance.md")
            shutil.copy2(missing_report, duplicate_report)
            self.assertIn("consumer_compliance_report_ambiguous:database:", run(*args).stdout)
            duplicate_report.unlink()
            missing_report.rename(missing_report.with_suffix(".bak"))
            self.assertIn("consumer_compliance_report_missing:database:", run(*args).stdout)
            missing_report.with_suffix(".bak").rename(missing_report)

            outside_result = workspace / "outside.md"
            result.rename(outside_result)
            result.symlink_to(outside_result)
            self.assertIn("unsafe evidence path", run(*args).stdout)
            result.unlink()
            outside_result.rename(result)

            original_migration = migration.read_bytes()

            def change_candidate(*workflow_args: object) -> list[str]:
                migration.write_bytes(original_migration + b"\n")
                return []

            output = io.StringIO()
            argv = ["validate_persona_contracts.py", "--root", str(ROOT), "--consumer-root", str(root), *args]
            with patch.object(sys, "argv", argv), patch(
                "validate_persona_contracts.validate_consumer_workflow", side_effect=change_candidate,
            ), redirect_stdout(output):
                self.assertEqual(1, validator_main())
            self.assertIn("consumer_candidate_inputs_changed_during_validation", output.getvalue())
            migration.write_bytes(original_migration)

            migration.write_text("<?php\n" + "Schema::create('rentals', fn () => null);\n" * 4, encoding="utf-8")
            blocked = run(*args)
            self.assertEqual(1, blocked.returncode)
            self.assertIn("laravel_migration_overloaded", blocked.stdout)
            self.assertIn("implementation_gate_consumer_validator_failed", blocked.stdout)

            failing_result = plan.with_name("validator-result-002.md")
            invalid_production = produce(run_id, plan, failing_result)
            self.assertEqual(1, invalid_production.returncode)
            self.assertIn("- Exit code: `1`", failing_result.read_text(encoding="utf-8"))
            self.assertIn("- Exit code: `0`", result.read_text(encoding="utf-8"))

    def test_all_personas_have_valid_rule_catalogs(self) -> None:
        self.assertEqual([], validate_personas(ROOT, self.personas))
        self.assertTrue(
            {"laravel", "vue", "react", "fastapi", "node-express", "python", "database", "devops"}
            <= set(self.by_name)
        )

    def test_backend_database_providers_are_self_describing(self) -> None:
        expected = {
            "laravel": (("LAR-018",), ("LAR-019",)),
            "fastapi": (("FAPI-016",), ("FAPI-017",)),
            "node-express": (("NODE-012",), ("NODE-013",)),
            "python": ((), ("PY-009",)),
        }
        for persona_name, (foundation, native) in expected.items():
            with self.subTest(persona=persona_name):
                persona = self.by_name[persona_name]
                self.assertTrue(persona.database_provider)
                self.assertEqual(foundation, persona.foundation_rules)
                self.assertEqual(native, persona.native_tool_rules)

        for persona_name in {"vue", "react", "database", "devops"}:
            self.assertFalse(self.by_name[persona_name].database_provider)

    def write_database_readiness(
        self,
        root: Path,
        persona_name: str = "laravel",
        surface: str = "backend",
        state: str = "DB_TOOLCHAIN_READY",
        migration_command: str = "native migration generator",
        artifact_at: str = "2026-08-05T10:03:00+08:00",
        test_at: str = "2026-08-05T10:04:00+08:00",
        run_id: str = "run-1",
        database_surface: str = "database",
    ) -> Path:
        persona = self.by_name[persona_name]
        directory = root / "artifacts/compliance" / run_id
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / "database-database-toolchain-readiness.md"
        metadata = ", ".join(
            ("database_provider=true", *persona.foundation_rules, *persona.native_tool_rules)
        )
        path.write_text(
            "# Database Toolchain Readiness\n\n"
            f"- Run ID: `{run_id}`\n"
            f"- Database surface: `{database_surface}`\n"
            f"- Owning backend surface: `{surface}`\n"
            f"- Owning persona: `.ai/agents/personas/{persona_name}.md`\n"
            f"- Provider metadata: `{metadata}`\n"
            "- Architecture mode: `framework-owned`\n"
            "- Application state: `greenfield`\n"
            f"- Provider state: `{state}`\n"
            "- Foundation evidence: `scaffold and boot passed`\n"
            "- Foundation ready at: `2026-08-05T10:00:00+08:00`\n"
            "- Command runner: `native runner`\n"
            "- Native command discovery evidence: `native command list passed`\n"
            "- Tool discovery at: `2026-08-05T10:01:00+08:00`\n"
            "- Migration mechanism: `native migrations`\n"
            f"- Migration generator/mutation command: `{migration_command}`\n"
            "- Seed command: `native seed command`\n"
            "- Standard migration paths: `database migrations path`\n"
            "- Standard seed paths: `database seed path`\n"
            "- Existing database artifacts at readiness: `none`\n"
            "- Readiness issued at: `2026-08-05T10:02:00+08:00`\n"
            f"- First new database artifact at: `{artifact_at}`\n"
            f"- First database test at: `{test_at}`\n"
            "- Standalone approval reference: `not-applicable`\n"
            "- Deviations: `none`\n",
            encoding="utf-8",
        )
        return path

    def test_database_readiness_allows_framework_providers_after_native_discovery(self) -> None:
        for persona_name in ("laravel", "fastapi", "node-express"):
            with self.subTest(persona=persona_name), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                self.write_database_readiness(root, persona_name=persona_name)
                errors = validate_database_toolchain_readiness(
                    root,
                    self.personas,
                    [ConsumerExpectation(persona_name, "backend-developer", "backend")],
                )
                self.assertEqual([], errors)

    def test_database_readiness_blocks_pending_provider_and_tool_selection(self) -> None:
        for state in ("DB_PROVIDER_PENDING", "DB_TOOL_SELECTION_PENDING"):
            with self.subTest(state=state), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                self.write_database_readiness(root, state=state)
                errors = validate_database_toolchain_readiness(
                    root,
                    self.personas,
                    [ConsumerExpectation("laravel", "backend-developer", "backend")],
                )
                self.assertTrue(any(f"database_readiness_not_ready:" in error for error in errors))

    def test_database_readiness_rejects_prose_in_machine_fields(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = self.write_database_readiness(root)
            text = path.read_text(encoding="utf-8").replace(
                "`2026-08-05T10:00:00+08:00`",
                "`2026-08-05T10:00:00+08:00` (backend boot completed)",
            )
            path.write_text(text, encoding="utf-8")
            errors = validate_database_toolchain_readiness(
                root,
                self.personas,
                [ConsumerExpectation("laravel", "backend-developer", "backend")],
            )
            self.assertIn(
                "database_readiness_literal_invalid:artifacts/compliance/run-1/database-database-toolchain-readiness.md:Foundation ready at",
                errors,
            )

    def test_database_readiness_rejects_missing_native_migration_selection(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.write_database_readiness(
                root, persona_name="fastapi", migration_command="not-supported"
            )
            errors = validate_database_toolchain_readiness(
                root,
                self.personas,
                [ConsumerExpectation("fastapi", "backend-developer", "backend")],
            )
            self.assertTrue(any("Migration generator/mutation command" in error for error in errors))

    def test_database_implementation_report_requires_readiness_handoff(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            reports = root / "artifacts/compliance/run-1"
            reports.mkdir(parents=True)
            (reports / "database-administrator-persona-compliance.md").write_text(
                "- Runtime role: `database-administrator`\n",
                encoding="utf-8",
            )
            errors = validate_database_toolchain_readiness(
                root,
                self.personas,
                [ConsumerExpectation("laravel", "backend-developer", "backend")],
            )
            self.assertIn("database_toolchain_readiness_missing", errors)

    def test_database_readiness_rejects_missing_report_reference_and_test_before_artifact(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.write_database_readiness(
                root,
                artifact_at="2026-08-05T10:05:00+08:00",
                test_at="2026-08-05T10:04:00+08:00",
            )
            report = root / "artifacts/compliance/run-1/database-administrator-persona-compliance.md"
            report.write_text("- Runtime role: `database-administrator`\n", encoding="utf-8")
            errors = validate_database_toolchain_readiness(
                root,
                self.personas,
                [
                    ConsumerExpectation("laravel", "backend-developer", "backend"),
                    ConsumerExpectation("fastapi", "backend-developer", "api"),
                ],
            )
            self.assertTrue(
                any("database_readiness_reference_missing_or_invalid" in error for error in errors)
            )
            self.assertTrue(any("database_readiness_chronology_invalid" in error for error in errors))

    def test_database_readiness_allows_explicit_standalone_architecture(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            directory_path = root / "artifacts/compliance/run-1"
            directory_path.mkdir(parents=True)
            (directory_path / "database-database-toolchain-readiness.md").write_text(
                "- Run ID: `run-1`\n"
                "- Database surface: `database`\n"
                "- Owning backend surface: `none`\n"
                "- Owning persona: `none`\n"
                "- Provider metadata: `not-applicable`\n"
                "- Architecture mode: `standalone`\n"
                "- Application state: `standalone`\n"
                "- Provider state: `DB_STANDALONE_APPROVED`\n"
                "- Foundation ready at: `not-applicable`\n"
                "- Tool discovery at: `not-applicable`\n"
                "- Readiness issued at: `2026-08-05T10:00:00+08:00`\n"
                "- First new database artifact at: `pending`\n"
                "- First database test at: `pending`\n"
                "- Standalone approval reference: `artifacts/approvals/run-1.md`\n",
                encoding="utf-8",
            )
            self.assertEqual(
                [], validate_database_toolchain_readiness(root, self.personas, [])
            )

    def test_database_readiness_is_not_required_for_planning_only_or_no_database_work(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "artifacts/specs").mkdir(parents=True)
            (root / "artifacts/specs/feature-spec.md").write_text("schema plan", encoding="utf-8")
            self.assertEqual(
                [],
                validate_database_toolchain_readiness(
                    root,
                    self.personas,
                    [ConsumerExpectation("laravel", "backend-developer", "backend")],
                ),
            )

    def test_passing_implementation_gate_requires_all_surfaces_and_clean_validation(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            reports = root / "artifacts/compliance/run-1"
            reviews = root / "artifacts/reviews"
            reports.mkdir(parents=True)
            reviews.mkdir(parents=True)
            backend = reports / "backend-developer-persona-compliance.md"
            frontend = reports / "frontend-developer-persona-compliance.md"
            database = reports / "database-administrator-persona-compliance.md"
            readiness = reports / "database-database-toolchain-readiness.md"
            backend.write_text(
                "- Run ID: `run-1`\n- Packet ID: `backend-packet`\n"
                "- Stack/work surface: `backend`\n- Runtime role: `backend-developer`\n",
                encoding="utf-8",
            )
            frontend.write_text(
                "- Run ID: `run-1`\n- Packet ID: `frontend-packet`\n"
                "- Stack/work surface: `frontend`\n- Runtime role: `frontend-developer`\n",
                encoding="utf-8",
            )
            readiness.write_text("# readiness\n", encoding="utf-8")
            database.write_text(
                "- Run ID: `run-1`\n- Packet ID: `database-packet`\n"
                "- Stack/work surface: `database`\n"
                "- Runtime role: `database-administrator`\n"
                "- Database readiness path: `artifacts/compliance/run-1/database-database-toolchain-readiness.md`\n"
                "- Database readiness state: `DB_TOOLCHAIN_READY`\n",
                encoding="utf-8",
            )
            plan = [{"persona": "laravel", "role": "backend-developer", "surface": "backend"}, {"persona": "vue", "role": "frontend-developer", "surface": "frontend"}]
            (reports / "persona-plan.json").write_text(json.dumps(plan), encoding="utf-8")
            validator_result = reports / "consumer-validator-result.md"
            write_consumer_validator_result(
                validator_result,
                "run-1",
                root,
                "python3 tools/validate_persona_contracts.py --consumer-root . --validator-run-id run-1 --write-validator-result artifacts/compliance/run-1/consumer-validator-result.md",
                "2026-08-31T00:00:00Z",
                "persona contract validation: pass",
                0,
                [ConsumerExpectation("laravel", "backend-developer", "backend"), ConsumerExpectation("vue", "frontend-developer", "frontend")],
            )
            gate = reviews / "implementation-gate.md"
            gate.write_text(
                "- Run ID: `run-1`\n- Gate: `Implementation Gate`\n"
                "- Decision: `PASS`\n- Decision timestamp: `2027-01-01T00:01:00Z`\n"
                "- Persona plan: `artifacts/compliance/run-1/persona-plan.json`\n"
                "- Consumer validator artifact: `artifacts/compliance/run-1/consumer-validator-result.md`\n\n"
                "| Packet ID | Runtime role | Stack/work surface | Compliance report | Database readiness | Validator result |\n"
                "|---|---|---|---|---|---|\n"
                "| backend-packet | backend-developer | backend | artifacts/compliance/run-1/backend-developer-persona-compliance.md | not-applicable | pass |\n",
                encoding="utf-8",
            )
            expectations = [
                ConsumerExpectation("laravel", "backend-developer", "backend"),
                ConsumerExpectation("vue", "frontend-developer", "frontend"),
            ]
            errors = validate_implementation_gates(root, expectations, ["source_error"])
            self.assertTrue(
                any("implementation_gate_report_membership_invalid" in error for error in errors)
            )
            self.assertIn(
                "implementation_gate_consumer_validator_failed:artifacts/reviews/implementation-gate.md",
                errors,
            )

            gate.write_text(
                gate.read_text(encoding="utf-8")
                + "| frontend-packet | frontend-developer | frontend | artifacts/compliance/run-1/frontend-developer-persona-compliance.md | not-applicable | pass |\n",
                encoding="utf-8",
            )
            self.assertTrue(
                any(
                    "database-administrator-persona-compliance.md" in error
                    for error in validate_implementation_gates(root, expectations, [])
                )
            )
            gate.write_text(
                gate.read_text(encoding="utf-8")
                + "| database-packet | database-administrator | database | artifacts/compliance/run-1/database-administrator-persona-compliance.md | artifacts/compliance/run-1/database-database-toolchain-readiness.md | pass |\n",
                encoding="utf-8",
            )
            self.assertEqual(
                [], validate_implementation_gates(root, expectations, [])
            )
            gate.write_text(
                gate.read_text(encoding="utf-8").replace(
                    "| backend-packet | backend-developer | backend |", "| backend-packet | backend-developer | backend/ |"
                ), encoding="utf-8"
            )
            self.assertEqual([], validate_implementation_gates(root, expectations, []))
            gate.write_text(
                gate.read_text(encoding="utf-8").replace("`PASS`", "**PASS**"),
                encoding="utf-8",
            )
            self.assertIn(
                "implementation_gate_decision_invalid:artifacts/reviews/implementation-gate.md",
                validate_implementation_gates(root, expectations, []),
            )

    def test_implementation_gate_rejects_missing_or_altered_validator_artifact(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            reports = root / "artifacts/compliance/run-1"
            reviews = root / "artifacts/reviews"
            reports.mkdir(parents=True)
            reviews.mkdir(parents=True)
            report = reports / "backend-persona-compliance.md"
            report.write_text(
                "- Run ID: `run-1`\n- Packet ID: `backend-packet`\n"
                "- Stack/work surface: `backend`\n- Runtime role: `backend-developer`\n",
                encoding="utf-8",
            )
            gate = reviews / "implementation-gate.md"
            gate.write_text(
                "- Run ID: `run-1`\n- Gate: `Implementation Gate`\n"
                "- Decision: `PASS`\n- Decision timestamp: `2027-01-01T00:01:00Z`\n"
                "- Persona plan: `artifacts/compliance/run-1/persona-plan.json`\n"
                "- Consumer validator artifact: `artifacts/compliance/run-1/consumer-validator-result.md`\n\n"
                "| Packet ID | Runtime role | Stack/work surface | Compliance report | Database readiness | Validator result |\n"
                "|---|---|---|---|---|---|\n"
                "| backend-packet | backend-developer | backend | artifacts/compliance/run-1/backend-persona-compliance.md | not-applicable | pass |\n",
                encoding="utf-8",
            )
            expectations = [
                ConsumerExpectation("laravel", "backend-developer", "backend")
            ]
            (reports / "persona-plan.json").write_text(json.dumps([{"persona": "laravel", "role": "backend-developer", "surface": "backend"}]), encoding="utf-8")
            errors = validate_implementation_gates(root, expectations, [])
            self.assertIn(
                "consumer_validator_artifact_missing:artifacts/compliance/run-1/consumer-validator-result.md",
                errors,
            )

            artifact = reports / "consumer-validator-result.md"
            write_consumer_validator_result(
                artifact,
                "run-1",
                root,
                "python3 tools/validate_persona_contracts.py --consumer-root . --validator-run-id run-1 --write-validator-result artifacts/compliance/run-1/consumer-validator-result.md",
                "2026-08-31T00:00:00Z",
                "persona contract validation: pass",
                0,
            )
            artifact.write_text(
                artifact.read_text(encoding="utf-8").replace(
                    "- Exit code: `0`", "- Exit code: `1`"
                ),
                encoding="utf-8",
            )
            self.assertIn(
                "consumer_validator_artifact_exit_code_invalid:artifacts/compliance/run-1/consumer-validator-result.md",
                validate_implementation_gates(root, expectations, []),
            )
            artifact.unlink()
            write_consumer_validator_result(
                artifact,
                "run-1",
                root,
                "python3 tools/validate_persona_contracts.py --consumer-root . --validator-run-id run-1 --write-validator-result artifacts/compliance/run-1/consumer-validator-result.md",
                "2026-08-31T00:00:00Z",
                "persona contract validation: pass",
                0,
            )
            artifact.write_text(
                artifact.read_text(encoding="utf-8").replace(
                    "persona contract validation: pass\n```",
                    "edited validator output\n```",
                ),
                encoding="utf-8",
            )
            self.assertIn(
                "consumer_validator_artifact_output_digest_invalid:artifacts/compliance/run-1/consumer-validator-result.md",
                validate_implementation_gates(root, expectations, []),
            )
            artifact.unlink()
            write_consumer_validator_result(
                artifact,
                "run-1",
                root,
                "python3 tools/validate_persona_contracts.py --consumer-root . --validator-run-id run-1 --write-validator-result artifacts/compliance/run-1/consumer-validator-result.md",
                "2026-08-31T00:00:00Z",
                "persona contract validation: pass",
                0,
            )
            artifact_lines = artifact.read_text(encoding="utf-8").splitlines()
            artifact.write_text(
                "\n".join(
                    "- Finished at: `2028-01-01T00:00:00Z`"
                    if line.startswith("- Finished at:")
                    else line
                    for line in artifact_lines
                )
                + "\n",
                encoding="utf-8",
            )
            self.assertIn(
                "consumer_validator_artifact_stale:artifacts/compliance/run-1/consumer-validator-result.md",
                validate_implementation_gates(root, expectations, []),
            )

    def test_rule_ids_are_globally_unique(self) -> None:
        duplicate = replace(
            self.personas[0],
            rules=(self.personas[1].rules[0], *self.personas[0].rules),
        )
        self.assertTrue(duplicate_rule_ids((duplicate, *self.personas[1:])))

    def test_persona_resolution_prefers_specific_stack_and_role_defaults(self) -> None:
        fastapi = resolve_persona(
            self.personas, "backend-developer", {"python", "fastapi"}
        )
        database = resolve_persona(self.personas, "database-administrator", set())
        self.assertIsNotNone(fastapi)
        self.assertIsNotNone(database)
        self.assertEqual("fastapi", fastapi.name)
        self.assertEqual("database", database.name)

    def test_ambiguous_persona_resolution_fails_closed(self) -> None:
        duplicate = replace(self.by_name["fastapi"], name="alternate-fastapi")
        resolved = resolve_persona(
            (*self.personas, duplicate), "backend-developer", {"fastapi"}
        )
        self.assertIsNone(resolved)

    def test_laravel_hard_requirements_are_canonical(self) -> None:
        requirements = {rule.rule_id: rule.requirement for rule in self.by_name["laravel"].rules}
        self.assertIn("PHP 8.4", requirements["LAR-001"])
        self.assertIn("Swagger/OpenAPI", requirements["LAR-013"])
        self.assertIn("Do not compress", requirements["LAR-003"])

    def test_tailwind_is_required_only_when_no_css_framework_is_selected(self) -> None:
        vue = {rule.rule_id: rule for rule in self.by_name["vue"].rules}["VUE-007"]
        react = {rule.rule_id: rule for rule in self.by_name["react"].rules}["REACT-006"]
        self.assertEqual("REQUIRED", vue.classification)
        self.assertEqual("REQUIRED", react.classification)
        self.assertIn("user did not specify one", vue.trigger)
        self.assertIn("user did not specify one", react.trigger)
        self.assertIn("Tailwind CSS", vue.requirement)
        self.assertIn("Tailwind CSS", react.requirement)

    def test_greenfield_frameworks_require_official_scaffolders(self) -> None:
        laravel = {rule.rule_id: rule for rule in self.by_name["laravel"].rules}["LAR-018"]
        vue = {rule.rule_id: rule for rule in self.by_name["vue"].rules}["VUE-012"]
        self.assertEqual("REQUIRED", laravel.classification)
        self.assertEqual("REQUIRED", vue.classification)
        self.assertIn("greenfield", laravel.trigger.lower())
        self.assertIn("greenfield", vue.trigger.lower())
        self.assertIn("laravel new", laravel.requirement)
        self.assertIn("composer create-project laravel/laravel", laravel.requirement)
        self.assertIn("npm create vue@latest", vue.requirement)
        self.assertIn("explicit approved deviation", laravel.requirement)
        self.assertIn("explicit approved deviation", vue.requirement)
        self.assertIn("Exact scaffold command", laravel.evidence)
        self.assertIn("Exact scaffold command", vue.evidence)

    def test_laravel_requires_artisan_discovery_and_cohesive_database_artifacts(self) -> None:
        rules = {rule.rule_id: rule for rule in self.by_name["laravel"].rules}
        generator = rules["LAR-019"]
        database = rules["LAR-020"]
        readability = rules["LAR-003"]

        self.assertEqual("REQUIRED", generator.classification)
        self.assertIn("php artisan list", generator.requirement)
        self.assertIn("appropriate Artisan command", generator.requirement)
        self.assertIn("make:*", generator.requirement)
        self.assertIn("migrations", generator.requirement)
        self.assertIn("seeding", generator.requirement)
        self.assertIn("testing", generator.requirement)
        self.assertIn("explicit approved deviation", generator.requirement)
        self.assertIn("php artisan list", generator.evidence)
        self.assertIn("no-match decision", generator.evidence)
        self.assertIn("selected Artisan command", generator.evidence)
        self.assertIn("before substantive artifact content", generator.requirement)
        self.assertIn("porting", generator.requirement)
        self.assertIn("standard path", generator.requirement)

        self.assertEqual("REQUIRED", database.classification)
        self.assertIn("one table or one cohesive schema change", database.requirement)
        self.assertIn("one model/table's fixture dataset", database.requirement)
        self.assertIn("DatabaseSeeder` is orchestration only", database.requirement)
        self.assertIn("php artisan make:seeder", database.requirement)
        self.assertIn("superseded SQL drafts", database.requirement)
        self.assertIn("Schema builder", database.requirement)
        self.assertIn("database/seeders", database.requirement)
        self.assertIn("custom `database/seeds` autoloading", database.requirement)
        self.assertIn("migrate:fresh --seed", database.evidence)

        self.assertIn("multi-step fluent chains", readability.requirement)
        self.assertIn("multi-field payload arrays", readability.requirement)
        self.assertIn("not proof of readability", readability.requirement)

    def test_personas_prefer_available_native_tools_without_inventing_generators(self) -> None:
        native_rules = {
            "vue": "VUE-013",
            "react": "REACT-012",
            "fastapi": "FAPI-017",
            "node-express": "NODE-013",
            "python": "PY-009",
            "database": "DB-010",
            "devops": "OPS-011",
        }

        for persona_name, rule_id in native_rules.items():
            with self.subTest(persona=persona_name):
                rule = {
                    rule.rule_id: rule for rule in self.by_name[persona_name].rules
                }[rule_id]
                self.assertEqual("REQUIRED", rule.classification)
                self.assertIn("command", rule.requirement)
                self.assertIn("Do not invent a generator", rule.requirement)
                self.assertRegex(rule.evidence.lower(), r"exact(?: generator)? command")

    def test_database_persona_blocks_until_planned_owner_tool_exists(self) -> None:
        rule = {rule.rule_id: rule for rule in self.by_name["database"].rules}["DB-010"]
        self.assertIn("dependency-pending", rule.requirement)
        self.assertIn("before substantive schema", rule.requirement)
        self.assertIn("standalone SQL first", rule.requirement)
        self.assertIn("planned owning framework", rule.requirement)
        self.assertIn("chronological proof", rule.evidence)

    def test_foundation_dependencies_are_explicit_in_orchestration_contracts(self) -> None:
        compliance = (ROOT / ".ai/execution/persona-contract-compliance.md").read_text()
        manager = (ROOT / ".ai/agents/runtime/project-manager.md").read_text()
        database = (ROOT / ".ai/agents/runtime/database-administrator.md").read_text()
        children = (ROOT / ".ai/delegation/child-role-contracts.md").read_text()

        self.assertIn("dependency-pending", compliance)
        self.assertIn("Creating a manual artifact first", compliance)
        self.assertIn("depends-on", manager)
        self.assertIn("readiness-evidence", manager)
        self.assertIn("dependency-pending", manager)
        self.assertIn("design-only", database)
        self.assertIn("do not create standalone SQL", database)
        self.assertIn("Provider foundations run first", children)

    def test_consumer_source_checks_reject_test_05_patterns(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            backend = root / "backend"
            migrations = backend / "database/migrations"
            seeds = backend / "database/seeds"
            seeders = backend / "database/seeders"
            app = backend / "app"
            reports = root / "artifacts/compliance/run-1"
            migrations.mkdir(parents=True)
            seeds.mkdir(parents=True)
            seeders.mkdir(parents=True)
            app.mkdir(parents=True)
            reports.mkdir(parents=True)

            (migrations / "create_schema_authority.php").write_text(
                "<?php\n" + "\n".join(f"CREATE TABLE table_{index} (id INTEGER);" for index in range(4)),
                encoding="utf-8",
            )
            (seeds / "AuthoritySeeder.php").write_text("<?php\n", encoding="utf-8")
            (seeders / "TrainingDatabaseSeeder.php").write_text(
                "<?php\n"
                "DB::table('courses')->insert([]);\n"
                "DB::table('sessions')->insert([]);\n",
                encoding="utf-8",
            )
            (seeders / "EloquentAuthoritySeeder.php").write_text(
                "<?php\n"
                "Course::create([]);\n"
                "TrainingSession::create([]);\n",
                encoding="utf-8",
            )
            (seeders / "DatabaseSeeder.php").write_text(
                "<?php\nDB::table('users')->insert([]);\n",
                encoding="utf-8",
            )
            (app / "Dense.php").write_text(
                "<?php\nreturn [" + ", ".join(f"'field_{index}' => {index}" for index in range(20)) + "];\n",
                encoding="utf-8",
            )
            (reports / "database-administrator-persona-compliance.md").write_text(
                "| Rule ID | Class | Trigger | Status | Evidence |\n"
                "|---|---|---|---|---|\n"
                "| DB-010 | REQUIRED | applies | pass | SQL was ported into an Artisan shell |\n",
                encoding="utf-8",
            )

            errors = validate_consumer_source_contracts(
                root,
                [ConsumerExpectation("laravel", "backend-developer", "backend")],
            )

        self.assertTrue(any(error.startswith("laravel_readability_dense_line:") for error in errors))
        self.assertIn(
            "laravel_migration_overloaded:backend/database/migrations/create_schema_authority.php:4",
            errors,
        )
        self.assertIn(
            "laravel_seeder_nonstandard_path:backend/database/seeds/AuthoritySeeder.php",
            errors,
        )
        self.assertIn(
            "laravel_seeder_multi_table_authority:backend/database/seeders/TrainingDatabaseSeeder.php:2",
            errors,
        )
        self.assertIn(
            "laravel_seeder_multi_table_authority:backend/database/seeders/EloquentAuthoritySeeder.php:2",
            errors,
        )
        self.assertIn(
            "laravel_database_seeder_not_orchestrator:backend/database/seeders/DatabaseSeeder.php:1",
            errors,
        )
        self.assertIn(
            "native_provenance_post_hoc_conversion:artifacts/compliance/run-1/database-administrator-persona-compliance.md",
            errors,
        )

    def test_remaining_application_personas_use_maintained_initializers(self) -> None:
        fastapi = {rule.rule_id: rule for rule in self.by_name["fastapi"].rules}["FAPI-016"]
        express = {rule.rule_id: rule for rule in self.by_name["node-express"].rules}["NODE-012"]
        react = {rule.rule_id: rule for rule in self.by_name["react"].rules}["REACT-011"]
        self.assertEqual("REQUIRED", fastapi.classification)
        self.assertEqual("REQUIRED", express.classification)
        self.assertEqual("REQUIRED", react.classification)
        self.assertIn("uv init <path> --bare", fastapi.requirement)
        self.assertIn('uv add "fastapi[standard]"', fastapi.requirement)
        self.assertIn("uv run", fastapi.requirement)
        self.assertIn("npx express-generator@latest", express.requirement)
        self.assertIn("strict TypeScript", express.requirement)
        self.assertIn("npm create vite@latest", react.requirement)
        self.assertIn("React-recommended framework", react.requirement)

    def test_non_application_personas_do_not_invent_scaffolders(self) -> None:
        database_requirements = " ".join(rule.requirement for rule in self.by_name["database"].rules)
        devops_requirements = " ".join(rule.requirement for rule in self.by_name["devops"].rules)
        self.assertNotIn("scaffold", database_requirements.lower())
        self.assertNotIn("scaffold", devops_requirements.lower())

    def test_different_personas_keep_different_architecture_rules(self) -> None:
        laravel_ids = {rule.rule_id for rule in self.by_name["laravel"].rules}
        vue_ids = {rule.rule_id for rule in self.by_name["vue"].rules}
        self.assertTrue(laravel_ids.isdisjoint(vue_ids))

    def test_runtime_roles_load_personas_without_copying_rules(self) -> None:
        self.assertEqual([], validate_runtime_inheritance(ROOT, self.personas))

    def test_project_manager_and_qa_enforce_the_phase_boundary(self) -> None:
        manager = (ROOT / ".ai/agents/runtime/project-manager.md").read_text()
        qa = (ROOT / ".ai/agents/runtime/qa-specialist.md").read_text()
        self.assertIn("stage: persona-acknowledgement", manager)
        self.assertIn("writes-allowed: false", manager)
        self.assertIn("Before emitting any QA Spawn Plan entry", manager)
        self.assertIn("implementation-gate.md", manager)
        self.assertIn("non-zero validator result is a FAIL", manager)
        self.assertIn("recorded passing Implementation Gate verdict", qa)

    def test_codex_adapter_generation_uses_exact_persona_protocol_terms(self) -> None:
        workflow = (ROOT / ".ai/workflows/build-codex-agents.md").read_text()
        schema = (ROOT / ".ai/runtimes/codex/adapter-schema.md").read_text()
        self.assertIn("exact phrase `persona-acknowledgement`", workflow)
        self.assertIn("explicitly `read-only`", schema)
        self.assertIn("must not be paraphrased", schema)

    def test_full_stack_packets_are_distinct_and_canonical(self) -> None:
        packets = []
        for name, role, surface in (
            ("laravel", "backend-developer", "backend"),
            ("vue", "frontend-developer", "frontend"),
        ):
            persona = self.by_name[name]
            packet = {
                "packet_id": f"{surface}-{name}-1",
                "surface": surface,
                "persona": f".ai/agents/personas/{name}.md",
                "runtime_role": role,
                "rules": [
                    {
                        "rule_id": rule.rule_id,
                        "class": rule.classification,
                        "trigger_applies": True,
                        "trigger_evidence": "new matched consumer surface",
                    }
                    for rule in persona.rules
                ],
            }
            packets.append(packet)
            self.assertEqual([], validate_packet(packet, persona))
        self.assertEqual(2, len({packet["packet_id"] for packet in packets}))

    def test_acknowledgement_must_be_read_only_and_complete(self) -> None:
        persona = self.by_name["vue"]
        packet = {
            "packet_id": "frontend-vue-1",
            "surface": "frontend",
            "persona": ".ai/agents/personas/vue.md",
            "runtime_role": "frontend-developer",
            "rules": [
                {
                    "rule_id": rule.rule_id,
                    "class": rule.classification,
                    "trigger_applies": True,
                    "trigger_evidence": "new Vue application",
                }
                for rule in persona.rules
            ],
        }
        blocking = [
            rule.rule_id
            for rule in persona.rules
            if rule.classification in {"REQUIRED", "CONDITIONAL"}
        ]
        acknowledgement = {
            "stage": "persona-acknowledgement",
            "writes_allowed": False,
            "repository_writes": [],
            "packet_id": packet["packet_id"],
            "persona": packet["persona"],
            "runtime_role": packet["runtime_role"],
            "blocking_rule_ids": blocking,
            "intended_evidence": {
                rule_id: f"file-level review and focused test for {rule_id}"
                for rule_id in blocking
            },
            "deviations": [],
        }
        self.assertEqual([], validate_acknowledgement(packet, acknowledgement, persona))
        acknowledgement["repository_writes"] = ["resources/js/App.vue"]
        self.assertIn(
            "ack_repository_write_detected:frontend-vue-1",
            validate_acknowledgement(packet, acknowledgement, persona),
        )

    def test_shared_operational_files_have_no_known_stack_rule_stragglers(self) -> None:
        self.assertEqual([], validate_shared_ownership(ROOT))

    def test_persona_size_routing_is_consistent(self) -> None:
        self.assertEqual([], validate_size_routing_contracts(ROOT))

    def test_adapters_point_to_personas_without_copying_rules(self) -> None:
        self.assertEqual([], validate_adapter_boundaries(ROOT, self.personas))

    def test_fixture_gate_matrix(self) -> None:
        fixture = ROOT / "tests/fixtures/persona_compliance_cases.json"
        self.assertEqual([], validate_cases(fixture, self.personas))

    def test_compliance_contract_lists_every_category(self) -> None:
        contract = (ROOT / ".ai/execution/persona-contract-compliance.md").read_text()
        self.assertTrue(all(category in contract for category in REQUIRED_CATEGORIES))

    def test_consumer_without_expected_reports_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            errors = validate_consumer_reports(
                Path(directory),
                self.personas,
                [("laravel", "backend-developer"), ("vue", "frontend-developer")],
            )
        self.assertEqual(
            [
                "consumer_compliance_report_missing:laravel:backend-developer",
                "consumer_compliance_report_missing:vue:frontend-developer",
            ],
            errors,
        )

    def test_nested_consumer_surfaces_resolve_personas(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "backend").mkdir()
            (root / "frontend").mkdir()
            (root / "backend/composer.json").write_text(
                '{"require":{"laravel/framework":"^12.0"}}', encoding="utf-8"
            )
            (root / "frontend/package.json").write_text(
                '{"dependencies":{"vue":"^3.0.0"}}', encoding="utf-8"
            )
            expectations, errors = detect_consumer_expectations(root, self.personas)
        self.assertEqual([], errors)
        self.assertEqual(
            {
                ConsumerExpectation("laravel", "backend-developer", "backend"),
                ConsumerExpectation("vue", "frontend-developer", "frontend"),
            },
            set(expectations),
        )

    def test_consumer_discovery_is_persona_agnostic_and_ignores_dependencies(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "service").mkdir()
            (root / "node_modules/fake").mkdir(parents=True)
            (root / "service/pyproject.toml").write_text(
                '[project]\nname="service"\ndependencies=["fastapi>=0.115"]\n',
                encoding="utf-8",
            )
            (root / "node_modules/fake/package.json").write_text(
                '{"dependencies":{"react":"latest"}}', encoding="utf-8"
            )
            expectations, errors = detect_consumer_expectations(root, self.personas)
        self.assertEqual([], errors)
        self.assertEqual(
            [ConsumerExpectation("fastapi", "backend-developer", "service")],
            expectations,
        )

    def test_new_persona_uses_metadata_without_discovery_code_changes(self) -> None:
        fixture_persona = replace(
            self.by_name["react"],
            name="fixture-ui",
            stack_keys=("fixture-ui",),
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "client").mkdir()
            (root / "client/package.json").write_text(
                '{"dependencies":{"fixture-ui":"1.0.0"}}', encoding="utf-8"
            )
            expectations, errors = detect_consumer_expectations(
                root, (*self.personas, fixture_persona)
            )
        self.assertEqual([], errors)
        self.assertEqual(
            [ConsumerExpectation("fixture-ui", "frontend-developer", "client")],
            expectations,
        )

    def test_invalid_nested_manifest_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "frontend").mkdir()
            (root / "frontend/package.json").write_text("{", encoding="utf-8")
            expectations, errors = detect_consumer_expectations(root, self.personas)
        self.assertEqual([], expectations)
        self.assertTrue(any(error.startswith("consumer_manifest_invalid:") for error in errors))

    def test_surface_aware_report_matching_does_not_substitute_another_surface(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            report_root = root / "artifacts/compliance/run-1"
            report_root.mkdir(parents=True)
            (report_root / "frontend-developer-persona-compliance.md").write_text(
                "- Runtime role: frontend-developer\n- Stack/work surface: admin\n",
                encoding="utf-8",
            )
            errors = validate_consumer_reports(
                root,
                self.personas,
                [ConsumerExpectation("vue", "frontend-developer", "customer")],
            )
        self.assertIn(
            "consumer_compliance_report_missing:vue:frontend-developer:customer",
            errors,
        )

    def test_pending_proposal_with_implementation_artifacts_fails(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            compliance = root / "artifacts/compliance/run-1"
            reviews = root / "artifacts/reviews"
            compliance.mkdir(parents=True)
            reviews.mkdir(parents=True)
            (compliance / "frontend-developer-persona-compliance.md").write_text(
                "- Run ID: run-1\n| VUE-001 | REQUIRED | yes | pass | src/App.vue:1 |\n",
                encoding="utf-8",
            )
            (reviews / "proposal-review-package.md").write_text(
                "- Run ID: run-1\n- Classification: major\n- Proposal Gate: pending\n",
                encoding="utf-8",
            )
            errors = validate_consumer_workflow(root)
        self.assertIn("workflow_proposal_not_approved:run-1", errors)

    def test_approved_workflow_requires_scope_review_and_run_closure(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            compliance = root / "artifacts/compliance/run-1"
            reviews = root / "artifacts/reviews"
            docs = root / "artifacts/docs"
            compliance.mkdir(parents=True)
            reviews.mkdir(parents=True)
            docs.mkdir(parents=True)
            (compliance / "frontend-developer-persona-compliance.md").write_text(
                "- Run ID: run-1\n| VUE-001 | REQUIRED | yes | pass | src/App.vue:1 |\n",
                encoding="utf-8",
            )
            (reviews / "proposal-review-package.md").write_text(
                """- Run ID: run-1
- Classification: major
- Proposal Gate: approved
- Scope baseline ID: scope-1
- Approval evidence/reference: user-message-7
- Approved by: user
- Approved at: 2026-08-02T12:00:00Z
| Requirement ID | User-stated requirement | Disposition | Acceptance/evidence target | Reason | Approval reference |
|---|---|---|---|---|---|
| R-1 | Build the requested UI | included | tests/ui.test.ts | requested | n/a |
""",
                encoding="utf-8",
            )
            (reviews / "implementation-compliance-review.md").write_text(
                """- Run ID: run-1
- Invocation: read-only
- Review result: pass
- Contradictions: none
| Rule ID | Worker claim | Independent source/test evidence | Result | Contradiction |
|---|---|---|---|---|
| VUE-001 | pass | src/App.vue:1 and tests/ui.test.ts | pass | no |
""",
                encoding="utf-8",
            )
            (docs / "run-report.md").write_text(
                "- Run ID: run-1\n- Code changing: true\n", encoding="utf-8"
            )
            errors = validate_consumer_workflow(root)
        self.assertEqual([], errors)

    def test_scope_delta_without_approval_fails(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            compliance = root / "artifacts/compliance/run-1"
            reviews = root / "artifacts/reviews"
            compliance.mkdir(parents=True)
            reviews.mkdir(parents=True)
            (compliance / "backend-developer-persona-compliance.md").write_text(
                "- Run ID: run-1\n", encoding="utf-8"
            )
            (reviews / "proposal-review-package.md").write_text(
                """- Run ID: run-1
- Classification: small
- Proposal Gate: approved
- Scope baseline ID: scope-1
- Approval evidence/reference: user-message-7
- Approved by: user
- Approved at: 2026-08-02T12:00:00Z
| Requirement ID | User-stated requirement | Disposition | Acceptance/evidence target | Reason | Approval reference |
|---|---|---|---|---|---|
| R-1 | Reopen completed work | excluded | n/a | MVP reduction | |
""",
                encoding="utf-8",
            )
            errors = validate_consumer_workflow(root)
        self.assertIn("workflow_scope_delta_unapproved:run-1:R-1", errors)

    def test_complete_durable_report_matches_canonical_rules(self) -> None:
        persona = self.by_name["laravel"]
        rule_rows = "\n".join(
            f"| {rule.rule_id} | {rule.classification} | yes | pass | app/Example.php:1 and focused contract test |"
            for rule in persona.rules
        )
        categories = "\n".join(
            f"- {category}: artifacts/tests/evidence.md"
            for category in sorted(REQUIRED_CATEGORIES)
        )
        report = f"""# Persona Compliance Report

- Run ID: run-1
- Packet ID: backend-laravel-1
- Stack/work surface: backend
- Persona loaded: .ai/agents/personas/laravel.md
- Runtime role: backend-developer
- Gate state: PERSONA_EVIDENCED
- Acknowledgement invocation: read-only ack-1
- Parent validation: project-manager ack-1
- Applicable blocking rule IDs: canonical

| Rule ID | Class | Trigger applies | Status | Evidence |
|---|---|---|---|---|
{rule_rows}

{categories}

- Deviations: none
- Gate result: pass
- Blocking rule IDs: none
"""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "backend-developer-persona-compliance.md"
            path.write_text(report, encoding="utf-8")
            errors = validate_compliance_report(path, persona, "backend-developer")
        self.assertEqual([], errors)

    def test_required_rule_does_not_block_when_its_trigger_does_not_apply(self) -> None:
        persona = self.by_name["vue"]
        rule_rows = "\n".join(
            (
                f"| {rule.rule_id} | {rule.classification} | no | n/a | user selected an established CSS framework |"
                if rule.rule_id == "VUE-007"
                else f"| {rule.rule_id} | {rule.classification} | yes | pass | src/App.vue:1 and focused test |"
            )
            for rule in persona.rules
        )
        categories = "\n".join(
            f"- {category}: artifacts/tests/evidence.md"
            for category in sorted(REQUIRED_CATEGORIES)
        )
        report = f"""# Persona Compliance Report
- Run ID: run-1
- Packet ID: frontend-vue-1
- Stack/work surface: frontend
- Persona loaded: .ai/agents/personas/vue.md
- Runtime role: frontend-developer
- Gate state: PERSONA_EVIDENCED
- Acknowledgement invocation: read-only ack-1
- Parent validation: project-manager ack-1
| Rule ID | Class | Trigger applies | Status | Evidence |
|---|---|---|---|---|
{rule_rows}
{categories}
- Deviations: none
- Gate result: pass
- Blocking rule IDs: none
"""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "frontend-developer-persona-compliance.md"
            path.write_text(report, encoding="utf-8")
            errors = validate_compliance_report(path, persona, "frontend-developer")
        self.assertEqual([], errors)

    def test_report_with_missing_rule_and_spoofed_class_fails(self) -> None:
        persona = self.by_name["vue"]
        first = persona.rules[0]
        categories = "\n".join(
            f"- {category}: artifacts/tests/evidence.md"
            for category in sorted(REQUIRED_CATEGORIES)
        )
        report = f"""# Persona Compliance Report
- Packet ID: frontend-vue-1
- Persona loaded: .ai/agents/personas/vue.md
- Runtime role: frontend-developer
- Gate state: PERSONA_EVIDENCED
- Acknowledgement invocation: read-only ack-1
- Parent validation: project-manager ack-1
| Rule ID | Class | Trigger applies | Status | Evidence |
|---|---|---|---|---|
| {first.rule_id} | ADVISORY | yes | pass | resources/js/App.vue:1 |
{categories}
- Deviations: none
- Gate result: pass
- Blocking rule IDs: none
"""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "frontend-developer-persona-compliance.md"
            path.write_text(report, encoding="utf-8")
            errors = validate_compliance_report(path, persona, "frontend-developer")
        self.assertTrue(any("compliance_rule_class_mismatch" in error for error in errors))
        self.assertTrue(any("compliance_rule_missing" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
