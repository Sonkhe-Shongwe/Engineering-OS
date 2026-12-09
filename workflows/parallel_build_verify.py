"""E3.3 Parallel Build-and-Verify Workflow with Hardened Safeguards.

Audit reconciliations (AUD-E3-01..06):
- Dependency-success gate blocks downstream waves when prerequisites fail
- Canonical containment rejects traversal, absolute/UNC paths, and symlink/junction escapes
- Portable repositoryIdentity separated from localRuntimeMetadata
- Uncorroborated agent reports cap at status="tested"; only corroborated runs earn "verified"
- Cooperative workflow deadline_sec enforced across waves/retries plus subprocess timeouts
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Any

FRAMEWORK_VERSION = "0.5.0"
MAX_ALLOWED_RETRIES = 3
MAX_ALLOWED_PARALLEL = 6
DEFAULT_DEADLINE_SEC = 300.0
DEFAULT_CMD_TIMEOUT_SEC = 30
GOVERNANCE_CANDIDATES = ("AGENTS.md", "GEMINI.md", "START_HERE.md", "CONTINUATION_STATE.json")
WINDOWS_DRIVE_RE = re.compile(r"^[A-Za-z]:")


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


def resolve_contained_path(workspace: Path, raw: str) -> str:
    """Canonicalize an owned path and verify strict containment inside workspace root."""
    if not isinstance(raw, str) or not raw.strip() or "\x00" in raw:
        raise ValueError(f"Owned path must be a non-empty relative path without NUL bytes: {raw!r}")
    stripped = raw.strip()
    if (
        stripped.startswith(("/", "\\"))
        or WINDOWS_DRIVE_RE.match(stripped)
        or Path(stripped).is_absolute()
        or PureWindowsPath(stripped).is_absolute()
    ):
        raise ValueError(f"Absolute or UNC owned path is forbidden: {raw!r}")

    parts = PurePosixPath(stripped.replace("\\", "/")).parts
    if any(part == ".." for part in parts):
        raise ValueError(f"Path traversal ('..') is forbidden in ownedPaths: {raw!r}")

    ws_real = os.path.realpath(str(workspace))
    candidate_real = os.path.realpath(os.path.join(ws_real, *parts))
    ws_norm = os.path.normcase(os.path.abspath(ws_real))
    cand_norm = os.path.normcase(os.path.abspath(candidate_real))

    try:
        rel = os.path.relpath(cand_norm, ws_norm)
    except ValueError as exc:
        raise ValueError(f"Owned path escapes repository root: {raw!r}") from exc

    if rel == ".." or rel.startswith(".." + os.sep) or os.path.isabs(rel):
        raise ValueError(f"Owned path escapes repository root via symlink or junction: {raw!r}")

    canonical = rel.replace("\\", "/").strip("/")
    if not canonical or canonical == ".":
        return "."
    return canonical.lower()


def paths_overlap(path_a: str, path_b: str, workspace: Path | None = None) -> bool:
    """Return True if two canonicalized owned paths are equal or one contains the other."""
    if workspace is not None:
        a = resolve_contained_path(workspace, path_a)
        b = resolve_contained_path(workspace, path_b)
    else:
        a = path_a.replace("\\", "/").strip().strip("/").lower()
        b = path_b.replace("\\", "/").strip().strip("/").lower()
    if a in {"", "."} or b in {"", "."}:
        return True
    return a == b or a.startswith(b + "/") or b.startswith(a + "/")


def build_execution_waves(
    work_items: list[dict[str, Any]],
    workspace: Path | None = None,
) -> list[list[dict[str, Any]]]:
    """Topologically partition work items into conflict-free, containment-verified parallel waves."""
    if not work_items:
        raise ValueError("work_items must be non-empty")
    root = workspace or Path(os.getcwd()).resolve()
    by_id: dict[str, dict[str, Any]] = {}
    canonical_owned: dict[str, list[str]] = {}

    for item in work_items:
        wid = str(item.get("id", "")).strip()
        if not wid:
            raise ValueError("Every work item must define a non-empty 'id'")
        if wid in by_id:
            raise ValueError(f"Duplicate work item id: {wid}")
        raw_owned = item.get("ownedPaths", [])
        if not isinstance(raw_owned, list) or not raw_owned:
            raise ValueError(f"Work item {wid!r} must declare at least one ownedPath")
        canonical_owned[wid] = [resolve_contained_path(root, str(p)) for p in raw_owned]
        by_id[wid] = item

    remaining = set(by_id.keys())
    completed: set[str] = set()
    waves: list[list[dict[str, Any]]] = []

    while remaining:
        for wid in remaining:
            unknown_deps = [d for d in by_id[wid].get("dependencies", []) if d not in by_id]
            if unknown_deps:
                raise ValueError(f"Work item {wid!r} references unknown dependencies: {unknown_deps}")

        ready_ids = sorted(
            wid
            for wid in remaining
            if all(dep in completed for dep in by_id[wid].get("dependencies", []))
        )
        if not ready_ids:
            raise ValueError("Circular dependency detected in work_items DAG")

        wave_items = [by_id[wid] for wid in ready_ids]
        for idx, item_a in enumerate(wave_items):
            for item_b in wave_items[idx + 1 :]:
                for pa in canonical_owned[item_a["id"]]:
                    for pb in canonical_owned[item_b["id"]]:
                        if paths_overlap(pa, pb):
                            raise ValueError(
                                f"Overlapping canonical ownedPaths in parallel wave between {item_a['id']!r} ({pa}) and {item_b['id']!r} ({pb})"
                            )
        waves.append(wave_items)
        completed.update(ready_ids)
        remaining -= set(ready_ids)

    return waves


def _run_local_corroboration(
    item: dict[str, Any],
    workspace: Path,
    timeout_sec: int,
) -> tuple[bool, str, int]:
    """Optionally run an argv-list python command locally to corroborate agent claims."""
    cmd = item.get("corroborationCommand")
    if not isinstance(cmd, list) or not cmd or str(cmd[0]) != "python":
        return False, "Missing or disallowed corroborationCommand (must be argv list starting with 'python')", 2
    full_cmd = [sys.executable, *[str(part) for part in cmd[1:]]]
    try:
        proc = subprocess.run(
            full_cmd,
            cwd=str(workspace),
            capture_output=True,
            text=True,
            check=False,
            timeout=timeout_sec,
        )
        snippet = (proc.stdout or proc.stderr or "").strip().splitlines()
        msg = snippet[-1][:180] if snippet else f"exit={proc.returncode}"
        return proc.returncode == 0, msg, int(proc.returncode)
    except subprocess.TimeoutExpired:
        return False, f"Local corroboration timed out after {timeout_sec}s", 124


async def _run_item_with_bounded_retry(
    item: dict[str, Any],
    wave_idx: int,
    workspace: Path,
    workspace_mode: str,
    build_agent_type: str,
    model: str,
    max_retries: int,
    read_only_probe: bool,
    corroborate_locally: bool,
    cmd_timeout_sec: int,
    deadline_at: float,
) -> dict[str, Any]:
    """Execute a single work item plus evidence-gated and deadline-bounded retries."""
    wid = str(item["id"])
    branch_owner = f"eos/w{wave_idx}/{wid}"
    owned_paths = [resolve_contained_path(workspace, str(p)) for p in item.get("ownedPaths", [])]
    ver_cmd = str(item.get("verificationCommand", "python scripts/validate_plugin.py"))
    seen_signatures: set[str] = set()
    retries_used = 0
    attempt_feedback = ""
    last_res: dict[str, Any] = {}

    for attempt in range(max_retries + 1):
        if time.monotonic() >= deadline_at:
            return {
                "id": wid,
                "branchOwner": branch_owner,
                "workspaceMode": workspace_mode,
                "verified": False,
                "corroborated": False,
                "status": "blocked",
                "haltedReason": "workflow_deadline_exceeded",
                "attempts": attempt,
                "retriesUsed": retries_used,
                "result": last_res or None,
            }

        mode_instruction = (
            "READ-ONLY VERIFICATION MODE: do NOT create or modify repository files; inspect owned paths and run verification only."
            if read_only_probe
            else f"Implement strictly within canonical ownedPaths={owned_paths}. Never modify files outside ownedPaths. Run verification command `{ver_cmd}` via run_command (using `python`; LIM-003 forbids `python3`)."
        )
        prior_note = f"\nPrevious failure diagnosis: {attempt_feedback}" if attempt_feedback else ""
        res = await agent(
            (
                f"Work Item `{wid}` ({item.get('title', wid)}) | Branch owner: `{branch_owner}` | Attempt {attempt + 1}/{max_retries + 1}.\n"
                f"Task: {item.get('prompt', item.get('title', wid))}\n"
                f"{mode_instruction}{prior_note}\n"
                "You MUST report exact exitCode (0 on pass), non-empty commandRun, observedSummary, and non-empty evidenceRefs. "
                "NEVER self-award `accepted` status. Call finish."
            ),
            schema={
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "verified": {"type": "boolean"},
                    "exitCode": {"type": "integer"},
                    "modifiedFiles": {"type": "array", "items": {"type": "string"}},
                    "commandRun": {"type": "string"},
                    "observedSummary": {"type": "string"},
                    "evidenceRefs": {"type": "array", "items": {"type": "string"}},
                    "rootCauseSignature": {"type": "string"},
                },
                "required": [
                    "id",
                    "verified",
                    "exitCode",
                    "modifiedFiles",
                    "commandRun",
                    "observedSummary",
                    "evidenceRefs",
                    "rootCauseSignature",
                ],
            },
            role=f"Build/Verify {wid}",
            type_name=build_agent_type,
            workspace=workspace_mode,
            model=model,
        )
        last_res = res

        agent_ok = bool(res.get("verified"))
        evidence_valid = (
            int(res.get("exitCode", 1)) == 0
            and bool(str(res.get("commandRun", "")).strip())
            and bool(str(res.get("observedSummary", "")).strip())
            and isinstance(res.get("evidenceRefs"), list)
            and len(res.get("evidenceRefs", [])) > 0
        )

        if agent_ok and not evidence_valid:
            sig = "missing_verification_evidence"
            attempt_feedback = "Agent claimed verified=True without exitCode==0, commandRun, observedSummary, and evidenceRefs."
            res = dict(res)
            res["verified"] = False
            res["rootCauseSignature"] = sig
            last_res = res
        elif agent_ok and corroborate_locally:
            corr_ok, corr_msg, corr_rc = _run_local_corroboration(item, workspace, cmd_timeout_sec)
            if corr_ok:
                return {
                    "id": wid,
                    "branchOwner": branch_owner,
                    "workspaceMode": workspace_mode,
                    "verified": True,
                    "corroborated": True,
                    "corroborationDetail": corr_msg,
                    "status": "verified",
                    "attempts": attempt + 1,
                    "retriesUsed": retries_used,
                    "result": res,
                }
            sig = f"corroboration_failed_rc_{corr_rc}"
            attempt_feedback = f"Local corroboration failed (rc={corr_rc}): {corr_msg}"
            res = dict(res)
            res["verified"] = False
            res["rootCauseSignature"] = sig
            last_res = res
        elif agent_ok:
            return {
                "id": wid,
                "branchOwner": branch_owner,
                "workspaceMode": workspace_mode,
                "verified": True,
                "corroborated": False,
                "status": "tested",
                "attempts": attempt + 1,
                "retriesUsed": retries_used,
                "result": res,
            }
        else:
            sig = str(res.get("rootCauseSignature", "")).strip() or "unspecified_failure"

        if sig in seen_signatures:
            return {
                "id": wid,
                "branchOwner": branch_owner,
                "workspaceMode": workspace_mode,
                "verified": False,
                "corroborated": False,
                "status": "blocked",
                "haltedReason": f"duplicate_root_cause:{sig}",
                "attempts": attempt + 1,
                "retriesUsed": retries_used,
                "result": last_res,
            }
        seen_signatures.add(sig)
        if attempt >= max_retries:
            break
        retries_used += 1
        if not attempt_feedback:
            attempt_feedback = (
                f"Root cause '{sig}' observed on attempt {attempt + 1}: {res.get('observedSummary', '')}"
            )

    return {
        "id": wid,
        "branchOwner": branch_owner,
        "workspaceMode": workspace_mode,
        "verified": False,
        "corroborated": False,
        "status": "blocked",
        "haltedReason": "max_retries_exhausted",
        "attempts": max_retries + 1,
        "retriesUsed": retries_used,
        "result": last_res,
    }


async def execute_workflow(workflow_args: dict[str, Any] | None = None) -> dict[str, Any]:
    """Validate ownership/DAG/containment pre-flight and execute dependency-gated parallel waves."""
    cfg = workflow_args or {}
    workspace = _detect_workspace_root(cfg)
    repo_identity = _resolve_repository_identity(workspace, cfg)
    governance = [name for name in GOVERNANCE_CANDIDATES if (workspace / name).is_file()]
    raw_items = cfg.get("work_items", [])
    max_retries = min(max(int(cfg.get("max_retries", 2)), 0), MAX_ALLOWED_RETRIES)
    max_parallel = min(max(int(cfg.get("max_parallel", 4)), 1), MAX_ALLOWED_PARALLEL)
    read_only_probe = bool(cfg.get("read_only_probe", False))
    corroborate_locally = bool(cfg.get("corroborate_locally", False))
    cmd_timeout_sec = min(max(int(cfg.get("command_timeout_sec", DEFAULT_CMD_TIMEOUT_SEC)), 1), 120)
    deadline_sec = max(0.0, float(cfg.get("deadline_sec", DEFAULT_DEADLINE_SEC)))
    deadline_at = time.monotonic() + deadline_sec
    default_mode = "inherit" if read_only_probe else "branch"
    workspace_mode = str(cfg.get("workspace_mode", default_mode))
    model = str(cfg.get("model", "flash"))
    build_agent_type = str(
        cfg.get("build_agent_type", "research" if read_only_probe else "self")
    )

    phase("Parallel Build & Verify Pre-Flight")
    try:
        waves = build_execution_waves(raw_items if isinstance(raw_items, list) else [], workspace=workspace)
    except ValueError as exc:
        blocked = {
            "schemaVersion": "1.1.0",
            "workflowId": "parallel_build_verify",
            "frameworkVersion": FRAMEWORK_VERSION,
            "repositoryIdentity": repo_identity,
            "localRuntimeMetadata": {
                "localOnly": True,
                "publicationSafe": False,
                "cwdBasename": workspace.name,
            },
            "complexity": "standard",
            "governanceDetected": governance,
            "routedCapabilities": ["test-driven-development", "verification-before-completion"],
            "stagesExecuted": ["preflight-validation"],
            "stagesSkipped": [{"stage": "parallel-waves", "reason": str(exc)}],
            "retriesUsed": 0,
            "verificationTier": "not_applicable",
            "evidence": [f"preflight_blocked:{exc}"],
            "limitations": [],
            "status": "blocked",
            "result": {"error": str(exc), "waves": []},
        }
        print(json.dumps(blocked, indent=2))
        return blocked

    limitations: list[str] = [
        "Cooperative workflow deadline_sec bounds inter-step retries; run_workflow agent() provides no per-call wall-clock timeout argument (LIM-010)."
    ]
    if workspace_mode not in {"inherit", "branch", "share"}:
        workspace_mode = "branch"
        limitations.append("Invalid workspace_mode normalized to 'branch'")
    if build_agent_type in {"self", "research"}:
        limitations.append(
            f"Using built-in '{build_agent_type}' workflow agent type (E3.1: un-installed workspace agents do not resolve as type_name)"
        )

    wave_results: list[dict[str, Any]] = []
    stages_executed = ["preflight-validation"]
    stages_skipped: list[dict[str, str]] = []
    verified_ids: set[str] = set()
    failed_or_blocked_ids: set[str] = set()

    for wave_idx, wave_items in enumerate(waves, start=1):
        if time.monotonic() >= deadline_at:
            for item in wave_items:
                wid = str(item["id"])
                failed_or_blocked_ids.add(wid)
            stages_skipped.append({"stage": f"wave-{wave_idx}", "reason": "workflow_deadline_exceeded"})
            wave_results.append(
                {
                    "wave": wave_idx,
                    "items": [
                        {
                            "id": str(it["id"]),
                            "branchOwner": f"eos/w{wave_idx}/{it['id']}",
                            "workspaceMode": workspace_mode,
                            "verified": False,
                            "corroborated": False,
                            "status": "blocked",
                            "haltedReason": "workflow_deadline_exceeded",
                            "attempts": 0,
                            "retriesUsed": 0,
                            "result": None,
                        }
                        for it in wave_items
                    ],
                }
            )
            continue

        runnable_items: list[dict[str, Any]] = []
        blocked_wave_records: list[dict[str, Any]] = []
        for item in wave_items:
            wid = str(item["id"])
            failed_deps = [str(d) for d in item.get("dependencies", []) if str(d) in failed_or_blocked_ids]
            if failed_deps or not all(str(d) in verified_ids for d in item.get("dependencies", [])):
                failed_or_blocked_ids.add(wid)
                blocked_wave_records.append(
                    {
                        "id": wid,
                        "branchOwner": f"eos/w{wave_idx}/{wid}",
                        "workspaceMode": workspace_mode,
                        "verified": False,
                        "corroborated": False,
                        "status": "blocked_by_dependency",
                        "blockedBy": failed_deps,
                        "attempts": 0,
                        "retriesUsed": 0,
                        "result": None,
                    }
                )
            else:
                runnable_items.append(item)

        if not runnable_items:
            stages_skipped.append(
                {
                    "stage": f"wave-{wave_idx}",
                    "reason": "All wave items blocked by failed prerequisite work items",
                }
            )
            wave_results.append({"wave": wave_idx, "items": blocked_wave_records})
            continue

        phase(f"Wave {wave_idx} Parallel Execution")
        stages_executed.append(f"wave-{wave_idx}")
        items_out: list[dict[str, Any]] = list(blocked_wave_records)
        for start in range(0, len(runnable_items), max_parallel):
            chunk = runnable_items[start : start + max_parallel]
            chunk_results = await parallel(
                chunk,
                lambda item: _run_item_with_bounded_retry(
                    item,
                    wave_idx,
                    workspace,
                    workspace_mode,
                    build_agent_type,
                    model,
                    max_retries,
                    read_only_probe,
                    corroborate_locally,
                    cmd_timeout_sec,
                    deadline_at,
                ),
            )
            for res_item in chunk_results:
                if res_item.get("verified"):
                    verified_ids.add(str(res_item["id"]))
                else:
                    failed_or_blocked_ids.add(str(res_item["id"]))
            items_out.extend(chunk_results)
        # Preserve sorted wave order by item id.
        items_out.sort(key=lambda entry: str(entry["id"]))
        wave_results.append({"wave": wave_idx, "items": items_out})

    flat_items = [it for w in wave_results for it in w["items"]]
    total_retries = sum(int(it.get("retriesUsed", 0)) for it in flat_items)
    all_passed = bool(flat_items) and all(bool(it.get("verified")) for it in flat_items)
    all_corroborated = all_passed and all(bool(it.get("corroborated")) for it in flat_items)

    if all_corroborated:
        status = "verified"
        verification_tier = "locally_corroborated"
    elif all_passed:
        status = "tested"
        verification_tier = "agent_reported_uncorroborated"
    else:
        status = "blocked"
        verification_tier = "locally_corroborated" if corroborate_locally else "agent_reported_uncorroborated"

    evidence = [
        (
            f"item:{it['id']}|blocked_by:{','.join(it.get('blockedBy', []))}"
            if it.get("status") == "blocked_by_dependency"
            else f"item:{it['id']}|branch:{it['branchOwner']}|status:{it['status']}|corroborated:{it['corroborated']}|attempts:{it['attempts']}"
        )
        for it in flat_items
    ]

    output = {
        "schemaVersion": "1.1.0",
        "workflowId": "parallel_build_verify",
        "frameworkVersion": FRAMEWORK_VERSION,
        "repositoryIdentity": repo_identity,
        "localRuntimeMetadata": {
            "localOnly": True,
            "publicationSafe": False,
            "cwdBasename": workspace.name,
        },
        "complexity": "complex" if len(flat_items) > 2 else "standard",
        "governanceDetected": governance,
        "routedCapabilities": ["test-driven-development", "systematic-debugging", "verification-before-completion"],
        "stagesExecuted": stages_executed,
        "stagesSkipped": stages_skipped,
        "retriesUsed": total_retries,
        "verificationTier": verification_tier,
        "evidence": evidence,
        "limitations": limitations,
        "status": status,
        "result": {
            "waves": wave_results,
            "workspaceMode": workspace_mode,
            "branchOwners": [it["branchOwner"] for it in flat_items],
        },
    }
    print(json.dumps(output, indent=2))
    return output


if "phase" in globals() and "agent" in globals():
    await execute_workflow(args if "args" in globals() else {})
