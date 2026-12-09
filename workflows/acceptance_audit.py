"""E3.4 Independent Read-Only Acceptance Audit & Release-Readiness Workflow.

Combines deterministic Python security/disclosure/regression scanning with
independent read-only review agents (type_name="research", zero edit rights),
normalizing scanned paths so portable output never leaks local host paths.
"""

from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path
from typing import Any

FRAMEWORK_VERSION = "0.5.0"
DEFAULT_DEADLINE_SEC = 300.0
GOVERNANCE_CANDIDATES = ("AGENTS.md", "GEMINI.md", "START_HERE.md", "CONTINUATION_STATE.json")
LOCAL_LEAK_RE = re.compile(
    r"(?:[A-Za-z]:[/\\]Users[/\\]|file:///+[A-Za-z]:/|\.gemini[/\\]antigravity[/\\]brain[/\\]|transcript(?:_full)?\.jsonl)",
    re.IGNORECASE,
)
SECRET_RE = re.compile(
    r"(?:ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AIza[0-9A-Za-z\-_]{20,}|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|sk-[A-Za-z0-9]{20,})"
)
WEAK_TEST_RE = re.compile(
    r"(?:assertTrue\(\s*True\s*\)|assertEqual\(\s*1\s*,\s*1\s*\)|self\.skipTest\(|^\s*assert\s+True\b)",
    re.MULTILINE,
)


def _detect_workspace_root(cfg: dict[str, Any]) -> Path:
    explicit = cfg.get("workspace_root")
    if isinstance(explicit, str) and explicit.strip():
        return Path(explicit).resolve()
    ws = globals().get("WORKSPACES", ())
    if ws:
        return Path(str(ws[0])).resolve()
    return Path(os.getcwd()).resolve()


def _resolve_repository_identity(workspace: Path, cfg: dict[str, Any]) -> str:
    explicit = cfg.get("repository_identity")
    if isinstance(explicit, str) and explicit.strip():
        return explicit.strip()
    state_path = workspace / "CONTINUATION_STATE.json"
    if state_path.is_file():
        try:
            data = json.loads(state_path.read_text(encoding="utf-8"))
            rid = data.get("repositoryIdentity", {}).get("id")
            if isinstance(rid, str) and rid.strip():
                return rid.strip()
            rurl = data.get("git", {}).get("remoteUrl")
            if isinstance(rurl, str) and "github.com/" in rurl:
                return rurl.split("github.com/", 1)[1].rstrip("/").removesuffix(".git")
            pname = data.get("project", {}).get("name")
            if isinstance(pname, str) and pname.strip():
                return f"repo:{pname.strip()}"
        except (OSError, json.JSONDecodeError, AttributeError):
            pass
    return f"repo:{workspace.name}"


def _portable_label(workspace: Path, fpath: Path) -> str:
    """Convert any filesystem path to a portable repo-relative POSIX label."""
    ws_real = os.path.realpath(str(workspace))
    file_real = os.path.realpath(str(fpath))
    try:
        rel = Path(file_real).relative_to(Path(ws_real))
        return rel.as_posix()
    except ValueError:
        return f"<external>/{fpath.name}"


def deterministic_scan(
    workspace: Path,
    target_paths: list[str],
    check_public_disclosure: bool = True,
) -> dict[str, Any]:
    """Inspect target paths deterministically with portable finding file labels."""
    scanned_files: list[str] = []
    findings: list[dict[str, str]] = []

    for raw in target_paths:
        p = Path(raw)
        candidate = p if p.is_absolute() else (workspace / p)
        if not candidate.exists():
            findings.append(
                {
                    "severity": "High",
                    "rule": "missing_target_path",
                    "file": p.name if p.is_absolute() else str(raw).replace("\\", "/"),
                    "detail": "Audit target does not exist",
                }
            )
            continue

        files = [candidate] if candidate.is_file() else sorted(f for f in candidate.rglob("*") if f.is_file())
        for fpath in files:
            if ".git" in fpath.parts or "__pycache__" in fpath.parts:
                continue
            label = _portable_label(workspace, fpath)
            scanned_files.append(label)
            text = fpath.read_text(encoding="utf-8", errors="ignore")
            is_validator = fpath.name in {"validate_plugin.py", "acceptance_audit.py", "test_e3_workflows.py", "eos_continuity.py"}

            if check_public_disclosure and not is_validator:
                if LOCAL_LEAK_RE.search(text):
                    findings.append(
                        {
                            "severity": "High",
                            "rule": "local_path_or_recovery_leak",
                            "file": label,
                            "detail": "Machine-specific local path or recovery artifact reference detected",
                        }
                    )
                if SECRET_RE.search(text):
                    findings.append(
                        {
                            "severity": "Critical",
                            "rule": "credential_secret_leak",
                            "file": label,
                            "detail": "Potential secret token or private key material detected",
                        }
                    )

            if not is_validator and (fpath.suffix == ".py" and ("test" in fpath.name.lower() or "tests" in fpath.parts)):
                if WEAK_TEST_RE.search(text):
                    findings.append(
                        {
                            "severity": "High",
                            "rule": "weakened_test_assertion",
                            "file": label,
                            "detail": "Trivial tautology assertion or unconditional skip detected in test file",
                        }
                    )

    return {"scannedCount": len(scanned_files), "findings": findings}


async def execute_workflow(workflow_args: dict[str, Any] | None = None) -> dict[str, Any]:
    """Run deterministic security/regression scan followed by independent read-only audit agents."""
    cfg = workflow_args or {}
    workspace = _detect_workspace_root(cfg)
    repo_identity = _resolve_repository_identity(workspace, cfg)
    governance = [name for name in GOVERNANCE_CANDIDATES if (workspace / name).is_file()]
    raw_targets = cfg.get("target_paths", ["plugin.json", "AGENTS.md"])
    target_paths = [str(p) for p in raw_targets] if isinstance(raw_targets, list) and raw_targets else ["plugin.json"]
    portable_targets = [
        _portable_label(workspace, Path(p) if Path(p).is_absolute() else (workspace / p))
        for p in target_paths
    ]
    criteria = cfg.get("acceptance_criteria", [])
    check_disclosure = bool(cfg.get("check_public_disclosure", True))
    model = str(cfg.get("model", "flash"))
    audit_agent_type = str(cfg.get("audit_agent_type", "research"))
    deadline_sec = max(0.0, float(cfg.get("deadline_sec", DEFAULT_DEADLINE_SEC)))
    deadline_at = time.monotonic() + deadline_sec

    phase("Audit Pre-Scan & Trust-Boundary Check")
    scan = deterministic_scan(workspace, target_paths, check_public_disclosure=check_disclosure)
    log(f"Deterministic scan ({repo_identity}): {scan['scannedCount']} files, {len(scan['findings'])} deterministic finding(s)")

    stages_executed = ["deterministic-scan"]
    stages_skipped: list[dict[str, str]] = []
    limitations = [
        "Audit runs with built-in read-only 'research' runtime agent type because workspace plugin agents/*.md require global registration (E3.1)"
    ]

    if time.monotonic() >= deadline_at:
        blocked = {
            "schemaVersion": "1.1.0",
            "workflowId": "acceptance_audit",
            "frameworkVersion": FRAMEWORK_VERSION,
            "repositoryIdentity": repo_identity,
            "localRuntimeMetadata": {
                "localOnly": True,
                "publicationSafe": False,
                "cwdBasename": workspace.name,
            },
            "complexity": "standard" if len(target_paths) > 1 else "focused",
            "governanceDetected": governance,
            "routedCapabilities": ["differential-review", "verification-before-completion"],
            "stagesExecuted": stages_executed,
            "stagesSkipped": [{"stage": "independent-audit", "reason": "workflow_deadline_exceeded"}],
            "retriesUsed": 0,
            "verificationTier": "deterministic_scan_plus_agent",
            "evidence": [f"deterministic_files_scanned:{scan['scannedCount']}", "halted:workflow_deadline_exceeded"],
            "limitations": limitations,
            "status": "blocked",
            "result": {
                "verdict": "FAIL",
                "haltedReason": "workflow_deadline_exceeded",
                "deterministicFindings": scan["findings"],
                "reviews": [],
                "allFindings": scan["findings"],
            },
        }
        print(json.dumps(blocked, indent=2))
        return blocked

    phase("Independent Read-Only Audit")
    crit_summary = json.dumps(criteria) if criteria else "General release hygiene and integrity"
    agent_schema = {
        "type": "object",
        "properties": {
            "verdict": {"type": "string", "enum": ["PASS", "CONDITIONAL", "FAIL"]},
            "checkedItems": {"type": "array", "items": {"type": "string"}},
            "findings": {"type": "array", "items": {"type": "string"}},
            "limitations": {"type": "array", "items": {"type": "string"}},
        },
        "required": ["verdict", "checkedItems", "findings", "limitations"],
    }

    if len(target_paths) > 1:
        stages_executed.extend(["security-disclosure-review", "acceptance-criteria-audit"])
        reviews = await parallel(
            ["security-hygiene", "acceptance-evidence"],
            lambda angle: agent(
                (
                    f"Role: Independent Read-Only Auditor ({angle}). Repository: {repo_identity}. Never modify files.\n"
                    f"Target labels: {portable_targets}\n"
                    f"Target paths to read: {target_paths}\n"
                    f"Deterministic scan findings: {json.dumps(scan['findings'])}\n"
                    f"Acceptance criteria: {crit_summary}\n"
                    "Inspect files via read_file. Use portable repo-relative paths in your output. Report FAIL if Critical/High findings exist or acceptance evidence is missing. Call finish."
                ),
                schema=agent_schema,
                role=f"Audit {angle}",
                type_name=audit_agent_type,
                workspace="inherit",
                model=model,
            ),
        )
    else:
        stages_executed.append("acceptance-criteria-audit")
        stages_skipped.append(
            {"stage": "parallel-security-split", "reason": "Single target path; combined focused audit suffices"}
        )
        single = await agent(
            (
                f"Role: Independent Read-Only Auditor. Repository: {repo_identity}. Never modify files.\n"
                f"Target labels: {portable_targets}\n"
                f"Target paths to read: {target_paths}\n"
                f"Deterministic scan findings: {json.dumps(scan['findings'])}\n"
                f"Acceptance criteria: {crit_summary}\n"
                "Inspect target via read_file. Use portable repo-relative paths in your output. Report FAIL if Critical/High findings exist or criteria fail. Call finish."
            ),
            schema=agent_schema,
            role="Focused Audit",
            type_name=audit_agent_type,
            workspace="inherit",
            model=model,
        )
        reviews = [single]

    high_or_critical = [f for f in scan["findings"] if f["severity"] in {"Critical", "High"}]
    agent_verdicts = [str(r.get("verdict", "FAIL")).upper() for r in reviews]

    if high_or_critical or "FAIL" in agent_verdicts:
        final_verdict = "FAIL"
        status = "failed"
    elif "CONDITIONAL" in agent_verdicts:
        final_verdict = "CONDITIONAL"
        status = "conditional"
    else:
        final_verdict = "PASS"
        status = "passed"

    all_findings = list(scan["findings"])
    for r in reviews:
        for ftxt in r.get("findings", []):
            all_findings.append({"severity": "Reported", "rule": "agent_audit", "file": "", "detail": str(ftxt)})
        limitations.extend(str(lim) for lim in r.get("limitations", []))

    output = {
        "schemaVersion": "1.1.0",
        "workflowId": "acceptance_audit",
        "frameworkVersion": FRAMEWORK_VERSION,
        "repositoryIdentity": repo_identity,
        "localRuntimeMetadata": {
            "localOnly": True,
            "publicationSafe": False,
            "cwdBasename": workspace.name,
        },
        "complexity": "standard" if len(target_paths) > 1 else "focused",
        "governanceDetected": governance,
        "routedCapabilities": ["differential-review", "verification-before-completion"],
        "stagesExecuted": stages_executed,
        "stagesSkipped": stages_skipped,
        "retriesUsed": 0,
        "verificationTier": "deterministic_scan_plus_agent",
        "evidence": [
            f"deterministic_files_scanned:{scan['scannedCount']}",
            f"deterministic_high_critical:{len(high_or_critical)}",
            f"agent_verdicts:{agent_verdicts}",
        ],
        "limitations": sorted(set(limitations)),
        "status": status,
        "result": {
            "verdict": final_verdict,
            "deterministicFindings": scan["findings"],
            "reviews": reviews,
            "allFindings": all_findings,
        },
    }
    print(json.dumps(output, indent=2))
    return output


if "phase" in globals() and "agent" in globals():
    await execute_workflow(args if "args" in globals() else {})
