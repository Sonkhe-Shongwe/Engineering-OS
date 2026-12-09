"""E3.1 Windows run_workflow runtime compatibility probe.

Empirically exercises Antigravity's run_workflow primitives on Windows:
- Python interpreter execution (comparing against python3 Store alias LIM-003)
- Structured JSON schema enforcement & finish tool injection
- parallel(), pipeline(), and trajectory() primitives
- Custom agent type_name resolution (mainAgent: false, un-installed plugin)
- workspace="branch" isolation behavior on Windows Git repo
- Deterministic error catching and recovery
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any


def _sanitize_path(value: str) -> str:
    """Redact user-profile prefixes from runtime paths for safe logging."""
    home = str(Path.home())
    if home and value.lower().startswith(home.lower()):
        return "<HOME>" + value[len(home) :]
    return value


async def run_probe(probe_args: dict[str, Any] | None = None) -> dict[str, Any]:
    """Execute compatibility probes using run_workflow runtime globals."""
    cfg = probe_args or {}
    phase("E3.1 Environment Check")
    workspaces = [str(w) for w in WORKSPACES] if "WORKSPACES" in globals() else []
    env_info = {
        "pythonExecutable": _sanitize_path(sys.executable),
        "pythonVersion": sys.version.split()[0],
        "cwdBasename": Path(os.getcwd()).name,
        "workspaceCount": len(workspaces),
        "conversationIdPresent": bool(globals().get("CONVERSATION_ID")),
        "stepIndex": globals().get("STEP_INDEX"),
    }
    log(f"Runtime Python: {env_info['pythonExecutable']} ({env_info['pythonVersion']})")

    phase("E3.1 Built-in Agent + Schema + Trajectory")
    recent_steps = await trajectory(last=3)
    hello_result = await agent(
        "Read plugin.json in the workspace root using read_file and call finish with its exact name and version.",
        schema={
            "type": "object",
            "properties": {
                "name": {"type": "string"},
                "version": {"type": "string"},
                "verified": {"type": "boolean"},
            },
            "required": ["name", "version", "verified"],
        },
        role="Probe Built-in Research",
        type_name="research",
        model="flash",
    )
    log(f"Built-in research agent returned: {hello_result}")

    phase("E3.1 Parallel & Pipeline Primitives")
    parallel_targets = ["README.md", "AGENTS.md"]
    parallel_results = await parallel(
        parallel_targets,
        lambda fname: agent(
            f"Read the first line of {fname} via read_file and report character count status via finish.",
            schema={
                "type": "object",
                "properties": {
                    "file": {"type": "string"},
                    "firstLine": {"type": "string"},
                },
                "required": ["file", "firstLine"],
            },
            role=f"Probe Read {fname}",
            type_name="research",
            model="flash",
        ),
    )
    pipeline_results = await pipeline(
        ["START_HERE.md"],
        lambda fname: agent(
            f"Read the first line of {fname} via read_file and return it via finish.",
            schema={
                "type": "object",
                "properties": {
                    "file": {"type": "string"},
                    "firstLine": {"type": "string"},
                },
                "required": ["file", "firstLine"],
            },
            role=f"Probe Pipeline {fname}",
            type_name="research",
            model="flash",
        ),
    )

    phase("E3.1 Custom Agent Resolution & Branch Workspace")
    custom_agent_probe: dict[str, Any] = {"typeName": "acceptance-auditor"}
    try:
        custom_res = await agent(
            "Verify plugin.json exists via read_file and call finish with OK.",
            schema={"type": "string"},
            role="Probe Custom Plugin Agent",
            type_name="acceptance-auditor",
            model="flash",
        )
        custom_agent_probe["supported"] = True
        custom_agent_probe["result"] = custom_res
    except Exception as exc:  # noqa: BLE001
        custom_agent_probe["supported"] = False
        custom_agent_probe["error"] = f"{type(exc).__name__}: {exc}"
    log(f"Custom agent probe: {custom_agent_probe}")

    branch_probe: dict[str, Any] = {"tested": bool(cfg.get("test_branch_workspace", True))}
    if branch_probe["tested"]:
        try:
            branch_res = await agent(
                "Confirm plugin.json is readable in this isolated branch workspace via read_file and call finish.",
                schema={
                    "type": "object",
                    "properties": {
                        "pluginReadable": {"type": "boolean"},
                        "note": {"type": "string"},
                    },
                    "required": ["pluginReadable", "note"],
                },
                role="Probe Branch Workspace",
                type_name="research",
                workspace="branch",
                model="flash",
            )
            branch_probe["supported"] = True
            branch_probe["result"] = branch_res
        except Exception as exc:  # noqa: BLE001
            branch_probe["supported"] = False
            branch_probe["error"] = f"{type(exc).__name__}: {exc}"
        log(f"Branch workspace probe: {branch_probe}")

    phase("E3.1 Error Recovery")
    recovery_ok = False
    try:
        raise RuntimeError("synthetic_probe_error")
    except RuntimeError as exc:
        recovery_ok = str(exc) == "synthetic_probe_error"
    log(f"Error recovery check passed: {recovery_ok}")

    summary = {
        "probe": "E3.1",
        "environment": env_info,
        "trajectoryStepsObserved": len(recent_steps),
        "helloResult": hello_result,
        "parallelResults": parallel_results,
        "pipelineResults": pipeline_results,
        "customAgentProbe": custom_agent_probe,
        "branchWorkspaceProbe": branch_probe,
        "errorRecoveryOk": recovery_ok,
    }
    print(json.dumps(summary, indent=2))
    return summary


if "phase" in globals() and "agent" in globals():
    await run_probe(args if "args" in globals() else {})
