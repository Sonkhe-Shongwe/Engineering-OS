"""Windows-native offline validator for the Engineering-OS Antigravity plugin."""

from __future__ import annotations

import ast
import hashlib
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
REQUIRED_E1_FILES = (
    "schemas/routing-matrix.schema.json",
    "docs/routing-taxonomy.md",
    "skills/engineering-router/SKILL.md",
    "skills/engineering-router/references/routing-matrix.json",
    "skills/engineering-router/references/fallback-playbooks.md",
    "skills/engineering-router/scripts/resolve_route.py",
    "rules/AGENTS.md",
    "tests/test_e1_routing.py",
    "docs/e1-verification-report.md",
)
REQUIRED_E2_FILES = (
    "schemas/agent-frontmatter.schema.json",
    "docs/agent-architecture.md",
    "docs/e1-audit-reconciliation.md",
    "docs/e2-audit-reconciliation.md",
    "docs/e2-verification-report.md",
    "tests/test_e2_agents.py",
    "agents/product-researcher.md",
    "agents/requirements-engineer.md",
    "agents/system-architect.md",
    "agents/software-implementer.md",
    "agents/ui-design-engineer.md",
    "agents/security-integration-reviewer.md",
    "agents/acceptance-auditor.md",
)
REQUIRED_E3_FILES = (
    "schemas/workflow-output.schema.json",
    "docs/workflow-architecture.md",
    "docs/e3-verification-report.md",
    "workflows/e3_compat_probe.py",
    "workflows/discover_and_architect.py",
    "workflows/parallel_build_verify.py",
    "workflows/acceptance_audit.py",
    "tests/test_e3_workflows.py",
)
REQUIRED_E4_FILES = (
    "docs/e3-audit-reconciliation.md",
    "docs/continuity-protocol.md",
    "docs/e4-verification-report.md",
    "scripts/eos_continuity.py",
    "hooks.json",
    "hooks/eos_hook_handler.py",
    "skills/eos-init/SKILL.md",
    "skills/eos-continue/SKILL.md",
    "skills/eos-checkpoint/SKILL.md",
    "skills/eos-status/SKILL.md",
    "tests/test_e4_continuity.py",
)
REQUIRED_E5_FILES = (
    "docs/e4-audit-reconciliation.md",
    "schemas/handover-packet.schema.json",
    "scripts/eos_handover.py",
    "skills/eos-handover/SKILL.md",
    "skills/eos-audit/SKILL.md",
    "docs/collaboration-protocol.md",
    "docs/templates/pr-audit-checklist.md",
    "docs/templates/handover-summary.md",
    "docs/e5-verification-report.md",
    "tests/test_e5_collaboration.py",
)
REQUIRED_E6_FILES = (
    "docs/e5-audit-reconciliation.md",
    "docs/e6-runtime-readiness-report.md",
    "scripts/eos_install_helper.py",
    "tests/test_e6_install_rollback.py",
)

VERIFIED_AGENT_TOOLS = frozenset(
    {
        "read_file",
        "write_file",
        "edit_file",
        "run_command",
        "search_web",
        "send_message",
        "list_plugin_accounts",
        "list_resources",
        "read_resource",
    }
)
STRICT_READ_ONLY_AGENTS = frozenset({"requirements-engineer", "acceptance-auditor"})
NON_EDITING_MCP_AGENTS = frozenset({"product-researcher", "system-architect"})
SANDBOXED_VERIFICATION_AGENTS = frozenset({"security-integration-reviewer"})
WRITE_AGENTS = frozenset({"software-implementer", "ui-design-engineer"})
AUDITOR_FORBIDDEN_TOOLS = frozenset(
    {"write_file", "edit_file", "run_command", "call_mcp_tool", "invoke_subagent"}
)

AGENTS_MAX_BYTES = 24_000
PLUGIN_RULES_MAX_BYTES = 8_000
VALID_PHASE_STATUSES = {"not_started", "in_progress", "implemented", "verified", "accepted"}
VALID_ARTIFACT_STATUSES = {"proposed", "implemented", "tested", "verified", "accepted"}
VALID_CAPABILITY_STATUSES = {
    "verified-operational",
    "active-connected",
    "installed-operational",
    "installed-sandbox-constrained",
    "registered-auth-unverified",
    "degraded",
    "unavailable",
}
VALID_PHASE_SLOTS = {
    "discover",
    "plan",
    "design",
    "implement",
    "polish",
    "verify",
    "audit",
    "handoff",
    "meta",
}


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


def parse_skill_frontmatter(skill_md: Path) -> tuple[dict[str, str], str | None]:
    """Extract top-level name and description from a SKILL.md YAML frontmatter block."""
    text = skill_md.read_text(encoding="utf-8").lstrip("\ufeff")
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, "Missing opening '---' YAML frontmatter delimiter"

    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return {}, "Missing closing '---' YAML frontmatter delimiter"

    fm_lines = lines[1:end_idx]
    parsed: dict[str, str] = {}
    i = 0
    while i < len(fm_lines):
        line = fm_lines[i]
        match = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
        if not match:
            i += 1
            continue
        key, value = match.group(1), match.group(2).strip()
        if value in {">-", ">", "|", "|-"}:
            collected: list[str] = []
            i += 1
            while i < len(fm_lines) and (fm_lines[i].startswith((" ", "\t")) or not fm_lines[i].strip()):
                if fm_lines[i].strip():
                    collected.append(fm_lines[i].strip())
                i += 1
            parsed[key] = " ".join(collected)
            continue
        parsed[key] = value.strip("\"'")
        i += 1
    return parsed, None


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


def _check_plain_markdown_rule(path: Path, max_bytes: int, label: str, report: ValidationReport) -> int:
    """Verify a plain-Markdown rule file has no YAML frontmatter and fits within max_bytes."""
    raw_bytes = path.read_bytes()
    text = raw_bytes.decode("utf-8")
    first_line = text.lstrip("\ufeff").splitlines()[0].strip() if text.strip() else ""
    report.check(
        f"{label} has no YAML frontmatter",
        first_line != "---",
        f"{label} must be plain Markdown without leading '---' frontmatter",
    )
    report.check(
        f"{label} within {max_bytes}-byte limit ({len(raw_bytes)} bytes)",
        len(raw_bytes) <= max_bytes,
        f"Size {len(raw_bytes)} exceeds {max_bytes}",
    )
    return len(raw_bytes)


def validate_required_files_and_rules(report: ValidationReport, active_phase: str) -> None:
    """Verify required files, rule constraints, skill frontmatter, and phase boundaries."""
    required = list(REQUIRED_E0_FILES)
    if active_phase != "E0":
        required.extend(REQUIRED_E1_FILES)
    if active_phase not in {"E0", "E1"}:
        required.extend(REQUIRED_E2_FILES)
    if active_phase not in {"E0", "E1", "E2"}:
        required.extend(REQUIRED_E3_FILES)
    if active_phase not in {"E0", "E1", "E2", "E3"}:
        required.extend(REQUIRED_E4_FILES)
    if active_phase not in {"E0", "E1", "E2", "E3", "E4"}:
        required.extend(REQUIRED_E5_FILES)
    if active_phase in {"E6", "E7"}:
        required.extend(REQUIRED_E6_FILES)

    missing_or_empty: list[str] = []
    for rel in required:
        target = ROOT / rel
        if not target.is_file() or target.stat().st_size == 0:
            missing_or_empty.append(rel)
    report.check(
        f"Required {active_phase} files present and non-empty",
        len(missing_or_empty) == 0,
        f"Missing or empty: {missing_or_empty}",
    )

    total_rule_bytes = 0
    agents_path = ROOT / "AGENTS.md"
    if agents_path.is_file():
        total_rule_bytes += _check_plain_markdown_rule(
            agents_path, AGENTS_MAX_BYTES, "AGENTS.md", report
        )

    plugin_rules_path = ROOT / "rules" / "AGENTS.md"
    if plugin_rules_path.is_file():
        total_rule_bytes += _check_plain_markdown_rule(
            plugin_rules_path, PLUGIN_RULES_MAX_BYTES, "rules/AGENTS.md", report
        )
        report.check(
            f"Combined AGENTS.md + rules/AGENTS.md within {AGENTS_MAX_BYTES}-byte cap ({total_rule_bytes} bytes)",
            total_rule_bytes <= AGENTS_MAX_BYTES,
            f"Combined size {total_rule_bytes} exceeds {AGENTS_MAX_BYTES}",
        )

    empty_dirs = [
        d
        for d in ("skills", "agents", "rules", "workflows", "hooks")
        if (ROOT / d).exists() and not any((ROOT / d).iterdir())
    ]
    report.check(
        "No empty placeholder plugin directories (skills/agents/rules/workflows/hooks)",
        len(empty_dirs) == 0,
        f"Empty directories found: {empty_dirs}",
    )

    if active_phase in {"E0", "E1"}:
        premature = [p for p in ("agents", "workflows", "hooks.json") if (ROOT / p).exists()]
        report.check(
            f"No premature E2-E4 components present in {active_phase}",
            len(premature) == 0,
            f"Premature paths found: {premature}",
        )
    elif active_phase == "E2":
        premature = [p for p in ("workflows", "hooks.json") if (ROOT / p).exists()]
        report.check(
            "No premature E3-E4 components present in E2",
            len(premature) == 0,
            f"Premature paths found: {premature}",
        )
    elif active_phase == "E3":
        premature = [p for p in ("hooks.json",) if (ROOT / p).exists()]
        report.check(
            "No premature E4 hooks.json present in E3",
            len(premature) == 0,
            f"Premature paths found: {premature}",
        )
    elif active_phase == "E4":
        premature_e5 = [p for p in ("skills/eos-handover", "skills/eos-audit") if (ROOT / p).exists()]
        report.check(
            "No premature E5 collaboration/audit skills present in E4",
            len(premature_e5) == 0,
            f"Premature E5 paths found: {premature_e5}",
        )

    skills_dir = ROOT / "skills"
    if skills_dir.is_dir():
        nested_skills = list(skills_dir.glob("*/*/SKILL.md"))
        report.check(
            "skills/ obeys Antigravity one-level scan depth",
            len(nested_skills) == 0,
            f"Too deeply nested skills: {[str(p.relative_to(ROOT)) for p in nested_skills]}",
        )
        bad_skills: list[str] = []
        for entry in sorted(skills_dir.iterdir()):
            if not entry.is_dir():
                bad_skills.append(f"Non-directory in skills/: {entry.name}")
                continue
            skill_md = entry / "SKILL.md"
            if not skill_md.is_file():
                bad_skills.append(f"Missing SKILL.md in skills/{entry.name}")
                continue
            fm, fm_err = parse_skill_frontmatter(skill_md)
            if fm_err:
                bad_skills.append(f"skills/{entry.name}: {fm_err}")
                continue
            sname = fm.get("name", "")
            sdesc = fm.get("description", "")
            if sname != entry.name or not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", sname):
                bad_skills.append(f"skills/{entry.name}: invalid/mismatched name {sname!r}")
            if not sdesc:
                bad_skills.append(f"skills/{entry.name}: empty description")
        report.check(
            "All skills/*/SKILL.md pass frontmatter and naming contract",
            len(bad_skills) == 0,
            "; ".join(bad_skills),
        )


def validate_routing_matrix(report: ValidationReport) -> None:
    """Validate schemas/routing-matrix.schema.json and routing-matrix.json integrity."""
    schema_path = ROOT / "schemas" / "routing-matrix.schema.json"
    matrix_path = ROOT / "skills" / "engineering-router" / "references" / "routing-matrix.json"
    if not schema_path.is_file() or not matrix_path.is_file():
        return

    schema_data, schema_err = load_json(schema_path)
    report.check(
        "routing-matrix.schema.json valid JSON",
        schema_err is None and isinstance(schema_data, dict),
        schema_err or "Expected JSON object",
    )

    matrix, matrix_err = load_json(matrix_path)
    report.check(
        "routing-matrix.json valid JSON",
        matrix_err is None and isinstance(matrix, dict),
        matrix_err or "Expected JSON object",
    )
    if matrix_err is not None or not isinstance(matrix, dict):
        return

    req_keys = schema_data.get("required", []) if isinstance(schema_data, dict) else []
    missing_keys = [k for k in req_keys if k not in matrix]
    report.check(
        "routing-matrix.json required top-level keys",
        len(missing_keys) == 0,
        f"Missing keys: {missing_keys}",
    )

    caps = matrix.get("capabilities", [])
    ids = [c.get("id") for c in caps if isinstance(c, dict)]
    unique_ids = set(ids)
    counts = {
        "skill": sum(1 for c in caps if isinstance(c, dict) and c.get("kind") == "skill"),
        "mcp": sum(1 for c in caps if isinstance(c, dict) and c.get("kind") == "mcp"),
        "subagent": sum(1 for c in caps if isinstance(c, dict) and c.get("kind") == "subagent"),
    }
    report.check(
        "routing-matrix.json indexes all 99 unique capabilities (92 skills + 3 MCPs + 4 subagents)",
        len(ids) == 99
        and len(unique_ids) == 99
        and counts == {"skill": 92, "mcp": 3, "subagent": 4},
        f"Observed counts={counts}, total={len(ids)}, unique={len(unique_ids)}",
    )

    intent_ids = {i.get("id") for i in matrix.get("intents", []) if isinstance(i, dict)}
    stack_ids = {s.get("id") for s in matrix.get("stacks", []) if isinstance(s, dict)}
    bad_refs: list[str] = []

    for cap in caps:
        if not isinstance(cap, dict):
            continue
        cid = cap.get("id", "<unknown>")
        if cap.get("status") not in VALID_CAPABILITY_STATUSES:
            bad_refs.append(f"{cid}: bad status {cap.get('status')!r}")
        if cap.get("phaseSlot") not in VALID_PHASE_SLOTS:
            bad_refs.append(f"{cid}: bad phaseSlot {cap.get('phaseSlot')!r}")
        for iid in cap.get("intents", []):
            if iid not in intent_ids:
                bad_refs.append(f"{cid}: unknown intent {iid!r}")
        for sid in cap.get("stacks", []):
            if sid not in stack_ids:
                bad_refs.append(f"{cid}: unknown stack {sid!r}")
        for pre in cap.get("requiresBefore", []):
            if pre not in unique_ids:
                bad_refs.append(f"{cid}: unknown prerequisite {pre!r}")
        fb = cap.get("fallback")
        if fb is not None:
            if not isinstance(fb, dict) or fb.get("targetId") not in unique_ids:
                bad_refs.append(f"{cid}: invalid fallback {fb!r}")

    for rule in matrix.get("conflictRules", []):
        rid = rule.get("id", "<unknown>")
        for cid in rule.get("preferred", []) + rule.get("suppressedOrDeferred", []):
            if cid not in unique_ids:
                bad_refs.append(f"{rid}: unknown capability {cid!r}")

    for pipe in matrix.get("pipelines", []):
        pid = pipe.get("id", "<unknown>")
        for iid in pipe.get("triggerIntents", []):
            if iid not in intent_ids:
                bad_refs.append(f"{pid}: unknown intent {iid!r}")
        for ph in pipe.get("orderedPhases", []):
            for cid in ph.get("capabilities", []):
                if cid not in unique_ids:
                    bad_refs.append(f"{pid}: unknown capability {cid!r}")

    report.check(
        "routing-matrix.json cross-references and statuses valid",
        len(bad_refs) == 0,
        "; ".join(bad_refs),
    )

    cap_map = {c["id"]: c for c in caps if isinstance(c, dict) and "id" in c}
    state_dfs: dict[str, int] = {}
    cycle_err = ""

    def visit(cid: str, stack: list[str]) -> bool:
        nonlocal cycle_err
        state_dfs[cid] = 1
        stack.append(cid)
        for pre in cap_map[cid].get("requiresBefore", []):
            if pre not in cap_map:
                continue
            st = state_dfs.get(pre, 0)
            if st == 1:
                cycle_err = " -> ".join(stack[stack.index(pre) :] + [pre])
                return False
            if st == 0 and not visit(pre, stack):
                return False
        stack.pop()
        state_dfs[cid] = 2
        return True

    dag_ok = all(visit(cid, []) for cid in sorted(cap_map) if state_dfs.get(cid, 0) == 0)
    report.check(
        "routing-matrix.json prerequisite graph is acyclic (DAG)",
        dag_ok,
        f"Cycle detected: {cycle_err}",
    )


def validate_continuation_state(report: ValidationReport) -> str:
    """Validate CONTINUATION_STATE.json against schema rules and return active phase ID."""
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
        return "E0"

    required_keys = schema_data.get("required", []) if isinstance(schema_data, dict) else []
    missing_keys = [k for k in required_keys if k not in state]
    report.check(
        "CONTINUATION_STATE.json required top-level keys",
        len(missing_keys) == 0,
        f"Missing keys: {missing_keys}",
    )

    current_phase = state.get("currentPhase", {})
    active_phase_id = current_phase.get("id", "E0") if isinstance(current_phase, dict) else "E0"
    active_idx = int(active_phase_id[1:]) if re.fullmatch(r"E[0-7]", str(active_phase_id)) else -1
    report.check(
        "CONTINUATION_STATE currentPhase valid",
        isinstance(current_phase, dict)
        and active_idx >= 0
        and current_phase.get("status") in VALID_PHASE_STATUSES,
        f"Unexpected currentPhase: {current_phase!r}",
    )

    if "checkpoints" in state:
        ckpt = state.get("checkpoints", {})
        pub = ckpt.get("published", {}) if isinstance(ckpt, dict) else {}
        remote_published = pub.get("remotePublished") if isinstance(pub, dict) else None
        remote_url = pub.get("remoteUrl") if isinstance(pub, dict) else None
        visibility = pub.get("visibility") if isinstance(pub, dict) else None
        globally_installed = ckpt.get("globallyInstalled") if isinstance(ckpt, dict) else None
        valid_remote = (
            isinstance(remote_published, bool)
            and (
                not remote_published
                or (
                    isinstance(remote_url, str)
                    and remote_url.startswith("https://github.com/")
                    and visibility in {"public", "private"}
                )
            )
        )
        global_install_ok = (
            globally_installed is False if active_idx < 6 else isinstance(globally_installed, bool)
        )
        report.check(
            "CONTINUATION_STATE respects global-install phase gate and remote metadata guardrails",
            isinstance(ckpt, dict) and global_install_ok and valid_remote,
            f"Unexpected checkpoint flags: {ckpt!r}",
        )
        recorded_sha = state.get("integrity", {}).get("canonicalSha256")
        payload_no_int = {k: v for k, v in state.items() if k != "integrity"}
        computed_sha = hashlib.sha256(
            json.dumps(payload_no_int, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
        ).hexdigest()
        report.check(
            "CONTINUATION_STATE v2.0.0 canonicalSha256 integrity valid",
            recorded_sha == computed_sha,
            f"Expected {computed_sha}, got {recorded_sha}",
        )
    else:
        git_info = state.get("git", {})
        remote_published = git_info.get("remotePublished") if isinstance(git_info, dict) else None
        remote_url = git_info.get("remoteUrl") if isinstance(git_info, dict) else None
        visibility = git_info.get("visibility") if isinstance(git_info, dict) else None
        valid_remote = (
            isinstance(remote_published, bool)
            and (
                not remote_published
                or (
                    isinstance(remote_url, str)
                    and remote_url.startswith("https://github.com/")
                    and visibility in {"public", "private"}
                )
            )
        )
        report.check(
            "CONTINUATION_STATE respects no-global-install and remote metadata guardrails",
            isinstance(git_info, dict)
            and git_info.get("globallyInstalled") is False
            and valid_remote,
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
        pid = phase.get("id", "")
        p_idx = int(pid[1:]) if re.fullmatch(r"E[0-7]", str(pid)) else 99
        pstatus = phase.get("status")
        if p_idx > active_idx and pstatus != "not_started":
            premature.append(f"{pid}={pstatus}")
        for pkg in phase.get("packages", []):
            if not isinstance(pkg, dict):
                continue
            if p_idx > active_idx and pkg.get("status") != "not_started":
                premature.append(f"{pkg.get('id')}={pkg.get('status')}")
    report.check(
        f"Phases after {active_phase_id} strictly marked not_started (no inflated progress)",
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
    return str(active_phase_id)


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


def parse_agent_frontmatter(agent_md: Path) -> tuple[dict[str, Any], str | None]:
    """Parse YAML frontmatter (scalars, folded blocks, inline lists, and block lists) from agents/<name>.md."""
    text = agent_md.read_text(encoding="utf-8").lstrip("\ufeff")
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, "Missing opening '---' YAML frontmatter delimiter"

    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return {}, "Missing closing '---' YAML frontmatter delimiter"

    fm_lines = lines[1:end_idx]
    parsed: dict[str, Any] = {}
    i = 0
    while i < len(fm_lines):
        line = fm_lines[i]
        match = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
        if not match:
            i += 1
            continue
        key, value = match.group(1), match.group(2).strip()
        if value in {">-", ">", "|", "|-"}:
            collected: list[str] = []
            i += 1
            while i < len(fm_lines) and (fm_lines[i].startswith((" ", "\t")) or not fm_lines[i].strip()):
                if fm_lines[i].strip():
                    collected.append(fm_lines[i].strip())
                i += 1
            parsed[key] = " ".join(collected)
            continue
        if value == "":
            items: list[str] = []
            i += 1
            while i < len(fm_lines):
                item_match = re.match(r"^\s+-\s+(.+?)\s*$", fm_lines[i])
                if not item_match:
                    break
                items.append(item_match.group(1).strip("\"'"))
                i += 1
            parsed[key] = items
            continue
        if value.startswith("[") and value.endswith("]"):
            inner = value[1:-1].strip()
            parsed[key] = (
                [part.strip().strip("\"'") for part in inner.split(",") if part.strip()]
                if inner
                else []
            )
            i += 1
            continue
        if value in {"true", "false"}:
            parsed[key] = value == "true"
        else:
            parsed[key] = value.strip("\"'")
        i += 1
    return parsed, None


def validate_agents(report: ValidationReport) -> None:
    """Validate schemas/agent-frontmatter.schema.json and agents/*.md contracts."""
    agents_dir = ROOT / "agents"
    if not agents_dir.is_dir():
        return

    schema_path = ROOT / "schemas" / "agent-frontmatter.schema.json"
    schema_data, schema_err = load_json(schema_path)
    report.check(
        "agent-frontmatter.schema.json valid JSON",
        schema_err is None and isinstance(schema_data, dict),
        schema_err or "Expected JSON object",
    )
    if not isinstance(schema_data, dict):
        return

    nested = list(agents_dir.glob("*/*.md"))
    report.check(
        "agents/ obeys Antigravity one-level scan depth",
        len(nested) == 0,
        f"Too deeply nested agent files: {[str(p.relative_to(ROOT)) for p in nested]}",
    )

    allowed_keys = set(schema_data.get("properties", {}).keys())
    required_keys = schema_data.get("required", [])
    valid_models = set(schema_data["properties"]["model"]["enum"])
    valid_policies = set(schema_data["properties"]["commandExecutionPolicy"]["enum"])

    errors: list[str] = []
    auditor_ok = False
    tiers_ok = True
    portable_bodies_ok = True

    agent_files = sorted(agents_dir.glob("*.md"))
    for agent_md in agent_files:
        fm, err = parse_agent_frontmatter(agent_md)
        rel = str(agent_md.relative_to(ROOT))
        if err:
            errors.append(f"{rel}: {err}")
            continue
        missing = [k for k in required_keys if k not in fm]
        unknown = sorted(set(fm.keys()) - allowed_keys)
        if missing or unknown:
            errors.append(f"{rel}: missing={missing}, unknown={unknown}")
            continue
        if fm["name"] != agent_md.stem or not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", str(fm["name"])):
            errors.append(f"{rel}: mismatched/invalid name {fm['name']!r}")
        if not isinstance(fm["description"], str) or len(fm["description"]) < 10:
            errors.append(f"{rel}: invalid description")
        if fm["model"] not in valid_models:
            errors.append(f"{rel}: invalid model {fm['model']!r}")
        if fm["commandExecutionPolicy"] not in valid_policies:
            errors.append(f"{rel}: invalid commandExecutionPolicy {fm['commandExecutionPolicy']!r}")
        tools = fm.get("tools")
        if not isinstance(tools, list) or not tools:
            errors.append(f"{rel}: tools must be non-empty list")
            continue
        unknown_tools = [t for t in tools if t not in VERIFIED_AGENT_TOOLS]
        if unknown_tools:
            errors.append(f"{rel}: unverified/unmapped tools {unknown_tools}")
        for spath in fm.get("skills", []):
            if not (ROOT / spath / "SKILL.md").is_file():
                errors.append(f"{rel}: missing skill path {spath!r}")

        body = agent_md.read_text(encoding="utf-8").split("---", 2)[2]
        if "skills/engineering-router/" in body:
            portable_bodies_ok = False
            errors.append(f"{rel}: body uses CWD-relative skills/engineering-router/ path")

        name = fm["name"]
        tool_set = set(tools)
        if name in STRICT_READ_ONLY_AGENTS:
            if (
                tool_set != {"read_file", "send_message"}
                or fm["commandExecutionPolicy"] != "off"
                or fm.get("inheritMcp") is not False
            ):
                tiers_ok = False
                errors.append(f"{rel}: violates Tier 1 strict read-only boundary")
        elif name in NON_EDITING_MCP_AGENTS:
            if (
                fm["commandExecutionPolicy"] != "off"
                or fm.get("inheritMcp") is not True
                or any(t in tool_set for t in ("write_file", "edit_file", "run_command"))
            ):
                tiers_ok = False
                errors.append(f"{rel}: violates Tier 2 no-edit/no-shell boundary")
        elif name in SANDBOXED_VERIFICATION_AGENTS:
            if (
                fm["commandExecutionPolicy"] != "sandbox"
                or fm.get("inheritMcp") is not False
                or any(t in tool_set for t in ("write_file", "edit_file", "call_mcp_tool"))
            ):
                tiers_ok = False
                errors.append(f"{rel}: violates Tier 3 behaviourally non-editing sandboxed boundary")
        elif name in WRITE_AGENTS:
            if fm["commandExecutionPolicy"] != "sandbox" or not {"write_file", "edit_file"}.issubset(
                tool_set
            ):
                tiers_ok = False
                errors.append(f"{rel}: violates Tier 4 sandboxed implementer boundary")
        else:
            tiers_ok = False
            errors.append(f"{rel}: unassigned permission tier")

        if name == "acceptance-auditor":
            auditor_ok = (
                fm["commandExecutionPolicy"] == "off"
                and fm.get("inheritMcp") is False
                and not any(t in tools for t in AUDITOR_FORBIDDEN_TOOLS)
                and tool_set == {"read_file", "send_message"}
            )

    report.check(
        f"All {len(agent_files)} agents/*.md satisfy schema, tool allowlist, and one-level scan",
        len(agent_files) == 7 and len(errors) == 0,
        "; ".join(errors),
    )
    report.check(
        "All 4 agent permission tiers strictly enforced (read-only vs sandboxed reviewer vs implementer)",
        tiers_ok,
        "Agent permission tier boundary violated",
    )
    report.check(
        "Agent prompt bodies avoid CWD-relative skills/engineering-router/ paths",
        portable_bodies_ok,
        "Workspace-relative router path found in agent body",
    )
    report.check(
        "acceptance-auditor enforces strict read-only independence (no write/edit/shell/MCP tools)",
        auditor_ok,
        "acceptance-auditor tool or execution policy isolation violated",
    )


def validate_markdown_links(report: ValidationReport) -> None:
    """Verify all relative Markdown file links resolve inside the repository."""
    md_files = [ROOT / "README.md", ROOT / "AGENTS.md", ROOT / "START_HERE.md"]
    md_files.extend(sorted((ROOT / "docs").rglob("*.md")))
    if (ROOT / "rules" / "AGENTS.md").is_file():
        md_files.append(ROOT / "rules" / "AGENTS.md")
    if (ROOT / "skills").is_dir():
        md_files.extend(sorted((ROOT / "skills").glob("*/SKILL.md")))
        md_files.extend(sorted((ROOT / "skills").glob("*/references/*.md")))
    if (ROOT / "agents").is_dir():
        md_files.extend(sorted((ROOT / "agents").glob("*.md")))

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
    """Ensure repository Python/automation scripts contain no POSIX-only dependencies."""
    bad_scripts: list[str] = []
    disallowed_pattern = re.compile(r"(^#!/.*\b(ba)?sh\b|\b(python3|jq)\b)", re.MULTILINE)
    candidate_files: list[Path] = []
    candidate_files.extend(sorted((ROOT / "scripts").glob("*")))
    if (ROOT / "skills").is_dir():
        candidate_files.extend(sorted((ROOT / "skills").glob("*/scripts/*.py")))
    if (ROOT / "workflows").is_dir():
        candidate_files.extend(sorted((ROOT / "workflows").glob("*.py")))
    if (ROOT / "hooks").is_dir():
        candidate_files.extend(sorted((ROOT / "hooks").glob("*.py")))
    if (ROOT / "tests").is_dir():
        candidate_files.extend(sorted((ROOT / "tests").glob("*.py")))

    self_path = Path(__file__).resolve()
    for script in candidate_files:
        if not script.is_file() or script.resolve() == self_path:
            continue
        content = script.read_text(encoding="utf-8")
        # Ignore explanatory string literals/doc comments only if needed; check code lines strictly.
        if script.suffix == ".py":
            code_lines = [
                ln for ln in content.splitlines()
                if not ln.lstrip().startswith("#") and "LIM-003" not in ln
            ]
            content_to_check = "\n".join(code_lines)
        else:
            content_to_check = content
        if disallowed_pattern.search(content_to_check):
            bad_scripts.append(str(script.relative_to(ROOT)))

    report.check(
        "Repository scripts avoid POSIX-only shebangs/python3/jq dependencies",
        len(bad_scripts) == 0,
        f"Non-Windows-safe scripts: {bad_scripts}",
    )


def validate_no_local_paths(report: ValidationReport) -> None:
    """Verify no machine-specific local paths or recovery artifact references leak into tracked files."""
    local_path_re = re.compile(
        r"(?:[A-Za-z]:[/\\]+Users[/\\]+|file:///+[A-Za-z]:/|\.gemini[/\\]+antigravity[/\\]+brain[/\\]+|transcript(?:_full)?\.jsonl)",
        re.IGNORECASE,
    )
    self_path = Path(__file__).resolve()
    offenders: list[str] = []
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file() or ".git" in path.parts or "__pycache__" in path.parts:
            continue
        if path.resolve() == self_path or path.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp", ".pyc"}:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for idx, line in enumerate(text.splitlines(), 1):
            if local_path_re.search(line):
                offenders.append(f"{path.relative_to(ROOT)}:{idx}")
    report.check(
        "Repository contains zero machine-specific local paths or recovery artifact leaks",
        len(offenders) == 0,
        f"Sensitive local references found: {offenders}",
    )


def validate_workflows(report: ValidationReport) -> None:
    """Validate schemas/workflow-output.schema.json and workflows/*.py self-containment."""
    workflows_dir = ROOT / "workflows"
    if not workflows_dir.is_dir():
        return

    schema_path = ROOT / "schemas" / "workflow-output.schema.json"
    schema_data, schema_err = load_json(schema_path)
    report.check(
        "workflow-output.schema.json valid JSON",
        schema_err is None and isinstance(schema_data, dict),
        schema_err or "Expected JSON object",
    )

    stdlib = set(sys.stdlib_module_names)
    errors: list[str] = []
    wf_files = sorted(workflows_dir.glob("*.py"))
    for wf in wf_files:
        rel = str(wf.relative_to(ROOT))
        src = wf.read_text(encoding="utf-8")
        try:
            compile(src, str(wf), "exec", flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)
            tree = ast.parse(src, mode="exec")
        except SyntaxError as exc:
            errors.append(f"{rel}: SyntaxError {exc}")
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    top = alias.name.split(".")[0]
                    if top not in stdlib:
                        errors.append(f"{rel}: non-stdlib import {top!r}")
            elif isinstance(node, ast.ImportFrom):
                top = (node.module or "").split(".")[0]
                if node.level != 0 or top not in stdlib:
                    errors.append(f"{rel}: local/non-stdlib import from {node.module!r}")

    report.check(
        f"All {len(wf_files)} workflows/*.py compile with top-level await and stdlib-only imports",
        len(wf_files) == 4 and len(errors) == 0,
        "; ".join(errors),
    )


def validate_hooks(report: ValidationReport) -> None:
    """Validate root hooks.json against Antigravity hooks.md and Windows command hygiene."""
    hooks_path = ROOT / "hooks.json"
    if not hooks_path.is_file():
        return
    data, err = load_json(hooks_path)
    report.check("hooks.json valid JSON", err is None and isinstance(data, dict), err or "Expected JSON object")
    if not isinstance(data, dict):
        return

    allowed_hook_keys = {"enabled", "SessionStart", "PreToolUse", "PostToolUse", "PreInvocation", "PostInvocation", "Stop"}
    grouped_events = {"PreToolUse", "PostToolUse"}
    flat_events = {"SessionStart", "PreInvocation", "PostInvocation", "Stop"}
    errors: list[str] = []

    for hname, hcfg in data.items():
        if not isinstance(hcfg, dict):
            errors.append(f"{hname}: expected object")
            continue
        bad_keys = sorted(set(hcfg.keys()) - allowed_hook_keys)
        if bad_keys:
            errors.append(f"{hname}: unsupported keys {bad_keys}")
        for ev in grouped_events & set(hcfg.keys()):
            groups = hcfg[ev]
            if not isinstance(groups, list) or not groups:
                errors.append(f"{hname}.{ev}: must be non-empty list")
                continue
            for g in groups:
                if not isinstance(g, dict) or "matcher" not in g or not isinstance(g.get("hooks"), list):
                    errors.append(f"{hname}.{ev}: group requires matcher and hooks list")
                    continue
                for h in g["hooks"]:
                    cmd = str(h.get("command", ""))
                    if not cmd.startswith("python ") or any(bad in cmd for bad in ("bash", "python3", "jq", ".sh")):
                        errors.append(f"{hname}.{ev}: non-Windows-safe command {cmd!r}")
        for ev in flat_events & set(hcfg.keys()):
            handlers = hcfg[ev]
            if not isinstance(handlers, list) or not handlers:
                errors.append(f"{hname}.{ev}: must be non-empty flat list")
                continue
            for h in handlers:
                if not isinstance(h, dict) or "matcher" in h or "hooks" in h:
                    errors.append(f"{hname}.{ev}: flat event must contain handler objects directly")
                    continue
                cmd = str(h.get("command", ""))
                if not cmd.startswith("python ") or any(bad in cmd for bad in ("bash", "python3", "jq", ".sh")):
                    errors.append(f"{hname}.{ev}: non-Windows-safe command {cmd!r}")

    report.check(
        "hooks.json obeys Antigravity event contracts and Windows-native python commands",
        len(errors) == 0,
        "; ".join(errors),
    )


def validate_handover_schema(report: ValidationReport) -> None:
    """Validate schemas/handover-packet.schema.json E5 handover contract when present."""
    schema_path = ROOT / "schemas" / "handover-packet.schema.json"
    if not schema_path.is_file():
        return
    data, err = load_json(schema_path)
    report.check(
        "handover-packet.schema.json valid JSON",
        err is None and isinstance(data, dict),
        err or "Expected JSON object",
    )
    if not isinstance(data, dict):
        return
    props = data.get("properties", {})
    auth_props = props.get("authorizationBoundaries", {}).get("properties", {})
    trust_props = props.get("trustMetadata", {}).get("properties", {})
    ok = (
        data.get("additionalProperties") is False
        and auth_props.get("selfGrantProhibited", {}).get("const") is True
        and auth_props.get("humanSignOffRequiredForAcceptance", {}).get("const") is True
        and trust_props.get("untrustedUntilValidated", {}).get("const") is True
        and trust_props.get("directRealTimeAiToAi", {}).get("const") is False
    )
    report.check(
        "handover-packet.schema.json enforces strict trust and non-escalation constants",
        ok,
        "Missing strict additionalProperties or non-escalation const flags",
    )


def main() -> int:
    report = ValidationReport()
    validate_plugin_manifest(report)
    active_phase = validate_continuation_state(report)
    validate_required_files_and_rules(report, active_phase)
    validate_routing_matrix(report)
    validate_agents(report)
    validate_workflows(report)
    validate_hooks(report)
    validate_handover_schema(report)
    validate_markdown_links(report)
    validate_windows_script_hygiene(report)
    validate_no_local_paths(report)
    return report.render()


if __name__ == "__main__":
    sys.exit(main())
