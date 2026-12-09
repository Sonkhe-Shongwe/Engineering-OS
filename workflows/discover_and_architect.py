"""E3.2 Adaptive Discovery-to-Architecture Workflow.

Dynamically inspects target repository governance, classifies task complexity,
consults resolve_route.py when reachable (with 15s subprocess timeout), skips
redundant discovery/requirements stages for trivial or pre-specified tasks,
and emits portable schema v1.1.0 JSON output separated from local metadata.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

FRAMEWORK_VERSION = "0.5.0"
DEFAULT_DEADLINE_SEC = 300.0
GOVERNANCE_CANDIDATES = (
    "AGENTS.md",
    "GEMINI.md",
    "START_HERE.md",
    "CONTINUATION_STATE.json",
    "CLAUDE.md",
)
VALID_COMPLEXITIES = {"trivial", "focused", "standard", "complex"}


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


def _detect_governance(workspace: Path) -> list[str]:
    return [name for name in GOVERNANCE_CANDIDATES if (workspace / name).is_file()]


def classify_complexity(prompt: str, cfg: dict[str, Any]) -> str:
    """Resolve explicit complexity override or infer complexity from task signals."""
    explicit = str(cfg.get("complexity", "auto")).lower().strip()
    if explicit in VALID_COMPLEXITIES:
        return explicit
    text = prompt.lower()
    if any(tok in text for tok in ("typo", "rename", "docstring", "comment", "one-line", "quick fix")):
        return "trivial"
    multi_signals = sum(
        1
        for kw in (
            "architecture",
            "database",
            "postgres",
            "migration",
            "frontend",
            "backend",
            "api",
            "auth",
            "security",
            "mobile",
            "workflow",
            "multi",
        )
        if kw in text
    )
    if multi_signals >= 3 or len(text) > 220:
        return "complex"
    if multi_signals >= 2 or len(text) > 100:
        return "standard"
    return "focused"


def _resolve_router(prompt: str, stacks: list[str], workspace: Path) -> tuple[list[str], list[str]]:
    """Run resolve_route.py via sys.executable if available; otherwise degrade gracefully."""
    candidates: list[Path] = []
    if "__file__" in globals():
        candidates.append(
            Path(__file__).resolve().parent.parent
            / "skills"
            / "engineering-router"
            / "scripts"
            / "resolve_route.py"
        )
    candidates.append(
        workspace / "skills" / "engineering-router" / "scripts" / "resolve_route.py"
    )
    resolver = next((p for p in candidates if p.is_file()), None)
    if resolver is None:
        return [], ["engineering-router resolve_route.py not present; using native skill discovery"]

    cmd = [sys.executable, str(resolver), "--prompt", prompt, "--format", "json"]
    for st in stacks:
        cmd.extend(["--stack", str(st)])
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False, timeout=15)
    except subprocess.TimeoutExpired:
        return [], ["resolve_route.py timed out after 15s; using fallback routing"]
    if proc.returncode != 0:
        return [], [f"resolve_route.py returned exit {proc.returncode}; using fallback routing"]
    try:
        parsed = json.loads(proc.stdout)
        return list(parsed.get("orderedIds", [])), []
    except json.JSONDecodeError:
        return [], ["resolve_route.py produced invalid JSON; using fallback routing"]


def plan_stages(complexity: str, cfg: dict[str, Any]) -> tuple[list[str], list[dict[str, str]]]:
    """Determine which discovery/requirements/architecture stages run vs. skip."""
    skip_research = bool(cfg.get("skip_research", False))
    approved_reqs = bool(cfg.get("approved_requirements"))
    run_stages: list[str] = []
    skipped: list[dict[str, str]] = []

    if complexity == "trivial":
        skipped.append({"stage": "product-research", "reason": "Skipped for trivial task complexity"})
        skipped.append({"stage": "requirements", "reason": "Skipped for trivial task complexity"})
    else:
        if skip_research or approved_reqs:
            reason = (
                "Approved requirements supplied"
                if approved_reqs
                else "Explicit skip_research flag enabled"
            )
            skipped.append({"stage": "product-research", "reason": reason})
        else:
            run_stages.append("product-research")

        if approved_reqs:
            skipped.append({"stage": "requirements", "reason": "Approved requirements already provided"})
        else:
            run_stages.append("requirements")

    run_stages.append("architecture")
    return run_stages, skipped


async def execute_workflow(workflow_args: dict[str, Any] | None = None) -> dict[str, Any]:
    """Execute adaptive discovery-to-architecture pipeline within cooperative deadline."""
    cfg = workflow_args or {}
    prompt = str(cfg.get("prompt", "")).strip()
    if not prompt:
        raise ValueError("discover_and_architect requires a non-empty 'prompt' argument")

    workspace = _detect_workspace_root(cfg)
    repo_identity = _resolve_repository_identity(workspace, cfg)
    governance = _detect_governance(workspace)
    complexity = classify_complexity(prompt, cfg)
    stacks = [str(s) for s in cfg.get("stacks", [])] if isinstance(cfg.get("stacks"), list) else []
    model = str(cfg.get("model", "flash"))
    read_agent_type = str(cfg.get("readonly_agent_type", "research"))
    deadline_sec = max(0.0, float(cfg.get("deadline_sec", DEFAULT_DEADLINE_SEC)))
    deadline_at = time.monotonic() + deadline_sec

    phase("Discover & Architect Pre-Flight")
    routed_caps, route_notes = _resolve_router(prompt, stacks, workspace)
    stages_to_run, stages_skipped = plan_stages(complexity, cfg)
    limitations: list[str] = list(route_notes)
    if read_agent_type == "research":
        limitations.append(
            "Using built-in read-only 'research' runtime agent type (E3.1: un-installed workspace plugin agents do not resolve as type_name)"
        )
    log(
        f"Repo={repo_identity} | Complexity={complexity} | Run={stages_to_run} | Skip={[s['stage'] for s in stages_skipped]}"
    )

    research_out: dict[str, Any] | None = None
    requirements_out: dict[str, Any] | None = None
    arch_out: dict[str, Any] | None = None
    executed_actual: list[str] = []
    evidence: list[str] = [f"governance_checked:{len(governance)}_files"]
    if routed_caps:
        evidence.append(f"router_selected:{','.join(routed_caps)}")

    def _deadline_hit(remaining_stage: str) -> dict[str, Any]:
        skipped_due = list(stages_skipped) + [
            {"stage": st, "reason": "workflow_deadline_exceeded"}
            for st in stages_to_run
            if st not in executed_actual
        ]
        blocked = {
            "schemaVersion": "1.1.0",
            "workflowId": "discover_and_architect",
            "frameworkVersion": FRAMEWORK_VERSION,
            "repositoryIdentity": repo_identity,
            "localRuntimeMetadata": {
                "localOnly": True,
                "publicationSafe": False,
                "cwdBasename": workspace.name,
            },
            "complexity": complexity,
            "governanceDetected": governance,
            "routedCapabilities": routed_caps,
            "stagesExecuted": executed_actual,
            "stagesSkipped": skipped_due,
            "retriesUsed": 0,
            "verificationTier": "not_applicable",
            "evidence": evidence + [f"halted:{remaining_stage}:workflow_deadline_exceeded"],
            "limitations": limitations,
            "status": "blocked",
            "result": {
                "haltedReason": "workflow_deadline_exceeded",
                "research": research_out,
                "requirements": requirements_out,
                "architecture": arch_out,
            },
        }
        print(json.dumps(blocked, indent=2))
        return blocked

    if "product-research" in stages_to_run:
        if time.monotonic() >= deadline_at:
            return _deadline_hit("product-research")
        phase("Stage 1: Product & SDK Research")
        research_out = await agent(
            (
                f"Role: Product Researcher (read-only). Task: {prompt}\n"
                f"Repository: {repo_identity}. Governance detected: {governance}. Routed capabilities: {routed_caps}.\n"
                "Verify relevant repository facts and primary constraints via read_file (never edit files). "
                "Call finish with verifiedFacts, versionConstraints, and openUnknowns."
            ),
            schema={
                "type": "object",
                "properties": {
                    "verifiedFacts": {"type": "array", "items": {"type": "string"}},
                    "versionConstraints": {"type": "array", "items": {"type": "string"}},
                    "openUnknowns": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["verifiedFacts", "versionConstraints", "openUnknowns"],
            },
            role="Product Research",
            type_name=read_agent_type,
            workspace="inherit",
            model=model,
        )
        executed_actual.append("product-research")
        evidence.append("stage:product-research completed")

    if "requirements" in stages_to_run:
        if time.monotonic() >= deadline_at:
            return _deadline_hit("requirements")
        phase("Stage 2: Requirements Engineering")
        req_context = json.dumps(research_out) if research_out is not None else "None (stage skipped)"
        requirements_out = await agent(
            (
                f"Role: Requirements Engineer (read-only). Task: {prompt}\n"
                f"Research summary: {req_context}\n"
                f"Preserve existing governance: {governance}.\n"
                "Decompose concise functional requirements, failure/degradation modes, and measurable acceptance criteria. "
                "Do not edit files. Call finish."
            ),
            schema={
                "type": "object",
                "properties": {
                    "requirements": {"type": "array", "items": {"type": "string"}},
                    "failureModes": {"type": "array", "items": {"type": "string"}},
                    "acceptanceCriteria": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["requirements", "failureModes", "acceptanceCriteria"],
            },
            role="Requirements Decomposition",
            type_name=read_agent_type,
            workspace="inherit",
            model=model,
        )
        executed_actual.append("requirements")
        evidence.append("stage:requirements completed")
    elif cfg.get("approved_requirements"):
        requirements_out = {
            "requirements": (
                list(cfg["approved_requirements"])
                if isinstance(cfg["approved_requirements"], list)
                else [str(cfg["approved_requirements"])]
            ),
            "failureModes": [],
            "acceptanceCriteria": [],
        }

    if time.monotonic() >= deadline_at:
        return _deadline_hit("architecture")

    phase("Stage 3: System Architecture & Work Partitioning")
    arch_out = await agent(
        (
            f"Role: System Architect (read-only). Task: {prompt}\n"
            f"Repository: {repo_identity}. Complexity: {complexity}. Governance detected: {governance}. Routed skills: {routed_caps}.\n"
            f"Research: {json.dumps(research_out) if research_out else 'skipped'}.\n"
            f"Requirements: {json.dumps(requirements_out) if requirements_out else 'minimal/trivial'}.\n"
            "Inspect only necessary files with read_file. Design modular component boundaries, ADR tradeoffs, "
            "and ordered non-overlapping repo-relative workItems (with id, title, ownedPaths, dependencies, verificationCommand). "
            "Do not edit files. Call finish."
        ),
        schema={
            "type": "object",
            "properties": {
                "components": {"type": "array", "items": {"type": "string"}},
                "adrTradeoffs": {"type": "array", "items": {"type": "string"}},
                "workItems": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "id": {"type": "string"},
                            "title": {"type": "string"},
                            "ownedPaths": {"type": "array", "items": {"type": "string"}},
                            "dependencies": {"type": "array", "items": {"type": "string"}},
                            "verificationCommand": {"type": "string"},
                        },
                        "required": ["id", "title", "ownedPaths", "dependencies", "verificationCommand"],
                    },
                },
            },
            "required": ["components", "adrTradeoffs", "workItems"],
        },
        role="System Architecture",
        type_name=read_agent_type,
        workspace="inherit",
        model=model,
    )
    executed_actual.append("architecture")
    evidence.append("stage:architecture completed")

    output = {
        "schemaVersion": "1.1.0",
        "workflowId": "discover_and_architect",
        "frameworkVersion": FRAMEWORK_VERSION,
        "repositoryIdentity": repo_identity,
        "localRuntimeMetadata": {
            "localOnly": True,
            "publicationSafe": False,
            "cwdBasename": workspace.name,
        },
        "complexity": complexity,
        "governanceDetected": governance,
        "routedCapabilities": routed_caps,
        "stagesExecuted": executed_actual,
        "stagesSkipped": stages_skipped,
        "retriesUsed": 0,
        "verificationTier": "not_applicable",
        "evidence": evidence,
        "limitations": limitations,
        "status": "tested",
        "result": {
            "research": research_out,
            "requirements": requirements_out,
            "architecture": arch_out,
        },
    }
    print(json.dumps(output, indent=2))
    return output


if "phase" in globals() and "agent" in globals():
    await execute_workflow(args if "args" in globals() else {})
