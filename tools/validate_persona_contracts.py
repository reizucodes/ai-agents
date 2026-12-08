#!/usr/bin/env python3
"""Validate persona ownership, rule catalogs, runtime inheritance, and gate cases."""

from __future__ import annotations

import argparse
from datetime import datetime
from datetime import timezone
import hashlib
import json
import os
import re
import shlex
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any


VALID_CLASSES = {"REQUIRED", "DEFAULT", "CONDITIONAL", "ADVISORY"}
REQUIRED_CATEGORIES = {
    "framework and language version",
    "persona-specific architecture",
    "clean-code and SOLID compliance",
    "readability and formatting",
    "dependency decisions",
    "API documentation",
    "accessibility",
    "security",
    "testing",
    "performance and observability",
}
GENERIC_EVIDENCE = {"", "pass", "passed", "implemented", "reviewed", "tests pass"}
VALID_REPORT_STATUSES = {"pass", "fail", "deviation", "n/a"}
VALID_DATABASE_STATES = {
    "DB_PROVIDER_PENDING",
    "DB_TOOL_SELECTION_PENDING",
    "DB_TOOLCHAIN_READY",
    "DB_STANDALONE_APPROVED",
    "DB_TOOLCHAIN_BLOCKED",
}
DATABASE_READY_STATES = {"DB_TOOLCHAIN_READY", "DB_STANDALONE_APPROVED"}
STACK_RULE_MARKERS = {
    "PHP 8.4",
    "declare(strict_types=1)",
    "Laravel Pint",
    "Form Requests",
    "API Resources",
    "Vue 3 Composition API",
    "Tailwind CSS by default",
    "Pydantic request/response",
    "Vitest or Jest",
    "laravel new",
    "php artisan list",
    "npm create vue@latest",
    "uv init <path> --bare",
    "npx express-generator@latest",
    "npm create vite@latest",
}


@dataclass(frozen=True)
class Rule:
    rule_id: str
    classification: str
    trigger: str
    requirement: str
    evidence: str


@dataclass(frozen=True)
class Persona:
    path: Path
    name: str
    stack_keys: tuple[str, ...]
    runtime_roles: tuple[str, ...]
    consumer_validation_roles: tuple[str, ...]
    default_for_roles: tuple[str, ...]
    database_provider: bool
    foundation_rules: tuple[str, ...]
    native_tool_rules: tuple[str, ...]
    rules: tuple[Rule, ...]


@dataclass(frozen=True)
class ConsumerExpectation:
    persona: str
    role: str
    surface: str


IGNORED_CONSUMER_PARTS = {
    ".git",
    ".claude",
    ".codex",
    ".opencode",
    "node_modules",
    "vendor",
    "dist",
    "build",
    "coverage",
    "__pycache__",
}

VALIDATOR_VERSION = "2"
PASS_OUTPUT = "persona contract validation: pass"
WORKFLOW_ARTIFACT_PATTERNS = (
    "*proposal-review-package*.md",
    "*implementation-compliance-review*.md",
    "*run-report*.md",
)


def checked_path(root: Path, value: Path, directory: Path) -> Path:
    """Resolve an evidence path without allowing traversal or symlink aliases."""
    path = value if value.is_absolute() else root / value
    if (
        ".." in path.parts
        or not path.is_relative_to(directory)
        or not path.is_relative_to(root)
        or path.resolve() != path
    ):
        raise ValueError(f"unsafe evidence path: {value}")
    return path


def run_compliance_dir(root: Path, run_id: str) -> Path:
    return root / "artifacts" / "compliance" / run_id


def scoped_result_path(root: Path, value: Path, run_id: str) -> Path:
    directory = run_compliance_dir(root, run_id)
    path = checked_path(root, value, directory)
    if path.parent != directory or not path.match("validator-result*.md"):
        raise ValueError("use a validator-result*.md path in the current run directory")
    return path


def active_artifacts(root: Path, pattern: str) -> list[Path]:
    if not root.exists():
        return []
    return sorted(path for path in root.rglob(pattern) if "history" not in path.relative_to(root).parts)


def run_workflow_artifacts(root: Path, pattern: str, run_id: str) -> list[Path]:
    artifacts = root / "artifacts"
    return [
        path for path in active_artifacts(artifacts, pattern)
        if field_value(checked_path(root, path, artifacts).read_text(encoding="utf-8"), "Run ID") == run_id
    ]


def normalize_surface(value: str) -> str:
    """Normalize a repository-relative work surface without allowing traversal."""
    if not value or "\\" in value or Path(value).is_absolute():
        raise ValueError(f"invalid surface: {value}")
    path = Path(value)
    if ".." in path.parts:
        raise ValueError(f"invalid surface: {value}")
    return path.as_posix()


def surface_matches(left: str, right: str) -> bool:
    try:
        return normalize_surface(left) == normalize_surface(right)
    except ValueError:
        return False


def reconcile_expectations(discovered: list[ConsumerExpectation], planned: list[ConsumerExpectation]) -> tuple[list[ConsumerExpectation], list[str]]:
    """Require an explicit plan to include every discovered implementation surface."""
    errors: list[str] = []
    normalized: list[ConsumerExpectation] = []
    for item in planned:
        try:
            normalized.append(ConsumerExpectation(item.persona, item.role, normalize_surface(item.surface)))
        except ValueError:
            errors.append(f"consumer_surface_invalid:{item.surface}")
    for item in discovered:
        if item not in normalized:
            errors.append(f"consumer_plan_missing_discovered:{item.persona}:{item.role}:{item.surface}")
    identities: dict[tuple[str, str], str] = {}
    for item in normalized:
        key = (item.role, item.surface)
        if key in identities:
            errors.append(f"consumer_plan_duplicate_or_conflicting:{item.role}:{item.surface}")
        identities[key] = item.persona
    return normalized, errors


def parse_list(value: str) -> tuple[str, ...]:
    """Parse the repository's compact YAML-list subset."""
    value = value.strip()
    if not value.startswith("[") or not value.endswith("]"):
        return ()
    return tuple(item.strip() for item in value[1:-1].split(",") if item.strip())


def parse_persona(path: Path) -> Persona:
    """Parse one canonical persona Markdown file."""
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    if not lines or lines[0] != "---":
        raise ValueError(f"{path}: missing frontmatter")

    metadata: dict[str, str] = {}
    index = 1
    while index < len(lines) and lines[index] != "---":
        if ":" in lines[index]:
            key, value = lines[index].split(":", 1)
            metadata[key.strip()] = value.strip()
        index += 1
    if index == len(lines):
        raise ValueError(f"{path}: unterminated frontmatter")

    try:
        catalog = lines.index("## Rule catalog")
    except ValueError as error:
        raise ValueError(f"{path}: missing Rule catalog") from error

    rules: list[Rule] = []
    for line in lines[catalog + 1 :]:
        if line.startswith("## "):
            break
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if not cells or cells[0] in {"Rule ID", "---"}:
            continue
        if len(cells) != 5:
            raise ValueError(f"{path}: malformed rule row: {line}")
        rules.append(Rule(*cells))

    return Persona(
        path=path,
        name=metadata.get("persona", ""),
        stack_keys=parse_list(metadata.get("stack_keys", "")),
        runtime_roles=parse_list(metadata.get("runtime_roles", "")),
        consumer_validation_roles=parse_list(
            metadata.get("consumer_validation_roles", "[]")
        ),
        default_for_roles=parse_list(metadata.get("default_for_roles", "[]")),
        database_provider=metadata.get("database_provider", "false").lower() == "true",
        foundation_rules=parse_list(metadata.get("foundation_rules", "[]")),
        native_tool_rules=parse_list(metadata.get("native_tool_rules", "[]")),
        rules=tuple(rules),
    )


def load_personas(root: Path) -> tuple[Persona, ...]:
    """Load all personas through filesystem discovery."""
    return tuple(
        parse_persona(path)
        for path in sorted((root / ".ai/agents/personas").glob("*.md"))
    )


def duplicate_rule_ids(personas: tuple[Persona, ...]) -> set[str]:
    """Return globally duplicated rule IDs."""
    seen: set[str] = set()
    duplicates: set[str] = set()
    for persona in personas:
        for rule in persona.rules:
            if rule.rule_id in seen:
                duplicates.add(rule.rule_id)
            seen.add(rule.rule_id)
    return duplicates


def resolve_persona(
    personas: tuple[Persona, ...], role: str, signals: set[str]
) -> Persona | None:
    """Resolve the single most-specific compatible persona, or fail closed."""
    matches: list[tuple[int, Persona]] = []
    for persona in personas:
        if role not in persona.runtime_roles:
            continue
        matched_keys = set(persona.stack_keys) & signals
        if matched_keys:
            specificity = max((key.count("-") + 1) * 100 + len(key) for key in matched_keys)
            matches.append((specificity, persona))

    if matches:
        best = max(score for score, _ in matches)
        winners = [persona for score, persona in matches if score == best]
        return winners[0] if len(winners) == 1 else None

    defaults = [persona for persona in personas if role in persona.default_for_roles]
    return defaults[0] if len(defaults) == 1 else None


def validate_personas(root: Path, personas: tuple[Persona, ...]) -> list[str]:
    """Validate persona metadata and canonical rule tables."""
    errors: list[str] = []
    runtime_roles = {path.stem for path in (root / ".ai/agents/runtime").glob("*.md")}

    if not personas:
        errors.append("persona_catalog_empty")

    for persona in personas:
        label = persona.path.relative_to(root)
        if not persona.name or not persona.stack_keys or not persona.runtime_roles:
            errors.append(f"persona_metadata_invalid:{label}")
        if not set(persona.runtime_roles).issubset(runtime_roles):
            errors.append(f"persona_runtime_role_unknown:{label}")
        if not set(persona.default_for_roles).issubset(set(persona.runtime_roles)):
            errors.append(f"persona_default_role_invalid:{label}")
        if not set(persona.consumer_validation_roles).issubset(set(persona.runtime_roles)):
            errors.append(f"persona_consumer_role_invalid:{label}")
        if not persona.rules:
            errors.append(f"persona_rule_catalog_empty:{label}")

        canonical_rule_ids = {rule.rule_id for rule in persona.rules}
        metadata_rule_ids = set(persona.foundation_rules) | set(persona.native_tool_rules)
        for rule_id in sorted(metadata_rule_ids - canonical_rule_ids):
            errors.append(f"persona_provider_rule_unknown:{label}:{rule_id}")
        if persona.database_provider:
            if "backend-developer" not in persona.runtime_roles:
                errors.append(f"persona_database_provider_role_invalid:{label}")
            if not persona.native_tool_rules:
                errors.append(f"persona_database_provider_native_rules_missing:{label}")
        elif metadata_rule_ids:
            errors.append(f"persona_provider_metadata_without_capability:{label}")

        prefix = re.sub(r"[^A-Z0-9]", "", persona.rules[0].rule_id.split("-", 1)[0]) if persona.rules else ""
        for rule in persona.rules:
            if rule.classification not in VALID_CLASSES:
                errors.append(f"persona_rule_class_invalid:{label}:{rule.rule_id}")
            if not re.fullmatch(r"[A-Z][A-Z0-9]*-[0-9]{3}", rule.rule_id):
                errors.append(f"persona_rule_id_invalid:{label}:{rule.rule_id}")
            if prefix and not rule.rule_id.startswith(f"{prefix}-"):
                errors.append(f"persona_rule_prefix_mismatch:{label}:{rule.rule_id}")
            if not rule.trigger or not rule.requirement or not rule.evidence:
                errors.append(f"persona_rule_incomplete:{label}:{rule.rule_id}")

    for rule_id in sorted(duplicate_rule_ids(personas)):
        errors.append(f"persona_rule_duplicate:{rule_id}")
    return errors


def validate_runtime_inheritance(root: Path, personas: tuple[Persona, ...]) -> list[str]:
    """Require compatible runtime roles to enforce staged persona handoffs."""
    errors: list[str] = []
    roles = {role for persona in personas for role in persona.runtime_roles}
    for role in sorted(roles):
        path = root / ".ai/agents/runtime" / f"{role}.md"
        text = path.read_text(encoding="utf-8")
        lowered = text.lower()
        if "parent-built persona packet" not in lowered:
            errors.append(f"runtime_persona_packet_missing:{role}")
        if "persona-acknowledgement" not in lowered or "read-only" not in lowered:
            errors.append(f"runtime_persona_ack_stage_missing:{role}")
        if "compliance" not in lowered or "durable" not in lowered:
            errors.append(f"runtime_persona_evidence_missing:{role}")
    return errors


def validate_shared_ownership(root: Path) -> list[str]:
    """Reject known stack-rule content in operationally agnostic files."""
    errors: list[str] = []
    targets = [
        root / "AGENTS.md",
        root / "INDEX.md",
        root / "opencode.json",
    ]
    for directory in (
        ".ai/execution",
        ".ai/policies",
        ".ai/agents/runtime",
        ".ai/templates",
        ".ai/runtimes",
        ".ai/workflows",
    ):
        targets.extend((root / directory).rglob("*.md"))

    for path in targets:
        text = path.read_text(encoding="utf-8")
        for marker in STACK_RULE_MARKERS:
            if marker in text:
                errors.append(f"persona_straggler:{path.relative_to(root)}:{marker}")
    return errors


def validate_size_routing_contracts(root: Path) -> list[str]:
    """Keep persona ordering and Tiny/Small routing consistent across contracts."""
    errors: list[str] = []
    required_markers = {
        "AGENTS.md": [
            "after classification and before the first role spawn",
            "resolution must not wait for a PM Spawn Plan",
            "Tiny work skips planning roles",
            "and the root validates",
        ],
        ".ai/execution/task-classification.md": [
            "## Persona Preflight Ordering",
            "Small/Medium/Major PM receives the parent-resolved packets as input",
        ],
        ".ai/execution/modes.md": [
            "Tiny uses parent/main as orchestrator plus the targeted",
            "Small first uses `project-manager` for lightweight planning",
        ],
        ".ai/agents/runtime/project-manager.md": [
            "Small/Medium/Major work",
            "Parent-resolved persona packets",
            "Tiny direct-spawn work does",
        ],
        ".ai/policies/quality-gates.md": [
            "For Tiny direct-spawn work, the root orchestrator validates this gate",
            "For Small/Medium/Major PM-planned work",
        ],
        ".ai/delegation/parent-orchestrator-contract.md": [
            "For Tiny direct-spawn work, the parent validates",
            "For Small/Medium/Major PM-planned work",
        ],
        ".ai/workflows/feature.md": [
            "**Tiny** feature (one-line/copy/flag toggle): skip Phase 1",
            "**Small** feature (single surface): lightweight planning by `project-manager`",
        ],
        ".ai/workflows/bugfix.md": [
            "**Tiny** fix (typo, isolated one-liner): skip Phase 1",
            "**Small** fix (single module, no contract change): lightweight planning by `project-manager`",
        ],
        ".ai/workflows/refactor.md": [
            "**Tiny** refactor (rename, extract local helper): skip Phase 1",
            "**Small** refactor (single module reorganization): lightweight planning by `project-manager`",
        ],
        "INDEX.md": [
            "No Planning Council: root resolves any persona packet",
            "Lightweight `project-manager` planning",
        ],
    }
    for relative, markers in required_markers.items():
        text = (root / relative).read_text(encoding="utf-8")
        for marker in markers:
            if marker not in text:
                errors.append(f"size_routing_marker_missing:{relative}:{marker}")

    forbidden_markers = {
        "AGENTS.md": [
            "Tiny direct-spawn set or the Medium+/PM Spawn Plan",
            "Tiny/Small work collapses Planning Council to `project-manager` only",
        ],
        "INDEX.md": ["Planning Council collapses to `project-manager` -> implementer"],
    }
    for relative, markers in forbidden_markers.items():
        text = (root / relative).read_text(encoding="utf-8")
        for marker in markers:
            if marker in text:
                errors.append(f"size_routing_stale_marker:{relative}:{marker}")
    return errors


def validate_adapter_boundaries(root: Path, personas: tuple[Persona, ...]) -> list[str]:
    """Validate pointer-only persona inheritance in source and generated adapters."""
    errors: list[str] = []
    roles = {role for persona in personas for role in persona.runtime_roles}
    rule_ids = {rule.rule_id for persona in personas for rule in persona.rules}
    persona_names = {persona.name for persona in personas}

    config = json.loads((root / "opencode.json").read_text(encoding="utf-8"))
    inline_agents = config.get("agent", {})
    for role in sorted(roles):
        prompt = str(inline_agents.get(role, {}).get("prompt", ""))
        lowered = prompt.lower()
        if (
            "parent-built persona packet" not in lowered
            or "persona-acknowledgement" not in lowered
            or "read-only" not in lowered
            or "durable" not in lowered
        ):
            errors.append(f"inline_adapter_persona_pointer_missing:{role}")
        if any(rule_id in prompt for rule_id in rule_ids):
            errors.append(f"inline_adapter_persona_rule_copy:{role}")

    generated_locations = {
        "codex": root / ".codex/agents",
        "claude": root / ".claude/agents",
        "opencode": root / ".opencode/agents",
    }
    for runtime, directory in generated_locations.items():
        if not directory.exists():
            continue
        for path in directory.iterdir():
            if not path.is_file():
                continue
            if path.stem in persona_names:
                errors.append(f"persona_derived_adapter:{runtime}:{path.name}")
            text = path.read_text(encoding="utf-8")
            if any(rule_id in text for rule_id in rule_ids):
                errors.append(f"generated_adapter_persona_rule_copy:{runtime}:{path.name}")
            if path.stem in roles:
                lowered = text.lower()
                if (
                    "parent-built" not in lowered
                    or "persona-acknowledgement" not in lowered
                    or "read-only" not in lowered
                    or "durable" not in lowered
                ):
                    errors.append(f"generated_adapter_persona_protocol_missing:{runtime}:{path.name}")

    for runtime in ("codex", "claude", "opencode"):
        schema = (root / f".ai/runtimes/{runtime}/adapter-schema.md").read_text(
            encoding="utf-8"
        )
        if "metadata" not in schema.lower() or "never copied" not in schema.lower():
            errors.append(f"adapter_schema_persona_boundary_missing:{runtime}")
        lowered = schema.lower()
        if (
            "parent-built" not in lowered
            or "persona-acknowledgement" not in lowered
            or "read-only" not in lowered
            or "implementation stage" not in lowered
            or "durable" not in lowered
        ):
            errors.append(f"adapter_schema_persona_protocol_missing:{runtime}")
    return errors


def evaluate_case(case: dict[str, Any], personas: tuple[Persona, ...]) -> str:
    """Evaluate a compliance fixture and return its gate result."""
    persona_rules = {
        persona.name: {rule.rule_id: rule for rule in persona.rules}
        for persona in personas
    }
    persona = str(case.get("persona", "none"))
    rule_id = str(case.get("rule_id", ""))

    if persona != "none" and not case.get("acknowledged", True):
        return "fail"
    canonical_rule = persona_rules.get(persona, {}).get(rule_id)
    if persona != "none" and rule_id and canonical_rule is None:
        return "fail"
    if not case.get("categories_complete", True):
        return "fail"

    supplied_class = str(case.get("class", canonical_rule.classification if canonical_rule else "ADVISORY"))
    if canonical_rule is not None and supplied_class != canonical_rule.classification:
        return "fail"
    classification = canonical_rule.classification if canonical_rule else supplied_class
    applies = bool(case.get("trigger_applies", True))
    evidence = str(case.get("evidence", "pass"))
    approved = bool(case.get("deviation_approved", False))
    blocking = applies and classification in {"REQUIRED", "CONDITIONAL"}

    if blocking and evidence == "deviation":
        return "pass" if approved else "fail"
    if blocking and evidence != "pass":
        return "fail"
    return "pass"


def validate_cases(path: Path, personas: tuple[Persona, ...]) -> list[str]:
    """Validate fixture expectations against gate semantics."""
    errors: list[str] = []
    cases = json.loads(path.read_text(encoding="utf-8"))
    for case in cases:
        actual = evaluate_case(case, personas)
        if actual != case["expected_gate"]:
            errors.append(f"case_mismatch:{case['name']}:{actual}")
    return errors


def validate_packet(packet: dict[str, Any], persona: Persona) -> list[str]:
    """Validate one concrete per-surface packet against its canonical persona."""
    errors: list[str] = []
    packet_id = str(packet.get("packet_id", ""))
    if not packet_id:
        errors.append("packet_id_missing")
    if not str(packet.get("persona", "")).endswith(f"/{persona.path.name}"):
        errors.append(f"packet_persona_mismatch:{packet_id}")
    role = str(packet.get("runtime_role", ""))
    if role not in persona.runtime_roles:
        errors.append(f"packet_runtime_role_mismatch:{packet_id}:{role}")
    if not str(packet.get("surface", "")):
        errors.append(f"packet_surface_missing:{packet_id}")

    canonical = {rule.rule_id: rule for rule in persona.rules}
    seen: set[str] = set()
    for row in packet.get("rules", []):
        rule_id = str(row.get("rule_id", ""))
        if rule_id in seen:
            errors.append(f"packet_rule_duplicate:{packet_id}:{rule_id}")
            continue
        seen.add(rule_id)
        rule = canonical.get(rule_id)
        if rule is None:
            errors.append(f"packet_rule_unknown:{packet_id}:{rule_id}")
            continue
        if row.get("class") != rule.classification:
            errors.append(f"packet_rule_class_mismatch:{packet_id}:{rule_id}")
        if not isinstance(row.get("trigger_applies"), bool):
            errors.append(f"packet_trigger_unresolved:{packet_id}:{rule_id}")
        if not str(row.get("trigger_evidence", "")).strip():
            errors.append(f"packet_trigger_evidence_missing:{packet_id}:{rule_id}")
    for missing in sorted(set(canonical) - seen):
        errors.append(f"packet_rule_missing:{packet_id}:{missing}")
    return errors


def validate_acknowledgement(
    packet: dict[str, Any], acknowledgement: dict[str, Any], persona: Persona
) -> list[str]:
    """Validate a read-only worker acknowledgement against a canonical packet."""
    errors = validate_packet(packet, persona)
    packet_id = str(packet.get("packet_id", ""))
    if acknowledgement.get("stage") != "persona-acknowledgement":
        errors.append(f"ack_stage_invalid:{packet_id}")
    if acknowledgement.get("writes_allowed") is not False:
        errors.append(f"ack_writes_allowed:{packet_id}")
    if acknowledgement.get("repository_writes"):
        errors.append(f"ack_repository_write_detected:{packet_id}")
    for key in ("packet_id", "persona", "runtime_role"):
        if acknowledgement.get(key) != packet.get(key):
            errors.append(f"ack_{key}_mismatch:{packet_id}")

    expected_blocking = {
        str(row.get("rule_id"))
        for row in packet.get("rules", [])
        if row.get("trigger_applies") is True
        and row.get("class") in {"REQUIRED", "CONDITIONAL"}
    }
    actual_blocking = set(acknowledgement.get("blocking_rule_ids", []))
    if actual_blocking != expected_blocking:
        errors.append(f"ack_blocking_rules_mismatch:{packet_id}")
    intended = acknowledgement.get("intended_evidence", {})
    for rule_id in sorted(expected_blocking):
        evidence = str(intended.get(rule_id, "")).strip().lower()
        if evidence in GENERIC_EVIDENCE or evidence.startswith("<"):
            errors.append(f"ack_intended_evidence_missing:{packet_id}:{rule_id}")
    for deviation in acknowledgement.get("deviations", []):
        if deviation.get("rule_id") in expected_blocking and not deviation.get("approved"):
            errors.append(f"ack_deviation_unapproved:{packet_id}:{deviation.get('rule_id')}")
    return errors


def field_value(text: str, label: str) -> str:
    """Return a Markdown list field value without formatting markers."""
    match = re.search(rf"^-\s*{re.escape(label)}:\s*(.+)$", text, re.MULTILINE | re.IGNORECASE)
    return match.group(1).strip().strip("`") if match else ""


def strict_literal_field(text: str, label: str) -> str:
    """Return one machine-readable Markdown list value, rejecting appended prose."""
    matches = re.findall(
        rf"^-\s*{re.escape(label)}:\s*(.+)$", text, re.MULTILINE | re.IGNORECASE
    )
    if len(matches) != 1:
        return ""
    value = matches[0].strip()
    if value.startswith("`") and value.endswith("`") and value.count("`") == 2:
        value = value[1:-1]
    elif "`" in value:
        return ""
    return value if re.fullmatch(r"[^\s()`*\[\]]+", value) else ""


def iso_now() -> str:
    """Return a compact, canonical UTC timestamp for durable validator evidence."""
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def scoped_input_paths(root: Path, run_id: str) -> list[Path]:
    """Collect candidate inputs while excluding unrelated run evidence and build output."""
    def raise_walk_error(error: OSError) -> None:
        raise error

    paths: list[Path] = []
    ignored = IGNORED_CONSUMER_PARTS | {"artifacts"}
    for directory, subdirs, files in os.walk(root, onerror=raise_walk_error):
        parent = Path(directory)
        subdirs[:] = [name for name in subdirs if name not in ignored]
        for name in subdirs:
            checked_path(root, parent / name, root)
        paths.extend(parent / name for name in files if name not in ignored)

    run_dir = checked_path(root, run_compliance_dir(root, run_id), root)
    for pattern in ("persona-plan.json", "*persona-compliance*.md", "*database-toolchain-readiness.md"):
        paths.extend(active_artifacts(run_dir, pattern))
    for pattern in WORKFLOW_ARTIFACT_PATTERNS:
        paths.extend(run_workflow_artifacts(root, pattern, run_id))
    for runtime in (".codex", ".claude", ".opencode"):
        adapters = checked_path(root, root / runtime / "agents", root)
        if adapters.is_dir():
            paths.extend(path for path in adapters.iterdir() if path.is_file() or path.is_symlink())
    return sorted(paths)


def consumer_validation_input_digest(consumer_root: Path, run_id: str | None = None) -> str:
    """Hash source plus current compliance inputs, excluding mutable gate outputs."""
    digest = hashlib.sha256()
    paths = (
        scoped_input_paths(consumer_root, run_id)
        if run_id is not None else sorted(consumer_root.rglob("*"))
    )
    for path in paths:
        if run_id is not None:
            checked_path(consumer_root, path, consumer_root)
            if not path.is_file():
                raise ValueError(f"non-regular validation input: {path.relative_to(consumer_root)}")
        if not path.is_file():
            continue
        relative = path.relative_to(consumer_root)
        if run_id is None and set(relative.parts) & IGNORED_CONSUMER_PARTS:
            continue
        if path.name.endswith((".sqlite", ".sqlite3", ".db", ".sqlite-wal", ".sqlite-shm", ".sqlite-journal", ".sqlite3-wal", ".sqlite3-shm", ".sqlite3-journal", ".db-wal", ".db-shm", ".db-journal")):
            continue
        if run_id is None and relative.parts and relative.parts[0] == "artifacts":
            include = (
                len(relative.parts) >= 3
                and (
                    (relative.parts[1] == "compliance" and (
                        "persona-compliance" in path.name
                        or "database-toolchain-readiness" in path.name
                        or "persona-plan" in path.name
                    ))
                    or (relative.parts[1] == "reviews" and (
                        "implementation-compliance-review" in path.name
                        or "proposal-review-package" in path.name
                    ))
                )
            )
            if not include:
                continue
        digest.update(relative.as_posix().encode("utf-8"))
        digest.update(b"\0")
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def write_consumer_validator_result(
    path: Path,
    run_id: str,
    consumer_root: Path,
    command: str,
    started_at: str,
    output: str,
    exit_code: int,
    expectations: list[ConsumerExpectation] | None = None,
    input_digest: str | None = None,
) -> None:
    """Write a deterministic, gate-consumable consumer-validator result artifact."""
    finished_at = iso_now()
    normalized_output = output.rstrip("\n")
    result = "pass" if exit_code == 0 else "fail"
    path.parent.mkdir(parents=True, exist_ok=True)
    content = (
        "# Consumer Validator Result\n\n"
        "- Artifact type: `consumer-validator-result`\n"
        f"- Run ID: `{run_id}`\n"
        f"- Validator version: `{VALIDATOR_VERSION}`\n"
        f"- Validator SHA-256: `{hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}`\n"
        f"- Expectations: `{json.dumps([{'persona': item.persona, 'role': item.role, 'surface': item.surface} for item in sorted(expectations or [], key=lambda x: (x.role, x.surface, x.persona))], separators=(',', ':'))}`\n"
        "- Consumer root: `.`\n"
        f"- Validator command: `{command}`\n"
        f"- Started at: `{started_at}`\n"
        f"- Finished at: `{finished_at}`\n"
        f"- Exit code: `{exit_code}`\n"
        f"- Result: `{result}`\n"
        f"- Validation input SHA-256: `{input_digest or consumer_validation_input_digest(consumer_root)}`\n"
        f"- Output SHA-256: `{hashlib.sha256(normalized_output.encode('utf-8')).hexdigest()}`\n\n"
        "## Validator output\n\n"
        "```text\n"
        f"{normalized_output}\n"
        "```\n"
    )
    with path.open("x", encoding="utf-8") as result_file:
        result_file.write(content)


def validate_consumer_validator_result(
    path: Path,
    consumer_root: Path,
    run_id: str,
    decision_at: datetime | None,
    expectations: list[ConsumerExpectation] | None = None,
    input_digest: str | None = None,
) -> list[str]:
    """Validate generated validator evidence before an Implementation Gate may pass."""
    errors: list[str] = []
    label = path.relative_to(consumer_root).as_posix()
    if not path.is_file():
        return [f"consumer_validator_artifact_missing:{label}"]

    text = path.read_text(encoding="utf-8")
    if strict_literal_field(text, "Artifact type") != "consumer-validator-result":
        errors.append(f"consumer_validator_artifact_type_invalid:{label}")
    if strict_literal_field(text, "Run ID") != run_id:
        errors.append(f"consumer_validator_artifact_run_id_invalid:{label}")
    if strict_literal_field(text, "Consumer root") != ".":
        errors.append(f"consumer_validator_artifact_root_invalid:{label}")
    if strict_literal_field(text, "Validator version") != VALIDATOR_VERSION:
        errors.append(f"consumer_validator_artifact_version_invalid:{label}")
    if strict_literal_field(text, "Validator SHA-256") != hashlib.sha256(Path(__file__).read_bytes()).hexdigest():
        errors.append(f"consumer_validator_artifact_validator_digest_invalid:{label}")
    try:
        recorded = json.loads(field_value(text, "Expectations"))
        actual = [ConsumerExpectation(item["persona"], item["role"], normalize_surface(item["surface"])) for item in recorded]
        if expectations is not None and set(actual) != set(expectations):
            errors.append(f"consumer_validator_artifact_expectations_invalid:{label}")
        elif input_digest is not None and len(actual) != len(set(actual)):
            errors.append(f"consumer_validator_artifact_expectations_invalid:{label}")
    except (ValueError, TypeError, KeyError):
        errors.append(f"consumer_validator_artifact_expectations_invalid:{label}")

    command = field_value(text, "Validator command")
    required_command_parts = {
        "validate_persona_contracts.py",
        "--consumer-root",
        "--validator-run-id",
        "--write-validator-result",
    }
    if not command or not all(part in command for part in required_command_parts):
        errors.append(f"consumer_validator_artifact_command_invalid:{label}")

    started_at = parse_iso_timestamp(strict_literal_field(text, "Started at"))
    finished_at = parse_iso_timestamp(strict_literal_field(text, "Finished at"))
    if not started_at or not finished_at or finished_at < started_at:
        errors.append(f"consumer_validator_artifact_timestamps_invalid:{label}")
    elif decision_at and finished_at > decision_at:
        errors.append(f"consumer_validator_artifact_stale:{label}")

    exit_code = strict_literal_field(text, "Exit code")
    if not re.fullmatch(r"0", exit_code):
        errors.append(f"consumer_validator_artifact_exit_code_invalid:{label}")
    if strict_literal_field(text, "Result").lower() != "pass":
        errors.append(f"consumer_validator_artifact_result_invalid:{label}")

    expected_input_digest = input_digest or consumer_validation_input_digest(consumer_root)
    if strict_literal_field(text, "Validation input SHA-256") != expected_input_digest:
        errors.append(f"consumer_validator_artifact_input_digest_invalid:{label}")

    output_match = re.search(
        r"^## Validator output\s*\n\s*```text\n(?P<output>.*?)\n```\s*$",
        text,
        re.MULTILINE | re.DOTALL,
    )
    if not output_match:
        errors.append(f"consumer_validator_artifact_output_missing:{label}")
    else:
        output = output_match.group("output").rstrip("\n")
        output_digest = hashlib.sha256(output.encode("utf-8")).hexdigest()
        if strict_literal_field(text, "Output SHA-256") != output_digest:
            errors.append(f"consumer_validator_artifact_output_digest_invalid:{label}")
        if output != PASS_OUTPUT:
            errors.append(f"consumer_validator_artifact_output_invalid:{label}")
    return errors


def parse_report_rules(text: str) -> list[dict[str, str]]:
    """Parse canonical persona rule rows from a compliance report."""
    rows: list[dict[str, str]] = []
    for line in text.splitlines():
        if not line.startswith("|"):
            continue
        cells = [cell.strip().strip("`") for cell in line.strip("|").split("|")]
        if len(cells) != 5 or not re.fullmatch(r"[A-Z][A-Z0-9]*-[0-9]{3}", cells[0]):
            continue
        rows.append(
            {
                "rule_id": cells[0],
                "class": cells[1],
                "trigger": cells[2].lower(),
                "status": cells[3].lower(),
                "evidence": cells[4],
            }
        )
    return rows


def validate_compliance_report(path: Path, persona: Persona, role: str) -> list[str]:
    """Validate one durable consumer compliance report against canonical rules."""
    errors: list[str] = []
    label = str(path)
    text = path.read_text(encoding="utf-8")
    run_id = field_value(text, "Run ID")
    packet_id = field_value(text, "Packet ID")
    loaded = field_value(text, "Persona loaded")
    runtime_role = field_value(text, "Runtime role")
    gate_state = field_value(text, "Gate state")
    acknowledgement = field_value(text, "Acknowledgement invocation")
    parent_validation = field_value(text, "Parent validation")

    if not run_id or run_id.startswith("<"):
        errors.append(f"compliance_run_id_missing:{label}")
    if not packet_id or packet_id.startswith("<"):
        errors.append(f"compliance_packet_id_missing:{label}")
    if not loaded.endswith(f"/{persona.path.name}") and loaded != str(persona.path):
        errors.append(f"compliance_persona_mismatch:{label}:{loaded}")
    if runtime_role != role:
        errors.append(f"compliance_runtime_role_mismatch:{label}:{runtime_role}")
    if gate_state != "PERSONA_EVIDENCED":
        errors.append(f"compliance_gate_state_invalid:{label}:{gate_state}")
    if not acknowledgement or acknowledgement.startswith("<") or "read-only" not in acknowledgement.lower():
        errors.append(f"compliance_acknowledgement_invalid:{label}")
    if not parent_validation or parent_validation.startswith("<"):
        errors.append(f"compliance_parent_validation_missing:{label}")

    rows = parse_report_rules(text)
    canonical = {rule.rule_id: rule for rule in persona.rules}
    seen: set[str] = set()
    deviations = field_value(text, "Deviations").lower()
    for row in rows:
        rule_id = row["rule_id"]
        if rule_id in seen:
            errors.append(f"compliance_rule_duplicate:{label}:{rule_id}")
            continue
        seen.add(rule_id)
        rule = canonical.get(rule_id)
        if rule is None:
            errors.append(f"compliance_rule_unknown:{label}:{rule_id}")
            continue
        if row["class"] != rule.classification:
            errors.append(f"compliance_rule_class_mismatch:{label}:{rule_id}")
        if row["trigger"] not in {"yes", "no"}:
            errors.append(f"compliance_trigger_invalid:{label}:{rule_id}")
        if row["status"] not in VALID_REPORT_STATUSES:
            errors.append(f"compliance_status_invalid:{label}:{rule_id}")
        evidence = row["evidence"].strip().lower()
        if evidence in GENERIC_EVIDENCE or evidence.startswith("<"):
            errors.append(f"compliance_evidence_weak:{label}:{rule_id}")
        blocking = row["trigger"] == "yes" and rule.classification in {
            "REQUIRED",
            "CONDITIONAL",
        }
        if blocking and row["status"] not in {"pass", "deviation"}:
            errors.append(f"compliance_blocking_rule_failed:{label}:{rule_id}")
        if blocking and row["status"] == "deviation" and (
            rule_id.lower() not in deviations or "approved" not in deviations
        ):
            errors.append(f"compliance_deviation_unapproved:{label}:{rule_id}")

    for missing in sorted(set(canonical) - seen):
        errors.append(f"compliance_rule_missing:{label}:{missing}")

    lower_text = text.lower()
    for category in REQUIRED_CATEGORIES:
        pattern = rf"^-\s*{re.escape(category.lower())}:\s*(.+)$"
        match = re.search(pattern, lower_text, re.MULTILINE)
        if not match or not match.group(1).strip() or match.group(1).strip().startswith("<"):
            errors.append(f"compliance_category_missing:{label}:{category}")

    gate_result = field_value(text, "Gate result").lower()
    blocking_ids = field_value(text, "Blocking rule IDs").lower()
    if gate_result != "pass":
        errors.append(f"compliance_gate_result_failed:{label}:{gate_result}")
    if blocking_ids not in {"none", "n/a"}:
        errors.append(f"compliance_blocking_ids_present:{label}:{blocking_ids}")
    return errors


def parse_traceability_rows(text: str) -> list[dict[str, str]]:
    """Parse requirement traceability rows from a proposal package."""
    rows: list[dict[str, str]] = []
    for line in text.splitlines():
        if not line.startswith("|"):
            continue
        cells = [cell.strip().strip("`") for cell in line.strip("|").split("|")]
        if len(cells) != 6 or cells[0] in {"Requirement ID", "---", ""}:
            continue
        rows.append(
            {
                "id": cells[0],
                "requirement": cells[1],
                "disposition": cells[2].lower(),
                "evidence": cells[3],
                "reason": cells[4],
                "approval": cells[5],
            }
        )
    return rows


def parse_independent_review_rows(text: str) -> list[dict[str, str]]:
    """Parse canonical independent persona verification rows."""
    rows: list[dict[str, str]] = []
    for line in text.splitlines():
        if not line.startswith("|"):
            continue
        cells = [cell.strip().strip("`") for cell in line.strip("|").split("|")]
        if len(cells) != 5 or not re.fullmatch(r"[A-Z][A-Z0-9]*-[0-9]{3}", cells[0]):
            continue
        rows.append(
            {
                "rule_id": cells[0],
                "claim": cells[1],
                "evidence": cells[2],
                "result": cells[3].lower(),
                "contradiction": cells[4].lower(),
            }
        )
    return rows


def validate_consumer_workflow(consumer_root: Path, run_id: str | None = None) -> list[str]:
    """Validate approval, scope, independent review, and run closure artifacts."""
    errors: list[str] = []
    artifact_root = consumer_root / "artifacts"
    if not artifact_root.exists():
        return errors

    if run_id is None:
        compliance_paths = list(artifact_root.rglob("*persona-compliance*.md"))
        proposals, review_paths, run_reports = [
            list(artifact_root.rglob(pattern)) for pattern in WORKFLOW_ARTIFACT_PATTERNS
        ]
    else:
        compliance_paths = active_artifacts(run_compliance_dir(consumer_root, run_id), "*persona-compliance*.md")
        proposals, review_paths, run_reports = [
            run_workflow_artifacts(consumer_root, pattern, run_id)
            for pattern in WORKFLOW_ARTIFACT_PATTERNS
        ]
        if any(len(paths) > 1 for paths in (proposals, review_paths, run_reports)):
            errors.append(f"workflow_run_artifacts_ambiguous:{run_id}")
    if not compliance_paths:
        return errors

    reports_by_run: dict[str, list[Path]] = {}
    for path in compliance_paths:
        run_id = field_value(path.read_text(encoding="utf-8"), "Run ID")
        if run_id:
            reports_by_run.setdefault(run_id, []).append(path)

    proposal_by_run = {
        field_value(path.read_text(encoding="utf-8"), "Run ID"): path
        for path in proposals
        if field_value(path.read_text(encoding="utf-8"), "Run ID")
    }
    for path in proposals:
        if not field_value(path.read_text(encoding="utf-8"), "Run ID"):
            errors.append(f"workflow_proposal_run_id_missing:{path}")

    for run_id, compliance in sorted(reports_by_run.items()):
        matching_run_reports = [
            path
            for path in run_reports
            if field_value(path.read_text(encoding="utf-8"), "Run ID") == run_id
        ]
        run_report_text = ""
        if not matching_run_reports:
            errors.append(f"workflow_run_report_missing:{run_id}")
        else:
            run_report_text = matching_run_reports[0].read_text(encoding="utf-8")
            if field_value(run_report_text, "Code changing").lower() != "true":
                errors.append(f"workflow_run_report_not_code_changing:{run_id}")

        proposal = proposal_by_run.get(run_id)
        report_classification = field_value(run_report_text, "Classification").lower()
        proposal_required = (
            field_value(run_report_text, "Proposal required").lower() == "true"
            or report_classification == "major"
        )
        if proposal is None and proposal_required:
            errors.append(f"workflow_proposal_missing_for_run:{run_id}")
        proposal_text = proposal.read_text(encoding="utf-8") if proposal else ""
        if proposal:
            if field_value(proposal_text, "Proposal Gate").lower() != "approved":
                errors.append(f"workflow_proposal_not_approved:{run_id}")
            scope_id = field_value(proposal_text, "Scope baseline ID")
            for label in ("Approval evidence/reference", "Approved by", "Approved at"):
                value = field_value(proposal_text, label)
                if not value or value.startswith("<"):
                    errors.append(f"workflow_approval_field_missing:{run_id}:{label}")
            if not scope_id or scope_id.startswith("<"):
                errors.append(f"workflow_scope_baseline_missing:{run_id}")

            traceability = parse_traceability_rows(proposal_text)
            if not traceability:
                errors.append(f"workflow_scope_traceability_missing:{run_id}")
            for row in traceability:
                if row["disposition"] not in {"included", "deferred", "excluded", "changed"}:
                    errors.append(f"workflow_scope_disposition_invalid:{run_id}:{row['id']}")
                if row["disposition"] in {"deferred", "excluded", "changed"} and (
                    not row["approval"] or row["approval"].startswith("<")
                ):
                    errors.append(f"workflow_scope_delta_unapproved:{run_id}:{row['id']}")

        classification = field_value(proposal_text, "Classification").lower() or report_classification
        matching_reviews = [
            path
            for path in review_paths
            if field_value(path.read_text(encoding="utf-8"), "Run ID") == run_id
        ]
        if classification in {"medium", "major"} and not matching_reviews:
            errors.append(f"workflow_independent_review_missing:{run_id}")
        elif matching_reviews:
            review_text = matching_reviews[0].read_text(encoding="utf-8")
            if field_value(review_text, "Invocation").lower() != "read-only":
                errors.append(f"workflow_independent_review_not_read_only:{run_id}")
            if field_value(review_text, "Review result").lower() != "pass":
                errors.append(f"workflow_independent_review_failed:{run_id}")
            if field_value(review_text, "Contradictions").lower() not in {"none", "n/a"}:
                errors.append(f"workflow_independent_review_contradicted:{run_id}")
            expected_rules: set[str] = set()
            for path in compliance:
                expected_rules.update(row["rule_id"] for row in parse_report_rules(path.read_text(encoding="utf-8")))
            rows = parse_independent_review_rows(review_text)
            actual_rules = {row["rule_id"] for row in rows}
            for rule_id in sorted(expected_rules - actual_rules):
                errors.append(f"workflow_independent_rule_missing:{run_id}:{rule_id}")
            for row in rows:
                if row["result"] != "pass" or row["contradiction"] != "no":
                    errors.append(f"workflow_independent_rule_failed:{run_id}:{row['rule_id']}")
                evidence = row["evidence"].strip().lower()
                if evidence in GENERIC_EVIDENCE or evidence.startswith("<"):
                    errors.append(f"workflow_independent_evidence_weak:{run_id}:{row['rule_id']}")

    return errors


def parse_implementation_gate_rows(text: str) -> list[dict[str, str]]:
    """Parse the mandatory persona-surface table from an Implementation Gate."""
    rows: list[dict[str, str]] = []
    header = (
        "packet id",
        "runtime role",
        "stack/work surface",
        "compliance report",
        "database readiness",
        "validator result",
    )
    found_header = False
    for line in text.splitlines():
        if not line.startswith("|"):
            continue
        cells = [cell.strip().strip("`") for cell in line.strip("|").split("|")]
        normalized = tuple(cell.lower() for cell in cells)
        if normalized == header:
            found_header = True
            continue
        if not found_header or len(cells) != len(header) or all(
            re.fullmatch(r"-+", cell.replace(":", "")) for cell in cells
        ):
            continue
        rows.append(dict(zip(header, cells)))
    return rows


def validate_implementation_gates(
    consumer_root: Path,
    expectations: list[ConsumerExpectation | tuple[str, ...]],
    validator_errors: list[str],
    *,
    candidate_gate: Path | None = None,
    candidate_run_id: str | None = None,
    input_digest: str | None = None,
) -> list[str]:
    """Require passing gates to enumerate every current implementation surface."""
    errors: list[str] = []
    normalized = [normalize_expectation(value) for value in expectations]
    artifact_root = consumer_root / "artifacts"
    if not artifact_root.exists():
        return errors

    if candidate_gate is None or candidate_run_id is None:
        reports = list(artifact_root.rglob("*persona-compliance*.md"))
        gate_paths = [
            path for path in active_artifacts(artifact_root, "*implementation-gate*.md")
            if field_value(path.read_text(encoding="utf-8"), "Gate").lower() == "implementation gate"
        ]
    else:
        reports = active_artifacts(run_compliance_dir(consumer_root, candidate_run_id), "*persona-compliance*.md")
        gate_paths = [candidate_gate]
    for gate_path in gate_paths:
        text = gate_path.read_text(encoding="utf-8")
        relative_gate = gate_path.relative_to(consumer_root).as_posix()
        decision = strict_literal_field(text, "Decision").lower()
        if candidate_gate is not None and (
            field_value(text, "Gate").lower() != "implementation gate" or decision != "pass"
        ):
            errors.append(f"implementation_gate_candidate_not_pass:{relative_gate}")
            continue
        if not decision:
            errors.append(f"implementation_gate_decision_invalid:{relative_gate}")
            continue
        if decision != "pass":
            continue
        run_id = strict_literal_field(text, "Run ID")
        if not run_id or (candidate_run_id is not None and run_id != candidate_run_id):
            errors.append(f"implementation_gate_run_id_invalid:{relative_gate}")
            continue
        plan_reference = strict_literal_field(text, "Persona plan")
        try:
            plan_relative = normalize_surface(plan_reference)
            plan_path = (consumer_root / plan_relative).resolve()
            if candidate_gate is not None and plan_reference != (
                run_compliance_dir(consumer_root, run_id) / "persona-plan.json"
            ).relative_to(consumer_root).as_posix():
                raise ValueError("gate must reference the selected run plan")
            if not plan_path.is_relative_to((consumer_root / "artifacts/compliance" / run_id).resolve()) or plan_path.name != "persona-plan.json":
                raise ValueError("plan outside current run")
            plan_data = json.loads(plan_path.read_text(encoding="utf-8"))
            if not isinstance(plan_data, list) or not plan_data:
                raise ValueError("plan must be an array")
            planned = [normalize_expectation(ConsumerExpectation(item["persona"], item["role"], item["surface"])) for item in plan_data]
            if len(planned) != len(set(planned)) or set(planned) != set(normalized):
                raise ValueError("plan does not match validated expectations")
        except (OSError, ValueError, TypeError, KeyError):
            errors.append(f"implementation_gate_persona_plan_invalid:{relative_gate}")
        validator_artifact = strict_literal_field(text, "Consumer validator artifact")
        if not validator_artifact or validator_artifact.startswith("/") or ".." in Path(validator_artifact).parts:
            errors.append(f"implementation_gate_validator_artifact_invalid:{relative_gate}")
        else:
            decision_at = parse_iso_timestamp(
                strict_literal_field(text, "Decision timestamp")
            )
            if not decision_at:
                errors.append(f"implementation_gate_decision_timestamp_invalid:{relative_gate}")
            validator_path = consumer_root / validator_artifact
            if candidate_gate is not None:
                checked_path(consumer_root, validator_path, run_compliance_dir(consumer_root, run_id))
            errors.extend(
                validate_consumer_validator_result(
                    validator_path, consumer_root, run_id, decision_at, normalized, input_digest
                )
            )
        if validator_errors:
            errors.append(f"implementation_gate_consumer_validator_failed:{relative_gate}")

        current_reports = [
            path
            for path in reports
            if strict_literal_field(path.read_text(encoding="utf-8"), "Run ID") == run_id
        ]
        if not current_reports:
            errors.append(f"implementation_gate_reports_missing:{relative_gate}:{run_id}")
            continue

        rows = parse_implementation_gate_rows(text)
        if not rows:
            errors.append(f"implementation_gate_surface_table_missing:{relative_gate}")
            continue
        if candidate_gate is not None and len(rows) != len(current_reports):
            errors.append(f"implementation_gate_surface_count_invalid:{relative_gate}")

        for expectation in normalized:
            matching = [
                path
                for path in current_reports
                if strict_literal_field(path.read_text(encoding="utf-8"), "Runtime role")
                == expectation.role
                and surface_matches(strict_literal_field(path.read_text(encoding="utf-8"), "Stack/work surface"), expectation.surface)
            ]
            if len(matching) != 1:
                errors.append(
                    f"implementation_gate_expected_surface_missing:{relative_gate}:{expectation.role}:{expectation.surface}"
                )

        for report in current_reports:
            report_text = report.read_text(encoding="utf-8")
            report_relative = report.relative_to(consumer_root).as_posix()
            role = strict_literal_field(report_text, "Runtime role")
            surface = strict_literal_field(report_text, "Stack/work surface")
            packet_id = strict_literal_field(report_text, "Packet ID")
            persona_name = Path(field_value(report_text, "Persona loaded")).stem
            if persona_name and not any(item.role == role and item.persona == persona_name and surface_matches(item.surface, surface) for item in normalized):
                errors.append(f"implementation_gate_unplanned_report:{relative_gate}:{report_relative}")
            if not role or not surface or not packet_id:
                errors.append(f"implementation_gate_report_identity_invalid:{report_relative}")
                continue
            matching_rows = [
                row
                for row in rows
                if row["compliance report"] == report_relative
            ]
            if len(matching_rows) != 1:
                errors.append(
                    f"implementation_gate_report_membership_invalid:{relative_gate}:{report_relative}"
                )
                continue
            row = matching_rows[0]
            if (
                row["packet id"] != packet_id
                or row["runtime role"] != role
                or not surface_matches(row["stack/work surface"], surface)
                or row["validator result"].lower() != "pass"
            ):
                errors.append(
                    f"implementation_gate_surface_row_invalid:{relative_gate}:{report_relative}"
                )
            if role == "database-administrator":
                readiness = strict_literal_field(report_text, "Database readiness path")
                if (
                    not readiness
                    or row["database readiness"] != readiness
                    or not (consumer_root / readiness).is_file()
                ):
                    errors.append(
                        f"implementation_gate_database_readiness_invalid:{relative_gate}:{report_relative}"
                    )
    return errors


def consumer_surface(consumer_root: Path, manifest: Path) -> str:
    """Return a stable repository-relative work-surface label."""
    relative = manifest.parent.relative_to(consumer_root)
    return "." if relative == Path(".") else relative.as_posix()


def consumer_manifests(consumer_root: Path, *, candidate_only: bool = False) -> list[Path]:
    """Discover supported manifests without descending into generated dependencies."""
    names = {"composer.json", "package.json", "pyproject.toml", "requirements.txt"}
    return sorted(
        path
        for path in consumer_root.rglob("*")
        if path.is_file()
        and path.name in names
        and not (set(path.relative_to(consumer_root).parts) & IGNORED_CONSUMER_PARTS)
        and not (candidate_only and "artifacts" in path.relative_to(consumer_root).parts)
    )


def manifest_signals(path: Path) -> set[str]:
    """Translate ecosystem manifests into generic persona stack signals."""
    signals: set[str] = set()
    if path.name == "composer.json":
        data = json.loads(path.read_text(encoding="utf-8"))
        dependencies = {**data.get("require", {}), **data.get("require-dev", {})}
        for dependency in dependencies:
            normalized = dependency.lower()
            signals.add(normalized)
            signals.add(normalized.split("/", 1)[0])
    elif path.name == "package.json":
        data = json.loads(path.read_text(encoding="utf-8"))
        dependencies = {**data.get("dependencies", {}), **data.get("devDependencies", {})}
        for dependency in dependencies:
            normalized = dependency.lower()
            signals.add(normalized)
            signals.add(normalized.rsplit("/", 1)[-1])
    elif path.name == "pyproject.toml":
        data = tomllib.loads(path.read_text(encoding="utf-8"))
        project_dependencies = data.get("project", {}).get("dependencies", [])
        poetry_dependencies = data.get("tool", {}).get("poetry", {}).get("dependencies", {})
        signals.add("python")
        for dependency in [*project_dependencies, *poetry_dependencies]:
            match = re.match(r"\s*([A-Za-z0-9_.-]+)", str(dependency))
            if match:
                signals.add(match.group(1).lower().replace("_", "-"))
    elif path.name == "requirements.txt":
        signals.add("python")
        for line in path.read_text(encoding="utf-8").splitlines():
            match = re.match(r"\s*([A-Za-z0-9_.-]+)", line)
            if match:
                signals.add(match.group(1).lower().replace("_", "-"))
    return signals


def detect_consumer_expectations(
    consumer_root: Path, personas: tuple[Persona, ...], *, candidate_only: bool = False
) -> tuple[list[ConsumerExpectation], list[str]]:
    """Resolve persona expectations from nested, surface-scoped stack signals."""
    errors: list[str] = []
    surface_signals: dict[str, set[str]] = {}
    for manifest in consumer_manifests(consumer_root, candidate_only=candidate_only):
        surface = consumer_surface(consumer_root, manifest)
        try:
            signals = manifest_signals(manifest)
        except (json.JSONDecodeError, tomllib.TOMLDecodeError) as error:
            errors.append(f"consumer_manifest_invalid:{manifest}:{error}")
            continue
        surface_signals.setdefault(surface, set()).update(signals)

    expectations: list[ConsumerExpectation] = []
    for surface, signals in sorted(surface_signals.items()):
        candidate_roles = sorted(
            {
                role
                for persona in personas
                if set(persona.stack_keys) & signals
                for role in persona.consumer_validation_roles
            }
        )
        for role in candidate_roles:
            persona = resolve_persona(personas, role, signals)
            if persona is None:
                errors.append(f"consumer_persona_unresolved:{surface}:{role}")
                continue
            expectations.append(ConsumerExpectation(persona.name, role, surface))
    return expectations, errors


def normalize_expectation(value: ConsumerExpectation | tuple[str, ...]) -> ConsumerExpectation:
    """Accept legacy pair fixtures while using surface-aware expectations internally."""
    if isinstance(value, ConsumerExpectation):
        return ConsumerExpectation(value.persona, value.role, normalize_surface(value.surface))
    persona, role, *surface = value
    return ConsumerExpectation(persona, role, normalize_surface(surface[0] if surface else "."))


def validate_consumer_reports(
    consumer_root: Path,
    personas: tuple[Persona, ...],
    expectations: list[ConsumerExpectation | tuple[str, ...]],
    run_id: str | None = None,
) -> list[str]:
    """Validate expected durable reports in a consumer snapshot."""
    errors: list[str] = []
    by_name = {persona.name: persona for persona in personas}
    report_root = consumer_root / "artifacts/compliance"
    if run_id is None:
        reports = list(report_root.rglob("*persona-compliance*.md")) if report_root.exists() else []
    else:
        reports = active_artifacts(run_compliance_dir(consumer_root, run_id), "*persona-compliance*.md")
        for report in reports:
            if strict_literal_field(report.read_text(encoding="utf-8"), "Run ID") != run_id:
                errors.append(f"consumer_compliance_report_wrong_run:{report.relative_to(consumer_root)}")
    normalized = [normalize_expectation(value) for value in expectations]
    expected_roles = {expectation.role for expectation in normalized}
    generated_locations = {
        "codex": consumer_root / ".codex/agents",
        "claude": consumer_root / ".claude/agents",
        "opencode": consumer_root / ".opencode/agents",
    }
    for runtime, directory in generated_locations.items():
        if not directory.exists():
            continue
        for role in sorted(expected_roles):
            candidates = [directory / f"{role}.toml", directory / f"{role}.md"]
            adapter = next((path for path in candidates if path.exists()), None)
            if adapter is None:
                continue
            lowered = adapter.read_text(encoding="utf-8").lower()
            if (
                "parent-built" not in lowered
                or "persona-acknowledgement" not in lowered
                or "read-only" not in lowered
                or "durable" not in lowered
            ):
                errors.append(f"consumer_adapter_persona_protocol_stale:{runtime}:{role}")
    for expectation in normalized:
        persona_name, role, surface = (
            expectation.persona,
            expectation.role,
            expectation.surface,
        )
        persona = by_name.get(persona_name)
        if persona is None:
            errors.append(f"consumer_persona_unknown:{persona_name}")
            continue
        role_reports = [
            path
            for path in reports
            if field_value(path.read_text(encoding="utf-8"), "Runtime role") == role
        ]
        matching = [
            path
            for path in role_reports
            if surface_matches(field_value(path.read_text(encoding="utf-8"), "Stack/work surface"), surface)
        ]
        if not matching:
            suffix = "" if surface == "." else f":{surface}"
            errors.append(f"consumer_compliance_report_missing:{persona_name}:{role}{suffix}")
            continue
        if run_id is not None and len(matching) != 1:
            errors.append(f"consumer_compliance_report_ambiguous:{persona_name}:{role}:{surface}")
        for path in matching:
            errors.extend(validate_compliance_report(path, persona, role))
    return errors


def validate_consumer_source_contracts(
    consumer_root: Path,
    expectations: list[ConsumerExpectation | tuple[str, ...]],
    run_id: str | None = None,
) -> list[str]:
    """Check high-signal source defects that self-reported evidence can conceal."""
    errors: list[str] = []
    normalized = [normalize_expectation(value) for value in expectations]

    for expectation in normalized:
        if expectation.persona != "laravel":
            continue
        surface_root = (
            consumer_root
            if expectation.surface == "."
            else consumer_root / expectation.surface
        )
        if not surface_root.exists():
            continue

        source_roots = [
            surface_root / relative
            for relative in ("app", "routes", "database", "tests")
            if (surface_root / relative).exists()
        ]
        for source_root in source_roots:
            for path in sorted(source_root.rglob("*.php")):
                if run_id is not None and set(path.relative_to(surface_root).parts) & (IGNORED_CONSUMER_PARTS | {"artifacts"}):
                    continue
                relative = path.relative_to(consumer_root).as_posix()
                for line_number, line in enumerate(
                    path.read_text(encoding="utf-8").splitlines(), start=1
                ):
                    if len(line) > 180:
                        errors.append(
                            f"laravel_readability_dense_line:{relative}:{line_number}:{len(line)}"
                        )

        migration_root = surface_root / "database/migrations"
        if migration_root.exists():
            for path in sorted(migration_root.glob("*.php")):
                text = path.read_text(encoding="utf-8")
                owned_tables = len(
                    re.findall(r"Schema::create\s*\(|\bCREATE\s+TABLE\b", text, re.IGNORECASE)
                )
                if owned_tables > 3:
                    relative = path.relative_to(consumer_root).as_posix()
                    errors.append(
                        f"laravel_migration_overloaded:{relative}:{owned_tables}"
                    )

        nonstandard_seed_root = surface_root / "database/seeds"
        if nonstandard_seed_root.exists():
            for path in sorted(nonstandard_seed_root.glob("*.php")):
                relative = path.relative_to(consumer_root).as_posix()
                errors.append(f"laravel_seeder_nonstandard_path:{relative}")

        seeder_root = surface_root / "database/seeders"
        if seeder_root.exists():
            mutation_pattern = re.compile(
                r"DB::table\(\s*['\"]([^'\"]+)['\"]\s*\)\s*"
                r"->\s*(?:insert|insertGetId|insertOrIgnore|upsert|updateOrInsert)\b",
                re.IGNORECASE,
            )
            model_mutation_pattern = re.compile(
                r"\b([A-Z][A-Za-z0-9_]*)::"
                r"(?:create|forceCreate|insert|upsert|updateOrCreate|firstOrCreate)\b"
            )
            for path in sorted(seeder_root.glob("*.php")):
                text = path.read_text(encoding="utf-8")
                mutation_targets = {
                    f"table:{table}" for table in mutation_pattern.findall(text)
                } | {
                    f"model:{model}" for model in model_mutation_pattern.findall(text)
                }
                relative = path.relative_to(consumer_root).as_posix()
                if path.name == "DatabaseSeeder.php" and mutation_targets:
                    errors.append(
                        f"laravel_database_seeder_not_orchestrator:{relative}:{len(mutation_targets)}"
                    )
                elif path.name != "DatabaseSeeder.php" and len(mutation_targets) > 1:
                    errors.append(
                        f"laravel_seeder_multi_table_authority:{relative}:{len(mutation_targets)}"
                    )

    report_root = consumer_root / "artifacts/compliance"
    if run_id is not None:
        report_root = run_compliance_dir(consumer_root, run_id)
    if report_root.exists():
        post_hoc_patterns = (
            r"\b(?:was|were|is|are)\s+ported\b",
            r"\bparity\s+(?:was\s+)?ported\b",
            r"\bconverted\s+(?:into|to)\b",
            r"\bcopied\s+into\b",
            r"\bwrapped\s+(?:in|into|by)\b",
        )
        native_rule_ids = {"LAR-019", "LAR-020", "DB-010"}
        reports = (
            active_artifacts(report_root, "*persona-compliance*.md")
            if run_id is not None else sorted(report_root.rglob("*persona-compliance*.md"))
        )
        for path in reports:
            text = path.read_text(encoding="utf-8")
            rows = parse_report_rules(text)
            passing_native_rule = any(
                row["rule_id"] in native_rule_ids and row["status"] == "pass"
                for row in rows
            )
            if not passing_native_rule:
                passing_native_rule = any(
                    re.search(
                        rf"^\s*-\s*{rule_id}\b.*\bstatus=pass\b",
                        text,
                        re.MULTILINE | re.IGNORECASE,
                    )
                    for rule_id in native_rule_ids
                )
            if passing_native_rule and any(
                re.search(pattern, text, re.IGNORECASE)
                for pattern in post_hoc_patterns
            ):
                relative = path.relative_to(consumer_root).as_posix()
                errors.append(f"native_provenance_post_hoc_conversion:{relative}")

    return errors


def parse_iso_timestamp(value: str) -> datetime | None:
    """Parse a concrete readiness timestamp, ignoring explicit lifecycle markers."""
    if not value or value.lower() in {"pending", "not-applicable", "none"}:
        return None
    try:
        timestamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return timestamp if timestamp.tzinfo is not None else None
    except ValueError:
        return None


def validate_database_toolchain_readiness(
    consumer_root: Path,
    personas: tuple[Persona, ...],
    expectations: list[ConsumerExpectation | tuple[str, ...]],
    run_id: str | None = None,
) -> list[str]:
    """Validate generic backend-provider readiness before database implementation."""
    errors: list[str] = []
    normalized = [normalize_expectation(value) for value in expectations]
    by_name = {persona.name: persona for persona in personas}
    providers = [
        expectation
        for expectation in normalized
        if expectation.role == "backend-developer"
        and by_name.get(expectation.persona)
        and by_name[expectation.persona].database_provider
    ]
    report_root = consumer_root / "artifacts/compliance"
    if run_id is not None:
        report_root = run_compliance_dir(consumer_root, run_id)
    if not report_root.exists():
        return errors

    compliance_reports: list[Path] = []
    all_reports = (
        active_artifacts(report_root, "*persona-compliance*.md")
        if run_id is not None else report_root.rglob("*persona-compliance*.md")
    )
    for path in all_reports:
        text = path.read_text(encoding="utf-8")
        if (
            field_value(text, "Runtime role") == "database-administrator"
            or re.search(r"\bDB-\d{3}\b", text)
        ):
            compliance_reports.append(path)

    readiness_paths = (
        active_artifacts(report_root, "*database-toolchain-readiness.md")
        if run_id is not None else sorted(report_root.rglob("*database-toolchain-readiness.md"))
    )
    if not compliance_reports and not readiness_paths:
        return errors
    if compliance_reports and not readiness_paths:
        errors.append("database_toolchain_readiness_missing")
        return errors

    readiness_by_relative = {
        path.relative_to(consumer_root).as_posix(): path for path in readiness_paths
    }
    referenced: set[Path] = set()
    for report in compliance_reports:
        text = report.read_text(encoding="utf-8")
        relative_report = report.relative_to(consumer_root).as_posix()
        if field_value(text, "Database readiness"):
            errors.append(f"database_readiness_legacy_report_field:{relative_report}")
        reference = strict_literal_field(text, "Database readiness path")
        readiness_state = strict_literal_field(text, "Database readiness state")
        if not reference:
            errors.append(f"database_readiness_reference_missing_or_invalid:{relative_report}")
        if readiness_state not in DATABASE_READY_STATES:
            errors.append(f"database_readiness_state_missing_or_invalid:{relative_report}")
        if reference:
            readiness = readiness_by_relative.get(reference)
            if readiness is None:
                errors.append(
                    f"database_readiness_reference_invalid:{relative_report}:{reference}"
                )
            else:
                referenced.add(readiness)
                if run_id is not None:
                    readiness_text = readiness.read_text(encoding="utf-8")
                    if not surface_matches(
                        strict_literal_field(readiness_text, "Database surface"),
                        strict_literal_field(text, "Stack/work surface"),
                    ) or strict_literal_field(readiness_text, "Provider state") != readiness_state:
                        errors.append(f"database_readiness_report_mismatch:{relative_report}")

    if compliance_reports and len(referenced) != len(readiness_paths):
        for path in readiness_paths:
            if path not in referenced:
                errors.append(
                    f"database_readiness_unreferenced:{path.relative_to(consumer_root)}"
                )

    for path in readiness_paths:
        text = path.read_text(encoding="utf-8")
        relative = path.relative_to(consumer_root).as_posix()
        literal_labels = (
            "Run ID",
            "Database surface",
            "Owning backend surface",
            "Owning persona",
            "Architecture mode",
            "Application state",
            "Provider state",
            "Foundation ready at",
            "Tool discovery at",
            "Readiness issued at",
            "First new database artifact at",
            "First database test at",
        )
        values = {label: strict_literal_field(text, label) for label in literal_labels}
        if run_id is not None and values["Run ID"] != run_id:
            errors.append(f"database_readiness_wrong_run:{relative}")
        for label, value in values.items():
            if not value:
                errors.append(f"database_readiness_literal_invalid:{relative}:{label}")

        state = values["Provider state"]
        architecture = values["Architecture mode"].lower()
        owner_surface = values["Owning backend surface"]
        owner_persona = values["Owning persona"]

        if state not in VALID_DATABASE_STATES:
            errors.append(f"database_readiness_state_invalid:{relative}:{state or 'missing'}")
            continue
        if state not in DATABASE_READY_STATES:
            errors.append(f"database_readiness_not_ready:{relative}:{state}")

        if state == "DB_STANDALONE_APPROVED":
            approval = field_value(text, "Standalone approval reference")
            if architecture != "standalone" or approval.lower() in {
                "", "none", "pending", "not-applicable"
            }:
                errors.append(f"database_standalone_approval_missing:{relative}")
            if providers:
                errors.append(f"database_standalone_conflicts_with_provider:{relative}")
        else:
            matches = [
                expectation
                for expectation in providers
                if surface_matches(expectation.surface, owner_surface)
                and (
                    owner_persona == expectation.persona
                    or Path(owner_persona).stem == expectation.persona
                )
            ]
            if len(matches) != 1:
                errors.append(f"database_provider_owner_invalid:{relative}")
            else:
                persona = by_name[matches[0].persona]
                metadata = field_value(text, "Provider metadata")
                for marker in (
                    "database_provider",
                    *persona.foundation_rules,
                    *persona.native_tool_rules,
                ):
                    if marker not in metadata:
                        errors.append(
                            f"database_provider_metadata_incomplete:{relative}:{marker}"
                        )

            required_fields = (
                "Foundation evidence",
                "Command runner",
                "Native command discovery evidence",
                "Migration mechanism",
                "Migration generator/mutation command",
                "Standard migration paths",
            )
            for label in required_fields:
                value = field_value(text, label).lower()
                if value in {"", "pending", "none", "not-applicable", "not-supported"}:
                    errors.append(f"database_readiness_evidence_missing:{relative}:{label}")

        timestamp_labels = (
            "Foundation ready at",
            "Tool discovery at",
            "Readiness issued at",
            "First new database artifact at",
            "First database test at",
        )
        timestamp_values = [values[label] for label in timestamp_labels]
        parsed = [parse_iso_timestamp(value) for value in timestamp_values]
        for label, value, parsed_value in zip(timestamp_labels, timestamp_values, parsed):
            if value.lower() not in {"pending", "not-applicable", "none"} and parsed_value is None:
                errors.append(f"database_readiness_timestamp_invalid:{relative}:{label}")
        concrete = [(label, value) for label, value in zip(timestamp_labels, parsed) if value]
        for (left_label, left), (right_label, right) in zip(concrete, concrete[1:]):
            if left > right:
                errors.append(
                    f"database_readiness_chronology_invalid:{relative}:{left_label}>{right_label}"
                )
        if parsed[4] is not None and parsed[3] is None:
            errors.append(f"database_test_before_artifact:{relative}")

    return errors


def validate_contract(root: Path, fixture: Path) -> list[str]:
    """Run all deterministic source and fixture validations."""
    personas = load_personas(root)
    return [
        *validate_personas(root, personas),
        *validate_runtime_inheritance(root, personas),
        *validate_shared_ownership(root),
        *validate_size_routing_contracts(root),
        *validate_adapter_boundaries(root, personas),
        *validate_cases(fixture, personas),
    ]


def candidate_gate_receipt(root: Path, gate: Path) -> dict[str, str]:
    """Identify the exact gate and generated result read by independent QA."""
    gate_bytes = gate.read_bytes()
    gate_text = gate_bytes.decode("utf-8")
    result_reference = strict_literal_field(gate_text, "Consumer validator artifact")
    run_id = strict_literal_field(gate_text, "Run ID")
    if not result_reference or Path(result_reference).is_absolute() or not re.fullmatch(
        r"[A-Za-z0-9][A-Za-z0-9._-]*", run_id
    ):
        raise ValueError("candidate gate requires a run ID and repository-relative result")
    result = scoped_result_path(root, Path(result_reference), run_id)
    if not result.is_file():
        raise ValueError(f"candidate validator result missing: {result_reference}")
    return {
        "run_id": run_id,
        "gate_path": gate.relative_to(root).as_posix(),
        "gate_sha256": hashlib.sha256(gate_bytes).hexdigest(),
        "result_path": result.relative_to(root).as_posix(),
        "result_sha256": hashlib.sha256(result.read_bytes()).hexdigest(),
    }


def run_scoped_consumer(
    args: argparse.Namespace, personas: tuple[Persona, ...], started_at: str, errors: list[str],
) -> int:
    root = args.consumer_root.resolve()
    run_id = args.validator_run_id
    run_dir = run_compliance_dir(root, run_id)
    plan_path = checked_path(root, args.plan, run_dir)
    if plan_path != run_dir / "persona-plan.json":
        raise ValueError("the plan must be artifacts/compliance/<run-id>/persona-plan.json")

    gate = None
    receipt = None
    result_path = None
    if args.verify_gate:
        gate = checked_path(root, args.verify_gate, root / "artifacts")
        if "history" in gate.relative_to(root / "artifacts").parts or not gate.is_file():
            raise ValueError("the candidate gate must be an active artifact")
        receipt = candidate_gate_receipt(root, gate)
        if receipt["run_id"] != run_id:
            raise ValueError("the candidate gate belongs to another run")
    else:
        result_path = scoped_result_path(root, args.write_validator_result, run_id)

    digest = consumer_validation_input_digest(root, run_id)
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    if not isinstance(plan, list) or not plan:
        raise ValueError("the plan must be a nonempty array")
    planned = []
    roles_by_persona = {persona.name: persona.runtime_roles for persona in personas}
    for item in plan:
        fields = ("persona", "role", "surface")
        if not isinstance(item, dict) or any(not isinstance(item.get(field), str) or not item[field] for field in fields):
            raise ValueError("each plan entry needs nonempty persona, role, and surface strings")
        expectation = ConsumerExpectation(item["persona"], item["role"], normalize_surface(item["surface"]))
        surface = checked_path(root, Path(expectation.surface), root)
        if not surface.is_dir() or set(surface.relative_to(root).parts) & (IGNORED_CONSUMER_PARTS | {"artifacts"}):
            raise ValueError(f"invalid candidate work surface: {expectation.surface}")
        if expectation.role not in roles_by_persona.get(expectation.persona, ()):
            raise ValueError(f"incompatible persona and role: {expectation.persona}:{expectation.role}")
        planned.append(expectation)

    discovered, discovery_errors = detect_consumer_expectations(root, personas, candidate_only=True)
    expectations, plan_errors = reconcile_expectations(discovered, planned)
    errors.extend(discovery_errors + plan_errors)
    errors.extend(validate_consumer_reports(root, personas, expectations, run_id))
    errors.extend(validate_consumer_source_contracts(root, expectations, run_id))
    errors.extend(validate_database_toolchain_readiness(root, personas, expectations, run_id))
    errors.extend(validate_consumer_workflow(root, run_id))

    if gate is not None and receipt is not None:
        errors.extend(validate_implementation_gates(
            root, expectations, errors, candidate_gate=gate, candidate_run_id=run_id, input_digest=digest,
        ))
        if receipt != candidate_gate_receipt(root, gate):
            errors.append("consumer_candidate_gate_or_result_changed_during_validation")
        receipt["input_sha256"] = digest
        if args.qa_receipt:
            receipt_path = args.qa_receipt.resolve()
            if receipt_path.is_relative_to(root):
                raise ValueError("the trusted QA receipt must be outside the candidate")
            if json.loads(receipt_path.read_text(encoding="utf-8")) != receipt:
                errors.append("consumer_qa_receipt_mismatch")
    if digest != consumer_validation_input_digest(root, run_id):
        errors.append("consumer_candidate_inputs_changed_during_validation")

    if result_path is not None:
        write_consumer_validator_result(
            result_path, run_id, root, shlex.join(sys.argv), started_at,
            "\n".join(errors) if errors else PASS_OUTPUT, int(bool(errors)), expectations, digest,
        )
    if errors:
        print("\n".join(errors))
        return 1
    print(json.dumps(receipt, sort_keys=True) if receipt is not None else PASS_OUTPUT)
    return 0


def main() -> int:
    """CLI entry point."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument(
        "--fixture",
        type=Path,
        default=Path("tests/fixtures/persona_compliance_cases.json"),
    )
    parser.add_argument("--consumer-root", type=Path)
    parser.add_argument(
        "--validator-run-id",
        help="Run ID recorded when writing a durable consumer validator result.",
    )
    parser.add_argument(
        "--write-validator-result",
        type=Path,
        help="Consumer-relative path for the generated validator result artifact.",
    )
    parser.add_argument(
        "--expect-persona",
        action="append",
        default=[],
        metavar="PERSONA:ROLE[:SURFACE]",
        help="Expected consumer persona/runtime-role/surface tuple; may be repeated.",
    )
    parser.add_argument("--plan", type=Path, help="JSON array of planned persona, role and surface objects.")
    parser.add_argument("--run-scoped", action="store_true", help="Generate a result for one candidate run before its final gate exists.")
    parser.add_argument("--verify-gate", type=Path, help="Independently replay the selected final gate read-only and emit a JSON receipt.")
    parser.add_argument("--qa-receipt", type=Path, help="Require the replay to match a previously captured trusted QA receipt.")
    args = parser.parse_args()
    if args.consumer_root is not None and not args.consumer_root.is_dir():
        parser.error(f"--consumer-root must be an existing directory: {args.consumer_root}")
    if args.validator_run_id and not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", args.validator_run_id):
        parser.error("--validator-run-id must be a filename-safe run ID")
    if args.run_scoped or args.verify_gate:
        if not (args.consumer_root and args.validator_run_id and args.plan) or args.expect_persona:
            parser.error("scoped validation requires --consumer-root, --validator-run-id, and --plan without --expect-persona")
        if args.verify_gate and args.write_validator_result:
            parser.error("--verify-gate is read-only and cannot write a validator result")
        if args.run_scoped and not (args.write_validator_result or args.verify_gate):
            parser.error("--run-scoped requires --write-validator-result or --verify-gate")
    if args.qa_receipt and not args.verify_gate:
        parser.error("--qa-receipt requires --verify-gate")
    root = args.root.resolve()
    fixture = args.fixture if args.fixture.is_absolute() else root / args.fixture
    personas = load_personas(root)
    started_at = iso_now()
    errors = validate_contract(root, fixture)
    if args.run_scoped or args.verify_gate:
        try:
            return run_scoped_consumer(args, personas, started_at, errors)
        except (OSError, ValueError, TypeError, AttributeError) as error:
            print(f"consumer_candidate_invalid:{error}")
            return 1
    if args.consumer_root:
        consumer_root = args.consumer_root.resolve()
        expectations: list[ConsumerExpectation] = []
        for value in args.expect_persona:
            parts = value.split(":", 2)
            if len(parts) not in {2, 3}:
                errors.append(f"consumer_expectation_invalid:{value}")
                continue
            persona, role = parts[:2]
            surface = parts[2] if len(parts) == 3 else "."
            expectations.append(ConsumerExpectation(persona, role, surface))
        if args.write_validator_result and not args.plan:
            errors.append("consumer_plan_required_for_gate")
        if args.plan:
            try:
                plan_path = args.plan if args.plan.is_absolute() else consumer_root / args.plan
                if args.write_validator_result and (not args.validator_run_id or not plan_path.resolve().is_relative_to((consumer_root / "artifacts/compliance" / args.validator_run_id).resolve())):
                    raise ValueError("plan must be within the run compliance directory")
                if args.write_validator_result and plan_path.name != "persona-plan.json":
                    raise ValueError("plan must be named persona-plan.json")
                plan = json.loads(plan_path.read_text(encoding="utf-8"))
                if not isinstance(plan, list) or not plan:
                    raise ValueError("plan must be a nonempty array")
                expectations.extend(ConsumerExpectation(item["persona"], item["role"], item["surface"]) for item in plan)
            except (OSError, ValueError, KeyError, TypeError) as error:
                errors.append(f"consumer_plan_invalid:{error}")
        discovered, detection_errors = detect_consumer_expectations(consumer_root, personas)
        errors.extend(detection_errors)
        if expectations:
            expectations, plan_errors = reconcile_expectations(discovered, expectations)
            errors.extend(plan_errors)
        else:
            expectations = discovered
        safe_expectations = []
        for expectation in expectations:
            if not (consumer_root / expectation.surface).resolve().is_relative_to(consumer_root):
                errors.append(f"consumer_surface_outside_root:{expectation.surface}")
            else:
                safe_expectations.append(expectation)
        expectations = safe_expectations
        consumer_errors = [
            *validate_consumer_reports(consumer_root, personas, expectations),
            *validate_consumer_source_contracts(consumer_root, expectations),
            *validate_database_toolchain_readiness(consumer_root, personas, expectations),
            *validate_consumer_workflow(consumer_root),
        ]
        errors.extend(consumer_errors)
        errors.extend(
            validate_implementation_gates(
                consumer_root, expectations, consumer_errors
            )
        )
    if args.write_validator_result:
        if not args.consumer_root or not args.validator_run_id:
            errors.append("consumer_validator_result_arguments_invalid")
        else:
            result_path = args.write_validator_result
            if not result_path.is_absolute():
                result_path = consumer_root / result_path
            output = "\n".join(errors) if errors else PASS_OUTPUT
            try:
                if not result_path.resolve().is_relative_to((consumer_root / "artifacts/compliance" / args.validator_run_id).resolve()):
                    raise ValueError("result must be within the run compliance directory")
                write_consumer_validator_result(
                    result_path, args.validator_run_id, consumer_root, shlex.join(sys.argv),
                    started_at, output, 1 if errors else 0, expectations,
                )
            except FileExistsError:
                errors.append(f"consumer_validator_result_exists:{result_path}")
            except ValueError as error:
                errors.append(f"consumer_validator_result_path_invalid:{error}")
    if errors:
        for error in errors:
            print(error)
        return 1
    print(PASS_OUTPUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
