"""Windows-native offline validator for the Engineering-OS Antigravity plugin."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent

ALLOWED_PLUGIN_FIELDS = frozenset(
    {
        "$schema",
        "name",
        "displayName",
        "description",
        "version",
        "disabled",
        "logo",
        "suggestedPrompts",
        "skills",
        "author",
        "homepage",
        "repository",
        "license",
        "keywords",
        "extensions",
    }
)

FORBIDDEN_NAME_PREFIXES = ("antigravity", "gemini", "claude", "cursor")
VALID_LOGO_SUFFIXES = (".png", ".svg", ".jpg", ".jpeg", ".webp")
REQUIRED_E0_FILES = (
    "plugin.json",
    "assets/logo.svg",
    ".gitignore",
    "README.md",
    "AGENTS.md",
    "START_HERE.md",
    "CONTINUATION_STATE.json",
    "schemas/continuation-state.schema.json",
    "scripts/validate_plugin.py",
    "docs/architecture.md",
    "docs/capability-registry.md",
    "docs/skill-integration-strategy.md",
    "docs/engineering-decision-register.md",
    "docs/roadmap.md",
    "docs/acceptance-criteria.md",
    "docs/validation-strategy.md",
)

AGENTS_MAX_BYTES = 24_000
VALID_PHASE_STATUSES = {"not_started", "in_progress", "implemented", "verified", "accepted"}
VALID_ARTIFACT_STATUSES = {"proposed", "implemented", "tested", "verified", "accepted"}


class ValidationReport:
    """Collects individual check results and prints a structured summary."""

    def __init__(self) -> None:
        self.passed: list[str] = []
        self.failed: list[str] = []

    def check(self, label: str, condition: bool, detail: str = "") -> None:
        """Record a single check pass or failure."""
        if condition:
            self.passed.append(label)
        else:
            msg = f"{label}: {detail}" if detail else label
            self.failed.append(msg)

    def render(self) -> int:
        """Print report summary and return process exit code (0 on full pass)."""
        print(f"Engineering-OS Validator | Root: {ROOT}")
        print(f"PASSED: {len(self.passed)} | FAILED: {len(self.failed)}")
        if self.failed:
            print("\nFailures:")
            for item in self.failed:
                print(f"  [FAIL] {item}")
            return 1
        print("\nAll checks passed:")
        for item in self.passed:
            print(f"  [PASS] {item}")
        return 0


def load_json(path: Path) -> tuple[Any, str | None]:
    """Load a JSON file returning (data, error_message)."""
    try:
        return json.loads(path.read_text(encoding="utf-8")), None
    except (OSError, json.JSONDecodeError) as exc:
        return None, str(exc)


def validate_plugin_manifest(report: ValidationReport) -> None:
    """Validate plugin.json against Antigravity schemas/v1/plugin.json rules."""
    manifest_path = ROOT / "plugin.json"
    data, err = load_json(manifest_path)
    report.check("plugin.json valid JSON", err is None, err or "")
    if err is not None or not isinstance(data, dict):
        report.check("plugin.json is JSON object", False, "Expected top-level object")
        return

    unknown_keys = sorted(set(data.keys()) - ALLOWED_PLUGIN_FIELDS)
    report.check(
        "plugin.json strict additionalProperties",
        len(unknown_keys) == 0,
        f"Unsupported keys: {unknown_keys}",
    )

    name = data.get("name")
    report.check(
        "plugin.json valid kebab-case name",
        isinstance(name, str) and bool(re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name)),
        f"Invalid name: {name!r}",
    )
    if isinstance(name, str):
        report.check(
            "plugin.json name avoids reserved prefixes",
            not name.lower().startswith(FORBIDDEN_NAME_PREFIXES),
            f"Name starts with reserved prefix: {name!r}",
        )

    display_name = data.get("displayName")
    if display_name is not None:
        report.check(
            "plugin.json displayName avoids reserved prefixes",
            isinstance(display_name, str)
            and not display_name.lower().startswith(FORBIDDEN_NAME_PREFIXES),
            f"Invalid displayName: {display_name!r}",
        )

    prompts = data.get("suggestedPrompts")
    if prompts is not None:
        valid_prompts = (
            isinstance(prompts, list)
            and len(prompts) <= 3
            and all(isinstance(p, str) and p.strip() != "" for p in prompts)
        )
        report.check(
            "plugin.json suggestedPrompts valid (<=3 non-blank strings)",
            valid_prompts,
            f"Invalid suggestedPrompts: {prompts!r}",
        )

    author = data.get("author")
    if author is not None:
        if isinstance(author, dict):
            bad_author_keys = sorted(set(author.keys()) - {"name", "email", "url"})
            report.check(
                "plugin.json author object strict keys",
                len(bad_author_keys) == 0
                and all(isinstance(v, str) for v in author.values()),
                f"Invalid author keys/values: {bad_author_keys}",
            )
        else:
            report.check(
                "plugin.json author string type",
                isinstance(author, str),
                f"Expected string or object, got {type(author).__name__}",
            )

    keywords = data.get("keywords")
    if keywords is not None:
        report.check(
            "plugin.json keywords string array",
            isinstance(keywords, list) and all(isinstance(k, str) for k in keywords),
            f"Invalid keywords: {keywords!r}",
        )

    disabled = data.get("disabled")
    if disabled is not None:
        report.check(
            "plugin.json disabled boolean",
            isinstance(disabled, bool),
            f"Expected bool, got {type(disabled).__name__}",
        )

    logo = data.get("logo")
    if logo is not None:
        is_rel = (
            isinstance(logo, str)
            and not logo.startswith(("http://", "https://", "/"))
            and not Path(logo).is_absolute()
            and logo.lower().endswith(VALID_LOGO_SUFFIXES)
        )
        logo_target = (ROOT / logo).resolve() if isinstance(logo, str) else ROOT
        exists_inside = (
            is_rel
            and logo_target.is_file()
            and logo_target.stat().st_size > 0
            and str(logo_target).startswith(str(ROOT))
        )
        report.check(
            "plugin.json logo asset valid and present",
            exists_inside,
            f"Invalid or missing logo: {logo!r}",
        )


def validate_required_files_and_agents(report: ValidationReport) -> None:
    """Verify required E0 files, AGENTS.md constraints, and absence of empty stubs."""
    missing_or_empty: list[str] = []
    for rel in REQUIRED_E0_FILES:
        target = ROOT / rel
        if not target.is_file() or target.stat().st_size == 0:
            missing_or_empty.append(rel)
    report.check(
        "Required E0 files present and non-empty",
        len(missing_or_empty) == 0,
        f"Missing or empty: {missing_or_empty}",
    )

    agents_path = ROOT / "AGENTS.md"
    if agents_path.is_file():
        raw_bytes = agents_path.read_bytes()
        text = raw_bytes.decode("utf-8")
        first_line = text.lstrip("\ufeff").splitlines()[0].strip() if text.strip() else ""
        report.check(
            "AGENTS.md has no YAML frontmatter",
            first_line != "---",
            "AGENTS.md must be plain Markdown without leading '---' frontmatter",
        )
        report.check(
            f"AGENTS.md within {AGENTS_MAX_BYTES}-byte limit ({len(raw_bytes)} bytes)",
            len(raw_bytes) <= AGENTS_MAX_BYTES,
            f"Size {len(raw_bytes)} exceeds {AGENTS_MAX_BYTES}",
        )

    empty_or_stub_dirs = [
        d for d in ("skills", "agents", "rules") if (ROOT / d).exists() and not any((ROOT / d).iterdir())
    ]
    report.check(
        "No empty placeholder plugin directories (skills/agents/rules)",
        len(empty_or_stub_dirs) == 0,
        f"Empty directories found: {empty_or_stub_dirs}",
    )


def validate_continuation_state(report: ValidationReport) -> None:
    """Validate CONTINUATION_STATE.json against schema rules and honesty invariants."""
    schema_path = ROOT / "schemas/continuation-state.schema.json"
    schema_data, schema_err = load_json(schema_path)
    report.check(
        "continuation-state.schema.json valid JSON",
        schema_err is None and isinstance(schema_data, dict),
        schema_err or "Expected JSON object",
    )

    state_path = ROOT / "CONTINUATION_STATE.json"
    state, state_err = load_json(state_path)
    report.check(
        "CONTINUATION_STATE.json valid JSON",
        state_err is None and isinstance(state, dict),
        state_err or "Expected JSON object",
    )
    if state_err is not None or not isinstance(state, dict):
        return

    required_keys = schema_data.get("required", []) if isinstance(schema_data, dict) else []
    missing_keys = [k for k in required_keys if k not in state]
    report.check(
        "CONTINUATION_STATE.json required top-level keys",
        len(missing_keys) == 0,
        f"Missing keys: {missing_keys}",
    )

    current_phase = state.get("currentPhase", {})
    report.check(
        "CONTINUATION_STATE currentPhase is E0",
        isinstance(current_phase, dict)
        and current_phase.get("id") == "E0"
        and current_phase.get("status") in VALID_PHASE_STATUSES,
        f"Unexpected currentPhase: {current_phase!r}",
    )

    git_info = state.get("git", {})
    report.check(
        "CONTINUATION_STATE respects no-publish / no-global-install guardrails",
        isinstance(git_info, dict)
        and git_info.get("remotePublished") is False
        and git_info.get("globallyInstalled") is False,
        f"Unexpected git flags: {git_info!r}",
    )

    phases = state.get("phases", [])
    expected_ids = [f"E{i}" for i in range(8)]
    actual_ids = [p.get("id") for p in phases if isinstance(p, dict)]
    report.check(
        "CONTINUATION_STATE lists E0..E7 in order",
        actual_ids == expected_ids,
        f"Got phase IDs: {actual_ids}",
    )

    premature: list[str] = []
    for phase in phases:
        if not isinstance(phase, dict):
            continue
        pid = phase.get("id")
        pstatus = phase.get("status")
        if pid != "E0" and pstatus != "not_started":
            premature.append(f"{pid}={pstatus}")
        for pkg in phase.get("packages", []):
            if not isinstance(pkg, dict):
                continue
            if pid != "E0" and pkg.get("status") != "not_started":
                premature.append(f"{pkg.get('id')}={pkg.get('status')}")
    report.check(
        "Phases E1..E7 strictly marked not_started (no inflated progress)",
        len(premature) == 0,
        f"Premature statuses: {premature}",
    )

    artifacts = state.get("artifacts", [])
    bad_artifacts: list[str] = []
    for item in artifacts:
        if not isinstance(item, dict):
            bad_artifacts.append(repr(item))
            continue
        rel_path = item.get("path", "")
        astatus = item.get("status")
        if not rel_path or not (ROOT / rel_path).is_file() or astatus not in VALID_ARTIFACT_STATUSES:
            bad_artifacts.append(f"{rel_path} ({astatus})")
    report.check(
        "All listed artifacts exist on disk with valid status",
        len(bad_artifacts) == 0,
        f"Invalid artifacts: {bad_artifacts}",
    )


def strip_fenced_code_blocks(markdown_text: str) -> str:
    """Remove fenced code blocks so example links inside code samples are ignored."""
    lines: list[str] = []
    in_fence = False
    for line in markdown_text.splitlines():
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if not in_fence:
            lines.append(line)
    return "\n".join(lines)


def validate_markdown_links(report: ValidationReport) -> None:
    """Verify all relative Markdown file links resolve inside the repository."""
    md_files = [ROOT / "README.md", ROOT / "AGENTS.md", ROOT / "START_HERE.md"]
    md_files.extend(sorted((ROOT / "docs").glob("*.md")))
    link_re = re.compile(r"(?<!!)\[[^\]]+\]\(([^)]+)\)")
    broken: list[str] = []

    for md_file in md_files:
        if not md_file.is_file():
            continue
        cleaned = strip_fenced_code_blocks(md_file.read_text(encoding="utf-8"))
        for match in link_re.finditer(cleaned):
            raw_target = match.group(1).strip().strip("<>")
            if raw_target.startswith(
                ("http://", "https://", "mailto:", "customization://", "file://", "#")
            ):
                continue
            target_no_anchor = raw_target.split("#", 1)[0]
            if not target_no_anchor:
                continue
            resolved = (md_file.parent / target_no_anchor).resolve()
            if not resolved.exists() or not str(resolved).startswith(str(ROOT)):
                rel_src = md_file.relative_to(ROOT)
                broken.append(f"{rel_src} -> {raw_target}")

    report.check(
        "All relative Markdown links resolve inside repository",
        len(broken) == 0,
        f"Broken links: {broken}",
    )


def validate_windows_script_hygiene(report: ValidationReport) -> None:
    """Ensure scripts in scripts/ contain no POSIX-only shebangs or commands."""
    bad_scripts: list[str] = []
    disallowed_pattern = re.compile(r"(^#!/.*\b(ba)?sh\b|\b(python3|jq)\b)", re.MULTILINE)
    for script in sorted((ROOT / "scripts").glob("*")):
        if not script.is_file() or script.resolve() == Path(__file__).resolve():
            continue
        content = script.read_text(encoding="utf-8")
        if disallowed_pattern.search(content):
            bad_scripts.append(script.name)
    report.check(
        "Repository scripts avoid POSIX-only shebangs/python3/jq dependencies",
        len(bad_scripts) == 0,
        f"Non-Windows-safe scripts: {bad_scripts}",
    )


def main() -> int:
    report = ValidationReport()
    validate_plugin_manifest(report)
    validate_required_files_and_agents(report)
    validate_continuation_state(report)
    validate_markdown_links(report)
    validate_windows_script_hygiene(report)
    return report.render()


if __name__ == "__main__":
    sys.exit(main())
