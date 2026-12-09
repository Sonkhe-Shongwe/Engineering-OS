"""E3.3 Parallel Build-and-Verify Workflow with Conflict & Bounded-Retry Guards.

Validates DAG dependencies and non-overlapping ownedPaths before launching
isolated workers (default workspace="branch", empirically verified in E3.1),
executes topological waves via pipeline() + parallel(), enforces evidence-backed
verification, and halts speculative fix loops via distinct root-cause checks.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

FRAMEWORK_VERSION = "0.4.0"
MAX_ALLOWED_RETRIES = 3
MAX_ALLOWED_PARALLEL = 6
GOVERNANCE_CANDIDATES = ("AGENTS.md", "GEMINI.md", "START_HERE.md", "CONTINUATION_STATE.json")


def _detect_workspace_root(cfg: dict[str, Any]) -> Path:
    explicit = cfg.get("workspace_root")
    if isinstance(explicit, str) and explicit.strip():
        return Path(explicit).resolve()
    ws = globals().get("WORKSPACES", ())
    if ws:
        return Path(str(ws[0])).resolve()
    return Path(os.getcwd()).resolve()


def _normalize_owned_path(raw: str) -> str:
    cleaned = raw.replace("\\", "/").strip().strip("/")
    return cleaned.lower()


def paths_overlap(path_a: str, path_b: str) -> bool:
    """Return True if two workspace paths are equal or one is an ancestor directory of the other."""
    a = _normalize_owned_path(path_a)
    b = _normalize_owned_path(path_b)
    if not a or not b:
        return True
    return a == b or a.startswith(b + "/") or b.startswith(a + "/")


def build_execution_waves(work_items: list[dict[str, Any]]) -> list[list[dict[str, Any]]]:
    """Topologically partition work items into conflict-free parallel waves."""
    if not work_items:
        raise ValueError("work_items must be non-empty")
    by_id: dict[str, dict[str, Any]] = {}
    for item in work_items:
        wid = str(item.get("id", "")).strip()
        if not wid:
            raise ValueError("Every work item must define a non-empty 'id'")
        if wid in by_id:
            raise ValueError(f"Duplicate work item id: {wid}")
        by_id[wid] = item

    remaining = set(by_id.keys())
    completed: set[str] = set()
    waves: list[list[dict[str, Any]]] = []

    while remaining:
        ready_ids = sorted(
            wid
            for wid in remaining
            if all(dep in completed for dep in by_id[wid].get("dependencies", []))
        )
        for wid in remaining:
            unknown_deps = [d for d in by_id[wid].get("dependencies", []) if d not in by_id]
            if unknown_deps:
                raise ValueError(f"Work item {wid!r} references unknown dependencies: {unknown_deps}")
        if not ready_ids:
            raise ValueError("Circular dependency detected in work_items DAG")

        wave_items = [by_id[wid] for wid in ready_ids]
        # Verify zero overlapping ownedPaths within the same parallel wave.
        for idx, item_a in enumerate(wave_items):
            for item_b in wave_items[idx + 1 :]:
                for pa in item_a.get("ownedPaths", []):
                    for pb in item_b.get("ownedPaths", []):
                        if paths_overlap(str(pa), str(pb)):
                            raise ValueError(
                                f"Overlapping ownedPaths in parallel wave between {item_a['id']!r} ({pa}) and {item_b['id']!r} ({pb})"
                            )
        waves.append(wave_items)
        completed.update(ready_ids)
        remaining -= set(ready_ids)

    return waves


async def _run_item_with_bounded_retry(
    item: dict[str, Any],
    wave_idx: int,
    workspace_mode: str,
    build_agent_type: str,
    model: str,
    max_retries: int,
    read_only_probe: bool,
) -> dict[str, Any]:
    """Execute a single work item plus bounded root-cause-gated retry attempts."""
    wid = str(item["id"])
    branch_owner = f"eos/w{wave_idx}/{wid}"
    owned_paths = [str(p) for p in item.get("ownedPaths", [])]
    ver_cmd = str(item.get("verificationCommand", "python scripts/validate_plugin.py"))
    seen_signatures: set[str] = set()
    retries_used = 0
    attempt_feedback = ""

    for attempt in range(max_retries + 1):
        mode_instruction = (
            "READ-ONLY VERIFICATION MODE: do NOT create or modify repository files; inspect owned paths and run verification only."
            if read_only_probe
            else f"Implement strictly within ownedPaths={owned_paths}. Never modify files outside ownedPaths. Run verification command `{ver_cmd}` via run_command (using `python`; LIM-003 forbids `python3`)."
        )
        prior_note = f"\nPrevious failure diagnosis: {attempt_feedback}" if attempt_feedback else ""
        res = await agent(
            (
                f"Work Item `{wid}` ({item.get('title', wid)}) | Branch owner: `{branch_owner}` | Attempt {attempt + 1}/{max_retries + 1}.\n"
                f"Task: {item.get('prompt', item.get('title', wid))}\n"
                f"{mode_instruction}{prior_note}\n"
                "Distinguish implemented/tested/verified accurately and NEVER self-award `accepted` status. "
                "If verification fails, provide a concise rootCauseSignature. Call finish."
            ),
            schema={
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "verified": {"type": "boolean"},
                    "modifiedFiles": {"type": "array", "items": {"type": "string"}},
                    "commandRun": {"type": "string"},
                    "observedSummary": {"type": "string"},
                    "rootCauseSignature": {"type": "string"},
                },
                "required": [
                    "id",
                    "verified",
                    "modifiedFiles",
                    "commandRun",
                    "observedSummary",
                    "rootCauseSignature",
                ],
            },
            role=f"Build/Verify {wid}",
            type_name=build_agent_type,
            workspace=workspace_mode,
            model=model,
        )

        if bool(res.get("verified")):
            return {
                "id": wid,
                "branchOwner": branch_owner,
                "workspaceMode": workspace_mode,
                "verified": True,
                "attempts": attempt + 1,
                "retriesUsed": retries_used,
                "result": res,
            }

        sig = str(res.get("rootCauseSignature", "")).strip() or "unspecified_failure"
        if sig in seen_signatures:
            # Anti-speculative-fix guard: stop immediately if the same root cause repeats.
            return {
                "id": wid,
                "branchOwner": branch_owner,
                "workspaceMode": workspace_mode,
                "verified": False,
                "haltedReason": f"duplicate_root_cause:{sig}",
                "attempts": attempt + 1,
                "retriesUsed": retries_used,
                "result": res,
            }
        seen_signatures.add(sig)
        if attempt >= max_retries:
            break
        retries_used += 1
        attempt_feedback = (
            f"Root cause '{sig}' observed on attempt {attempt + 1}: {res.get('observedSummary', '')}"
        )

    return {
        "id": wid,
        "branchOwner": branch_owner,
        "workspaceMode": workspace_mode,
        "verified": False,
        "haltedReason": "max_retries_exhausted",
        "attempts": max_retries + 1,
        "retriesUsed": retries_used,
        "result": res,
    }


async def execute_workflow(workflow_args: dict[str, Any] | None = None) -> dict[str, Any]:
    """Validate ownership/DAG pre-flight and execute parallel build-and-verify waves."""
    cfg = workflow_args or {}
    workspace = _detect_workspace_root(cfg)
    governance = [name for name in GOVERNANCE_CANDIDATES if (workspace / name).is_file()]
    raw_items = cfg.get("work_items", [])
    max_retries = min(max(int(cfg.get("max_retries", 2)), 0), MAX_ALLOWED_RETRIES)
    max_parallel = min(max(int(cfg.get("max_parallel", 4)), 1), MAX_ALLOWED_PARALLEL)
    read_only_probe = bool(cfg.get("read_only_probe", False))
    default_mode = "inherit" if read_only_probe else "branch"
    workspace_mode = str(cfg.get("workspace_mode", default_mode))
    model = str(cfg.get("model", "flash"))
    build_agent_type = str(
        cfg.get("build_agent_type", "research" if read_only_probe else "self")
    )

    phase("Parallel Build & Verify Pre-Flight")
    try:
        waves = build_execution_waves(raw_items if isinstance(raw_items, list) else [])
    except ValueError as exc:
        blocked = {
            "schemaVersion": "1.0.0",
            "workflowId": "parallel_build_verify",
            "frameworkVersion": FRAMEWORK_VERSION,
            "repositoryRoot": str(workspace),
            "complexity": "standard",
            "governanceDetected": governance,
            "routedCapabilities": ["test-driven-development", "verification-before-completion"],
            "stagesExecuted": ["preflight-validation"],
            "stagesSkipped": [{"stage": "parallel-waves", "reason": str(exc)}],
            "retriesUsed": 0,
            "evidence": [f"preflight_blocked:{exc}"],
            "limitations": [],
            "status": "blocked",
            "result": {"error": str(exc), "waves": []},
        }
        print(json.dumps(blocked, indent=2))
        return blocked

    limitations: list[str] = []
    if workspace_mode not in {"inherit", "branch", "share"}:
        workspace_mode = "branch"
        limitations.append("Invalid workspace_mode normalized to 'branch'")
    if build_agent_type in {"self", "research"}:
        limitations.append(
            f"Using built-in '{build_agent_type}' workflow agent type (E3.1: un-installed workspace agents do not resolve as type_name)"
        )

    wave_results: list[dict[str, Any]] = []
    stages_executed = ["preflight-validation"]

    for wave_idx, wave_items in enumerate(waves, start=1):
        phase(f"Wave {wave_idx} Parallel Execution")
        stages_executed.append(f"wave-{wave_idx}")
        # Chunk wave if larger than max_parallel cap to avoid unbounded fan-out.
        items_out: list[dict[str, Any]] = []
        for start in range(0, len(wave_items), max_parallel):
            chunk = wave_items[start : start + max_parallel]
            chunk_results = await parallel(
                chunk,
                lambda item: _run_item_with_bounded_retry(
                    item,
                    wave_idx,
                    workspace_mode,
                    build_agent_type,
                    model,
                    max_retries,
                    read_only_probe,
                ),
            )
            items_out.extend(chunk_results)
        wave_results.append({"wave": wave_idx, "items": items_out})

    flat_items = [it for w in wave_results for it in w["items"]]
    total_retries = sum(int(it.get("retriesUsed", 0)) for it in flat_items)
    all_verified = all(bool(it.get("verified")) for it in flat_items)
    status = "verified" if all_verified else "blocked"
    evidence = [
        f"item:{it['id']}|branch:{it['branchOwner']}|verified:{it['verified']}|attempts:{it['attempts']}"
        for it in flat_items
    ]

    output = {
        "schemaVersion": "1.0.0",
        "workflowId": "parallel_build_verify",
        "frameworkVersion": FRAMEWORK_VERSION,
        "repositoryRoot": str(workspace),
        "complexity": "complex" if len(flat_items) > 2 else "standard",
        "governanceDetected": governance,
        "routedCapabilities": ["test-driven-development", "systematic-debugging", "verification-before-completion"],
        "stagesExecuted": stages_executed,
        "stagesSkipped": [],
        "retriesUsed": total_retries,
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
