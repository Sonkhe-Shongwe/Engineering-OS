"""Windows-native Universal Continuation Protocol (v2.0.0) CLI and API for Engineering-OS.

Supports non-destructive existing-repository adoption, v1.0.0 -> v2.0.0 schema
migration, multi-project isolation, stale-evidence invalidation tied to sourceTreeSha256,
optimistic concurrency checks, atomic writes, and interruption recovery.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any

FRAMEWORK_VERSION = "0.5.0"
MIN_COMPATIBLE_FRAMEWORK_VERSION = "0.5.0"
SCHEMA_VERSION = "2.0.0"
PLUGIN_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_STATE_FILE = "CONTINUATION_STATE.json"
LOCAL_LEAK_RE = re.compile(
    r"(?:[A-Za-z]:[/\\]Users[/\\]|file:///+[A-Za-z]:/|\.gemini[/\\]antigravity[/\\]brain[/\\]|transcript(?:_full)?\.jsonl)",
    re.IGNORECASE,
)
GOVERNANCE_FILES = ("AGENTS.md", "GEMINI.md", "START_HERE.md", "CLAUDE.md")


def _now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _parse_semver(ver: str) -> tuple[int, int, int]:
    parts = ver.strip().split(".")
    if len(parts) != 3 or not all(p.isdigit() for p in parts):
        raise ValueError(f"Invalid semver string: {ver!r}")
    return int(parts[0]), int(parts[1]), int(parts[2])


def canonical_sha256(state: dict[str, Any]) -> str:
    """Compute deterministic SHA-256 over state excluding the 'integrity' block."""
    payload = {k: v for k, v in state.items() if k != "integrity"}
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _normalize_remote_url(url: str | None) -> str | None:
    if not url:
        return None
    return url.strip().rstrip("/").removesuffix(".git").lower()


def _infer_repo_id(repo: Path, remote_url: str | None, fallback_name: str) -> str:
    if remote_url and "github.com/" in remote_url:
        slug = remote_url.split("github.com/", 1)[1].strip("/").removesuffix(".git")
        if slug:
            return slug
    return f"repo:{fallback_name or repo.name}"


def _run_git(repo: Path, args: list[str], timeout_sec: int = 15) -> subprocess.CompletedProcess[str]:
    safe_dir = repo.resolve().as_posix()
    cmd = ["git", "-c", f"safe.directory={safe_dir}", *args]
    return subprocess.run(
        cmd,
        cwd=str(repo),
        capture_output=True,
        text=True,
        check=False,
        timeout=timeout_sec,
    )


def inspect_git_state(repo: Path) -> dict[str, Any]:
    """Read local and offline remote-tracking Git metadata without network access."""
    if not (repo / ".git").exists():
        return {
            "initialized": False,
            "branch": "main",
            "headSha": None,
            "treeHash": None,
            "dirty": False,
            "unpushedCommits": 0,
            "remoteName": None,
            "remoteUrl": None,
            "remoteHeadSha": None,
            "synchronized": False,
        }

    head_proc = _run_git(repo, ["rev-parse", "HEAD"])
    head_sha = head_proc.stdout.strip() if head_proc.returncode == 0 else None
    tree_proc = _run_git(repo, ["rev-parse", "HEAD^{tree}"])
    tree_hash = tree_proc.stdout.strip() if tree_proc.returncode == 0 else None
    branch_proc = _run_git(repo, ["rev-parse", "--abbrev-ref", "HEAD"])
    branch = branch_proc.stdout.strip() if branch_proc.returncode == 0 and branch_proc.stdout.strip() else "main"
    status_proc = _run_git(repo, ["status", "--porcelain"])
    dirty = bool(status_proc.stdout.strip()) if status_proc.returncode == 0 else True

    remote_proc = _run_git(repo, ["remote", "get-url", "origin"])
    remote_url = remote_proc.stdout.strip() if remote_proc.returncode == 0 and remote_proc.stdout.strip() else None
    remote_name = "origin" if remote_url else None

    remote_head_sha: str | None = None
    unpushed = 0
    if remote_name:
        r_ref = f"refs/remotes/origin/{branch}"
        ref_proc = _run_git(repo, ["rev-parse", "--verify", r_ref])
        if ref_proc.returncode == 0:
            remote_head_sha = ref_proc.stdout.strip()
            cnt_proc = _run_git(repo, ["rev-list", "--count", f"{r_ref}..HEAD"])
            if cnt_proc.returncode == 0 and cnt_proc.stdout.strip().isdigit():
                unpushed = int(cnt_proc.stdout.strip())
    return {
        "initialized": True,
        "branch": branch,
        "headSha": head_sha,
        "treeHash": tree_hash,
        "dirty": dirty,
        "unpushedCommits": unpushed,
        "remoteName": remote_name,
        "remoteUrl": remote_url,
        "remoteHeadSha": remote_head_sha,
        "synchronized": bool(head_sha and remote_head_sha and head_sha == remote_head_sha and not dirty),
    }


def compute_source_tree_sha256(repo: Path) -> str:
    """Hash all workspace source files (excluding CONTINUATION_STATE.json, .git/, and bytecode caches)."""
    skip_dirs = {".git", "__pycache__", ".venv", "node_modules"}
    rel_paths: list[str] = []
    if (repo / ".git").exists():
        ls_proc = _run_git(repo, ["ls-files", "-z", "--cached", "--others", "--exclude-standard"])
        if ls_proc.returncode == 0:
            for item in ls_proc.stdout.split("\x00"):
                norm = item.replace("\\", "/").strip("/")
                if not norm or norm == DEFAULT_STATE_FILE:
                    continue
                parts = norm.split("/")
                if any(part in skip_dirs for part in parts) or norm.endswith((".pyc", ".pyo")):
                    continue
                if (repo / norm).is_file():
                    rel_paths.append(norm)
    if not rel_paths:
        for root_str, dirs, files in os.walk(repo):
            dirs[:] = sorted(d for d in dirs if d not in skip_dirs)
            root_path = Path(root_str)
            for fname in sorted(files):
                if fname.endswith((".pyc", ".pyo")):
                    continue
                fpath = root_path / fname
                rel = fpath.relative_to(repo).as_posix()
                if rel != DEFAULT_STATE_FILE:
                    rel_paths.append(rel)

    digest = hashlib.sha256()
    for rel in sorted(set(rel_paths)):
        fpath = repo / rel
        if not fpath.is_file():
            continue
        raw = fpath.read_bytes()
        normalized = raw.replace(b"\r\n", b"\n") if b"\x00" not in raw else raw
        file_hash = hashlib.sha256(normalized).hexdigest()
        digest.update(f"{rel}:{file_hash}\n".encode("utf-8"))
    return digest.hexdigest()


def detect_existing_governance(repo: Path) -> dict[str, Any]:
    """Scan existing governance files and CI pipelines without modifying them."""
    preserved = [name for name in GOVERNANCE_FILES if (repo / name).is_file()]
    if (repo / "docs" / "engineering-decision-register.md").is_file():
        preserved.append("docs/engineering-decision-register.md")
    if (repo / "docs" / "architecture.md").is_file():
        preserved.append("docs/architecture.md")
    ci_files: list[str] = []
    wf_dir = repo / ".github" / "workflows"
    if wf_dir.is_dir():
        for ext in ("*.yml", "*.yaml"):
            ci_files.extend(p.relative_to(repo).as_posix() for p in sorted(wf_dir.glob(ext)))
    return {
        "overlayMode": len(preserved) > 0 or len(ci_files) > 0,
        "preservedFiles": sorted(set(preserved)),
        "ciPipelines": sorted(set(ci_files)),
        "branchProtectionsDetected": bool(ci_files),
        "migratedFromSchemaVersion": None,
    }


def _atomic_write_text(target: Path, content: str) -> None:
    """Persist text atomically using sibling temp file, fsync, and os.replace."""
    resolved_target = Path(os.path.realpath(str(target)))
    resolved_parent = Path(os.path.realpath(str(target.parent)))
    if resolved_target.parent != resolved_parent:
        raise ValueError(f"Refusing write across symlinked parent boundary: {target}")
    if LOCAL_LEAK_RE.search(content):
        raise ValueError("Refusing to write CONTINUATION_STATE.json containing local path or recovery artifact reference")

    fd, tmp_name = tempfile.mkstemp(prefix=".eos_state_", suffix=".tmp", dir=str(resolved_parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, str(resolved_target))
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


def _check_plugin_root_isolation(repo: Path) -> None:
    """Prevent external repository operations from writing state into Engineering-OS plugin root."""
    repo_real = os.path.normcase(os.path.realpath(str(repo)))
    plugin_real = os.path.normcase(os.path.realpath(str(PLUGIN_ROOT)))
    if repo_real != plugin_real and repo_real.startswith(plugin_real + os.sep):
        raise ValueError("Target repository cannot reside inside Engineering-OS plugin subdirectories")


def _default_environment_snapshot() -> dict[str, Any]:
    return {
        "capturedAt": _now_iso(),
        "os": "Windows" if os.name == "nt" else os.name,
        "shell": "PowerShell 5.1" if os.name == "nt" else "posix",
        "tools": {
            "python": f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        },
        "ecosystemCounts": {},
    }


def build_v2_from_v1(
    repo: Path,
    v1_data: dict[str, Any],
    repo_id: str | None = None,
    display_name: str | None = None,
) -> dict[str, Any]:
    """Migrate a v1.0.0 CONTINUATION_STATE.json cleanly into v2.0.0 without losing history."""
    git_live = inspect_git_state(repo)
    v1_git = v1_data.get("git", {})
    v1_proj = v1_data.get("project", {})
    v1_next = v1_data.get("nextAuthorizedPackage", {})
    v1_phases = v1_data.get("phases", [])
    v1_ver = v1_data.get("verification", {})
    cur_phase = v1_data.get("currentPhase", {"id": "E0", "name": "Foundation", "status": "in_progress"})
    active_pkg_obj = {"id": f"{cur_phase.get('id', 'E0')}.1", "title": cur_phase.get("name", "Active"), "status": cur_phase.get("status", "in_progress")}
    for ph in v1_phases:
        if ph.get("id") == cur_phase.get("id") and ph.get("packages"):
            pkgs = ph["packages"]
            chosen = next((p for p in reversed(pkgs) if p.get("status") != "not_started"), pkgs[0])
            active_pkg_obj = dict(chosen)
            break

    remote_url = v1_git.get("remoteUrl") or git_live.get("remoteUrl")
    resolved_id = repo_id or _infer_repo_id(repo, remote_url, str(v1_proj.get("name", repo.name)))
    gov = detect_existing_governance(repo)
    gov["migratedFromSchemaVersion"] = str(v1_data.get("schemaVersion", "1.0.0"))
    src_hash = compute_source_tree_sha256(repo)

    # Preserve repo-relative historical references present on disk.
    hist_refs: list[dict[str, str]] = []
    for rel, role in (
        ("START_HERE.md", "Human and agent onboarding entrypoint"),
        ("AGENTS.md", "Repository-scoped governance rules"),
        ("docs/architecture.md", "System architecture"),
        ("docs/engineering-decision-register.md", "Architectural Decision Records"),
        ("docs/acceptance-criteria.md", "Measurable acceptance criteria"),
        ("docs/roadmap.md", "Phased roadmap and deliverables"),
    ):
        if (repo / rel).is_file():
            hist_refs.append({"path": rel, "role": role})

    authorized_phases = [
        str(p["id"]) for p in v1_phases if p.get("status") != "not_started"
    ] or [str(cur_phase.get("id", "E0"))]

    state: dict[str, Any] = {
        "schemaVersion": SCHEMA_VERSION,
        "frameworkVersion": FRAMEWORK_VERSION,
        "minCompatibleFrameworkVersion": MIN_COMPATIBLE_FRAMEWORK_VERSION,
        "repositoryIdentity": {
            "id": resolved_id,
            "displayName": display_name or str(v1_proj.get("displayName", repo.name)),
            "remoteUrl": remote_url,
            "defaultBranch": str(v1_git.get("branch", git_live["branch"])),
            "visibility": v1_git.get("visibility") or ("public" if remote_url else "local"),
        },
        "project": dict(v1_proj),
        "currentPhase": dict(cur_phase),
        "activePackage": active_pkg_obj,
        "authorization": {
            "authorizedPhases": authorized_phases,
            "nextAuthorizedPackage": dict(v1_next),
            "approvalRequiredFor": [
                "public_disclosure",
                "destructive_git_operations",
                "force_push_and_history_rewrite",
                "global_plugin_installation",
                "starting_unauthorized_phase",
            ],
        },
        "requirementsAndAcceptance": {
            "specRefs": ["README.md"] + (["docs/roadmap.md"] if (repo / "docs/roadmap.md").is_file() else []),
            "acceptanceCriteriaRef": "docs/acceptance-criteria.md" if (repo / "docs/acceptance-criteria.md").is_file() else None,
            "summary": str(v1_proj.get("repositoryScope", "")),
        },
        "architectureAndDecisions": {
            "architectureRef": "docs/architecture.md" if (repo / "docs/architecture.md").is_file() else None,
            "decisionRegisterRef": "docs/engineering-decision-register.md" if (repo / "docs/engineering-decision-register.md").is_file() else None,
            "latestAdr": "ADR-017" if (repo / "docs/engineering-decision-register.md").is_file() else None,
        },
        "phases": list(v1_phases),
        "artifacts": list(v1_data.get("artifacts", [])),
        "verification": {
            "lastRunAt": str(v1_ver.get("lastRunAt", _now_iso())),
            "validatorCommand": str(v1_ver.get("validatorCommand", "python scripts/validate_plugin.py")),
            "status": str(v1_ver.get("status", "pending")),
            "checksPassed": int(v1_ver.get("checksPassed", 0)),
            "checksFailed": int(v1_ver.get("checksFailed", 0)),
            "evidenceSummary": str(v1_ver.get("evidenceSummary", "")),
            "unexecutedChecks": list(v1_ver.get("unexecutedChecks", [])),
            "sourceRevision": {
                "headSha": git_live["headSha"],
                "treeHash": git_live["treeHash"],
                "sourceTreeSha256": src_hash,
                "workingTreeClean": not git_live["dirty"],
            },
        },
        "knownLimitations": list(v1_data.get("knownLimitations", [])),
        "blockers": [],
        "interruptedOperation": None,
        "branchOwnership": {
            "activeBranch": git_live["branch"],
            "ownerAgent": "unassigned",
            "leaseAcquiredAt": _now_iso(),
            "ownedPaths": [],
            "concurrentModificationGuard": True,
        },
        "checkpoints": {
            "local": {
                "initialized": bool(v1_git.get("initialized", git_live["initialized"])),
                "branch": git_live["branch"],
                "headSha": git_live["headSha"],
                "treeHash": git_live["treeHash"],
                "dirty": git_live["dirty"],
                "unpushedCommits": git_live["unpushedCommits"],
                "checkpointTag": v1_git.get("checkpointTag"),
            },
            "published": {
                "remoteName": v1_git.get("remoteName") or git_live["remoteName"],
                "remoteUrl": remote_url,
                "visibility": v1_git.get("visibility") or ("public" if remote_url else "local"),
                "remoteHeadSha": git_live["remoteHeadSha"],
                "publishedTag": v1_git.get("checkpointTag") if v1_git.get("remotePublished") else None,
                "remotePublished": bool(v1_git.get("remotePublished", False)),
                "synchronized": git_live["synchronized"],
            },
            "globallyInstalled": bool(v1_git.get("globallyInstalled", False)),
        },
        "nextAuthorizedAction": f"Continue from {cur_phase.get('id', 'E0')} or authorize {v1_next.get('id', 'next package')}",
        "historicalContextRefs": hist_refs,
        "existingGovernance": gov,
        "environmentSnapshot": dict(v1_data.get("environmentSnapshot", _default_environment_snapshot())),
    }
    state["integrity"] = {"algorithm": "sha256", "canonicalSha256": canonical_sha256(state)}
    return state


def build_fresh_v2_state(
    repo: Path,
    repo_id: str | None = None,
    display_name: str | None = None,
) -> dict[str, Any]:
    """Build a fresh provider-neutral v2.0.0 continuation state preserving existing governance."""
    git_live = inspect_git_state(repo)
    gov = detect_existing_governance(repo)
    src_hash = compute_source_tree_sha256(repo)
    resolved_id = repo_id or _infer_repo_id(repo, git_live["remoteUrl"], repo.name)
    dname = display_name or repo.name
    hist_refs = [{"path": p, "role": "Preserved repository governance/spec"} for p in gov["preservedFiles"]]

    state: dict[str, Any] = {
        "schemaVersion": SCHEMA_VERSION,
        "frameworkVersion": FRAMEWORK_VERSION,
        "minCompatibleFrameworkVersion": MIN_COMPATIBLE_FRAMEWORK_VERSION,
        "repositoryIdentity": {
            "id": resolved_id,
            "displayName": dname,
            "remoteUrl": git_live["remoteUrl"],
            "defaultBranch": git_live["branch"],
            "visibility": "private" if git_live["remoteUrl"] else "local",
        },
        "project": {
            "name": re.sub(r"[^a-z0-9-]+", "-", repo.name.lower()).strip("-") or "project",
            "displayName": dname,
            "pluginVersion": "0.1.0",
            "repositoryScope": "Initialized via Engineering-OS Universal Continuation Protocol (v2.0.0)",
        },
        "currentPhase": {"id": "P0", "name": "Initialization", "status": "in_progress"},
        "activePackage": {"id": "P0.1", "title": "Repository Onboarding & Governance Audit", "status": "in_progress"},
        "authorization": {
            "authorizedPhases": ["P0"],
            "nextAuthorizedPackage": {
                "id": "P0.1",
                "phase": "P0",
                "title": "Repository Onboarding & Governance Audit",
                "prerequisites": ["Existing governance reconciled"],
                "authorizationRequired": False,
            },
            "approvalRequiredFor": [
                "public_disclosure",
                "destructive_git_operations",
                "force_push_and_history_rewrite",
            ],
        },
        "requirementsAndAcceptance": {
            "specRefs": gov["preservedFiles"][:],
            "acceptanceCriteriaRef": None,
            "summary": "Initial repository state.",
        },
        "architectureAndDecisions": {
            "architectureRef": "docs/architecture.md" if (repo / "docs/architecture.md").is_file() else None,
            "decisionRegisterRef": "docs/engineering-decision-register.md" if (repo / "docs/engineering-decision-register.md").is_file() else None,
            "latestAdr": None,
        },
        "phases": [
            {
                "id": "P0",
                "name": "Initialization",
                "status": "in_progress",
                "packages": [
                    {"id": "P0.1", "title": "Repository Onboarding & Governance Audit", "status": "in_progress"}
                ],
            }
        ],
        "artifacts": [
            {"path": DEFAULT_STATE_FILE, "purpose": "Universal v2.0.0 continuation state", "status": "implemented"}
        ],
        "verification": {
            "lastRunAt": _now_iso(),
            "validatorCommand": "python scripts/eos_continuity.py verify-integrity --repo .",
            "status": "pending",
            "checksPassed": 0,
            "checksFailed": 0,
            "evidenceSummary": "Initialized; verification tests not yet executed on target codebase.",
            "unexecutedChecks": ["Target repository test suite not yet executed"],
            "sourceRevision": {
                "headSha": git_live["headSha"],
                "treeHash": git_live["treeHash"],
                "sourceTreeSha256": src_hash,
                "workingTreeClean": not git_live["dirty"],
            },
        },
        "knownLimitations": [],
        "blockers": [],
        "interruptedOperation": None,
        "branchOwnership": {
            "activeBranch": git_live["branch"],
            "ownerAgent": "unassigned",
            "leaseAcquiredAt": _now_iso(),
            "ownedPaths": [],
            "concurrentModificationGuard": True,
        },
        "checkpoints": {
            "local": {
                "initialized": git_live["initialized"],
                "branch": git_live["branch"],
                "headSha": git_live["headSha"],
                "treeHash": git_live["treeHash"],
                "dirty": git_live["dirty"],
                "unpushedCommits": git_live["unpushedCommits"],
                "checkpointTag": None,
            },
            "published": {
                "remoteName": git_live["remoteName"],
                "remoteUrl": git_live["remoteUrl"],
                "visibility": "private" if git_live["remoteUrl"] else "local",
                "remoteHeadSha": git_live["remoteHeadSha"],
                "publishedTag": None,
                "remotePublished": False,
                "synchronized": False,
            },
            "globallyInstalled": False,
        },
        "nextAuthorizedAction": "Review preserved repository governance and run project test baseline.",
        "historicalContextRefs": hist_refs,
        "existingGovernance": gov,
        "environmentSnapshot": _default_environment_snapshot(),
    }
    state["integrity"] = {"algorithm": "sha256", "canonicalSha256": canonical_sha256(state)}
    return state


def reconcile_state(repo: Path, expected_repo_id: str | None = None) -> dict[str, Any]:
    """Load, verify integrity/identity/compatibility/git-reconciliation, and evaluate freshness."""
    _check_plugin_root_isolation(repo)
    state_path = repo / DEFAULT_STATE_FILE
    if not state_path.is_file():
        raise FileNotFoundError(f"Missing {DEFAULT_STATE_FILE} in repository")

    raw_text = state_path.read_text(encoding="utf-8")
    if LOCAL_LEAK_RE.search(raw_text):
        raise ValueError("Disclosure leak detected inside CONTINUATION_STATE.json")
    data = json.loads(raw_text)
    if str(data.get("schemaVersion")) != SCHEMA_VERSION:
        raise ValueError(f"Unsupported schemaVersion {data.get('schemaVersion')!r}; run init --migrate")

    recorded_sha = data.get("integrity", {}).get("canonicalSha256")
    computed_sha = canonical_sha256(data)
    integrity_ok = bool(recorded_sha and recorded_sha == computed_sha)
    if not integrity_ok:
        raise ValueError(
            f"Integrity mismatch in CONTINUATION_STATE.json (expected {recorded_sha}, computed {computed_sha})"
        )

    min_compat = str(data.get("minCompatibleFrameworkVersion", "0.0.0"))
    if _parse_semver(FRAMEWORK_VERSION) < _parse_semver(min_compat):
        raise ValueError(
            f"Framework version {FRAMEWORK_VERSION} is older than minCompatibleFrameworkVersion {min_compat}"
        )

    actual_repo_id = str(data.get("repositoryIdentity", {}).get("id", ""))
    if expected_repo_id and expected_repo_id != actual_repo_id:
        raise ValueError(
            f"Cross-repository isolation violation: expected {expected_repo_id!r}, found {actual_repo_id!r}"
        )

    git_live = inspect_git_state(repo)
    declared_remote = _normalize_remote_url(data.get("repositoryIdentity", {}).get("remoteUrl"))
    live_remote = _normalize_remote_url(git_live.get("remoteUrl"))
    if declared_remote and live_remote and declared_remote != live_remote:
        raise ValueError(
            f"Remote URL mismatch: state declares {declared_remote!r} but git origin is {live_remote!r}"
        )

    current_src_hash = compute_source_tree_sha256(repo)
    recorded_rev = data.get("verification", {}).get("sourceRevision", {})
    recorded_src_hash = recorded_rev.get("sourceTreeSha256")
    ver_status = data.get("verification", {}).get("status")
    if ver_status != "passed":
        freshness = "unverified"
    elif recorded_src_hash == current_src_hash:
        freshness = "fresh"
    else:
        freshness = "stale"

    issues: list[str] = []
    if freshness == "stale":
        issues.append("Source files changed since recorded verification; prior test evidence is STALE")
    if git_live["dirty"]:
        issues.append("Uncommitted local working-tree modifications exist (not published externally)")
    if git_live["unpushedCommits"] > 0:
        issues.append(f"{git_live['unpushedCommits']} local commit(s) not yet synchronized with origin tracking ref")
    if data.get("interruptedOperation"):
        issues.append(f"Interrupted operation pending: {data['interruptedOperation'].get('operationId')}")

    return {
        "repositoryIdentity": data["repositoryIdentity"],
        "schemaVersion": data["schemaVersion"],
        "frameworkVersion": data["frameworkVersion"],
        "currentPhase": data["currentPhase"],
        "activePackage": data["activePackage"],
        "integrityValid": integrity_ok,
        "canonicalSha256": computed_sha,
        "verificationFreshness": freshness,
        "sourceTreeSha256Live": current_src_hash,
        "sourceTreeSha256Recorded": recorded_src_hash,
        "gitLive": {
            "branch": git_live["branch"],
            "dirty": git_live["dirty"],
            "unpushedCommits": git_live["unpushedCommits"],
            "headSha": git_live["headSha"],
            "synchronized": git_live["synchronized"],
        },
        "branchOwnership": data["branchOwnership"],
        "interruptedOperation": data["interruptedOperation"],
        "localVsPublished": {
            "localHeadSha": git_live["headSha"],
            "publishedRemoteHeadSha": git_live["remoteHeadSha"] or data["checkpoints"]["published"].get("remoteHeadSha"),
            "uncommittedLocalWorkPresent": git_live["dirty"],
        },
        "nextAuthorizedAction": data["nextAuthorizedAction"],
        "historicalContextRefs": data["historicalContextRefs"],
        "issues": issues,
        "state": data,
    }


def _run_verification_command(repo: Path, cmd_text: str) -> tuple[bool, int, str]:
    tokens = shlex.split(cmd_text, posix=False)
    if not tokens:
        return False, 2, "Empty verification command"
    head = tokens[0].lower()
    if head in {"python3", "bash", "sh", "jq"}:  # LIM-003/ADR-004 Windows-only guard
        return False, 2, f"Disallowed non-Windows command prefix {head!r}"
    if head == "python":
        tokens[0] = sys.executable
    proc = subprocess.run(
        tokens,
        cwd=str(repo),
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )
    tail = ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip().splitlines()
    summary = tail[-1][:200] if tail else f"exit={proc.returncode}"
    return proc.returncode == 0, int(proc.returncode), summary


def cmd_init(args: argparse.Namespace) -> tuple[int, dict[str, Any]]:
    repo = Path(args.repo).resolve()
    _check_plugin_root_isolation(repo)
    state_path = repo / DEFAULT_STATE_FILE
    if state_path.is_file():
        existing = json.loads(state_path.read_text(encoding="utf-8"))
        if not args.migrate:
            raise FileExistsError(
                f"{DEFAULT_STATE_FILE} already exists (schemaVersion={existing.get('schemaVersion')}); pass --migrate for non-destructive upgrade"
            )
        if str(existing.get("schemaVersion")) == "1.0.0":
            state = build_v2_from_v1(repo, existing, repo_id=args.repo_id, display_name=args.display_name)
        elif str(existing.get("schemaVersion")) == SCHEMA_VERSION:
            state = dict(existing)
            state["existingGovernance"] = detect_existing_governance(repo)
            state["existingGovernance"]["migratedFromSchemaVersion"] = existing["existingGovernance"].get("migratedFromSchemaVersion")
            state["integrity"] = {"algorithm": "sha256", "canonicalSha256": canonical_sha256(state)}
        else:
            raise ValueError(f"Unsupported existing schemaVersion {existing.get('schemaVersion')!r}")
    else:
        state = build_v2_from_v1_or_fresh(repo, args.repo_id, args.display_name)

    _atomic_write_text(state_path, json.dumps(state, indent=2) + "\n")
    start_here = repo / "START_HERE.md"
    created_start_here = False
    if not start_here.is_file():
        _atomic_write_text(
            start_here,
            (
                f"# START HERE — {state['repositoryIdentity']['displayName']}\n\n"
                f"- **Repository ID:** `{state['repositoryIdentity']['id']}`\n"
                "- **Authoritative State:** [CONTINUATION_STATE.json](CONTINUATION_STATE.json) (Universal Continuation Protocol `v2.0.0`)\n"
                "- **Recovery Command:** `python <engineering-os>/scripts/eos_continuity.py continue --repo .`\n"
            ),
        )
        created_start_here = True

    return 0, {
        "action": "init",
        "migratedFrom": state["existingGovernance"]["migratedFromSchemaVersion"],
        "createdStartHere": created_start_here,
        "preservedFiles": state["existingGovernance"]["preservedFiles"],
        "repositoryIdentity": state["repositoryIdentity"],
        "canonicalSha256": state["integrity"]["canonicalSha256"],
    }


def build_v2_from_v1_or_fresh(repo: Path, repo_id: str | None, display_name: str | None) -> dict[str, Any]:
    return build_fresh_v2_state(repo, repo_id=repo_id, display_name=display_name)


def cmd_checkpoint(args: argparse.Namespace) -> tuple[int, dict[str, Any]]:
    repo = Path(args.repo).resolve()
    rec = reconcile_state(repo, expected_repo_id=args.expected_repo_id)
    state = rec["state"]

    if args.expected_integrity and args.expected_integrity != rec["canonicalSha256"]:
        raise ValueError(
            f"Concurrent checkpoint conflict: expected integrity {args.expected_integrity}, live is {rec['canonicalSha256']}"
        )

    promote = args.promote_status
    if promote == "accepted":
        raise ValueError("Cannot self-promote to 'accepted' in checkpoint; requires human or independent acceptance auditor")

    # Branch/path ownership guard when updating an active lease.
    ownership = state["branchOwnership"]
    live_branch = rec["gitLive"]["branch"]
    if ownership.get("concurrentModificationGuard") and args.owner:
        existing_owner = str(ownership.get("ownerAgent", "unassigned"))
        if existing_owner not in {"", "unassigned", args.owner}:
            existing_paths = {p.replace("\\", "/").lower() for p in ownership.get("ownedPaths", [])}
            requested_paths = {p.replace("\\", "/").lower() for p in (args.owned_path or [])}
            if not existing_paths or (requested_paths & existing_paths) or existing_owner != args.owner:
                raise ValueError(
                    f"Branch ownership conflict: locked by {existing_owner!r} on branch {ownership.get('activeBranch')!r}"
                )
        ownership["ownerAgent"] = args.owner
        ownership["activeBranch"] = live_branch
        ownership["leaseAcquiredAt"] = _now_iso()
        if args.owned_path is not None:
            ownership["ownedPaths"] = list(args.owned_path)

    ver = state["verification"]
    ver["lastRunAt"] = _now_iso()
    ver["evidenceSummary"] = args.summary

    if args.verify_cmd:
        ver["validatorCommand"] = args.verify_cmd
        ok, rc, tail = _run_verification_command(repo, args.verify_cmd)
        ver["status"] = "passed" if ok else "failed"
        ver["checksPassed"] = 1 if ok else 0
        ver["checksFailed"] = 0 if ok else 1
        ver["evidenceSummary"] = f"{args.summary} | verify_cmd rc={rc}: {tail}"
        if promote == "verified" and not ok:
            raise ValueError(f"Refusing --promote-status verified because verification command exited {rc}")
    elif promote == "verified":
        raise ValueError("Refusing --promote-status verified without executing --verify-cmd cleanly on current revision")

    src_hash = compute_source_tree_sha256(repo)
    git_live = inspect_git_state(repo)
    ver["sourceRevision"] = {
        "headSha": git_live["headSha"],
        "treeHash": git_live["treeHash"],
        "sourceTreeSha256": src_hash,
        "workingTreeClean": not git_live["dirty"],
    }

    if promote:
        state["activePackage"]["status"] = promote
        for ph in state["phases"]:
            for pkg in ph["packages"]:
                if pkg["id"] == state["activePackage"]["id"]:
                    pkg["status"] = promote

    if args.clear_interruption:
        state["interruptedOperation"] = None
    elif args.interrupted_step:
        state["interruptedOperation"] = {
            "operationId": f"op-{datetime.now().strftime('%Y%m%d-%H%M%S')}",
            "phase": state["currentPhase"]["id"],
            "package": state["activePackage"]["id"],
            "startedAt": _now_iso(),
            "lastSafeStep": args.interrupted_step,
            "pendingSteps": list(args.pending_step or []),
            "resumeHint": args.resume_hint or args.summary,
        }

    if args.next_action:
        state["nextAuthorizedAction"] = args.next_action

    state["checkpoints"]["local"] = {
        "initialized": git_live["initialized"],
        "branch": git_live["branch"],
        "headSha": git_live["headSha"],
        "treeHash": git_live["treeHash"],
        "dirty": git_live["dirty"],
        "unpushedCommits": git_live["unpushedCommits"],
        "checkpointTag": args.tag if args.tag is not None else state["checkpoints"]["local"].get("checkpointTag"),
    }
    state["checkpoints"]["published"]["synchronized"] = git_live["synchronized"]
    state["checkpoints"]["published"]["remoteHeadSha"] = (
        git_live["remoteHeadSha"] or state["checkpoints"]["published"].get("remoteHeadSha")
    )
    state["integrity"] = {"algorithm": "sha256", "canonicalSha256": canonical_sha256(state)}

    _atomic_write_text(repo / DEFAULT_STATE_FILE, json.dumps(state, indent=2) + "\n")
    return 0, {
        "action": "checkpoint",
        "repositoryIdentity": state["repositoryIdentity"]["id"],
        "verificationStatus": ver["status"],
        "sourceTreeSha256": src_hash,
        "canonicalSha256": state["integrity"]["canonicalSha256"],
        "interruptedOperation": state["interruptedOperation"],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Engineering-OS Universal Continuation Protocol CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Initialize or migrate CONTINUATION_STATE.json non-destructively")
    p_init.add_argument("--repo", default=".")
    p_init.add_argument("--repo-id", default=None)
    p_init.add_argument("--display-name", default=None)
    p_init.add_argument("--migrate", action="store_true")
    p_init.add_argument("--format", choices=["json", "markdown"], default="json")

    for name in ("status", "continue", "verify-integrity"):
        p = sub.add_parser(name, help=f"Execute {name} check against target repository")
        p.add_argument("--repo", default=".")
        p.add_argument("--expected-repo-id", default=None)
        p.add_argument("--format", choices=["json", "markdown"], default="json")

    p_ckpt = sub.add_parser("checkpoint", help="Record an atomic, concurrency-checked checkpoint")
    p_ckpt.add_argument("--repo", default=".")
    p_ckpt.add_argument("--expected-repo-id", default=None)
    p_ckpt.add_argument("--expected-integrity", default=None)
    p_ckpt.add_argument("--summary", required=True)
    p_ckpt.add_argument("--verify-cmd", default=None)
    p_ckpt.add_argument("--promote-status", choices=["implemented", "tested", "verified", "accepted"], default=None)
    p_ckpt.add_argument("--owner", default=None)
    p_ckpt.add_argument("--owned-path", action="append", default=None)
    p_ckpt.add_argument("--interrupted-step", default=None)
    p_ckpt.add_argument("--pending-step", action="append", default=None)
    p_ckpt.add_argument("--resume-hint", default=None)
    p_ckpt.add_argument("--clear-interruption", action="store_true")
    p_ckpt.add_argument("--next-action", default=None)
    p_ckpt.add_argument("--tag", default=None)
    p_ckpt.add_argument("--format", choices=["json", "markdown"], default="json")

    parsed = parser.parse_args(argv)
    try:
        if parsed.command == "init":
            rc, payload = cmd_init(parsed)
        elif parsed.command in {"status", "continue", "verify-integrity"}:
            rec = reconcile_state(Path(parsed.repo).resolve(), expected_repo_id=parsed.expected_repo_id)
            rec_out = {k: v for k, v in rec.items() if k != "state"}
            rec_out["command"] = parsed.command
            if parsed.command == "verify-integrity" and rec["verificationFreshness"] == "stale":
                rc = 3
            else:
                rc = 0
            payload = rec_out
        else:
            rc, payload = cmd_checkpoint(parsed)
    except Exception as exc:  # noqa: BLE001
        err_payload = {"ok": False, "error": f"{type(exc).__name__}: {exc}"}
        print(json.dumps(err_payload, indent=2), file=sys.stderr)
        return 2

    if parsed.format == "markdown":
        print(f"## Engineering-OS `{parsed.command}`\n")
        print("```json")
        print(json.dumps(payload, indent=2))
        print("```")
    else:
        print(json.dumps(payload, indent=2))
    return rc


if __name__ == "__main__":
    sys.exit(main())
