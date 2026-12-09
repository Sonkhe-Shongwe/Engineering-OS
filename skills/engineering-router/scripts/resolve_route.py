"""Deterministic skill, MCP, and subagent router for Engineering-OS Phase E1."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

DEFAULT_MATRIX_PATH = (
    Path(__file__).resolve().parent.parent / "references" / "routing-matrix.json"
)

PHASE_ORDER = (
    "discover",
    "plan",
    "design",
    "implement",
    "polish",
    "verify",
    "audit",
    "handoff",
    "meta",
)
PHASE_INDEX = {phase: idx for idx, phase in enumerate(PHASE_ORDER)}

VALID_CAPABILITY_STATUSES = frozenset(
    {
        "verified-operational",
        "active-connected",
        "installed-operational",
        "installed-sandbox-constrained",
        "registered-auth-unverified",
        "degraded",
        "unavailable",
    }
)

MOTION_SPECIALIST_IDS = frozenset(
    {
        "animate",
        "animate-expo",
        "animation-performance",
        "choreograph",
        "fix-layout-shift",
        "gestures",
        "interrupt-ui",
        "remove-animations",
    }
)
REDESIGN_HINTS = ("redesign", "layout", "typography", "design system", "critique", "landing page")


def load_matrix(matrix_path: Path = DEFAULT_MATRIX_PATH) -> dict[str, Any]:
    """Load the machine-readable routing matrix JSON."""
    return json.loads(matrix_path.read_text(encoding="utf-8"))


def validate_acyclic_prerequisites(cap_by_id: dict[str, dict[str, Any]]) -> None:
    """Verify requiresBefore dependencies form a DAG; raise ValueError on cycles."""
    state: dict[str, int] = {}  # 0=unvisited, 1=visiting, 2=visited
    path: list[str] = []

    def dfs(cid: str) -> None:
        state[cid] = 1
        path.append(cid)
        for pre in cap_by_id[cid].get("requiresBefore", []):
            if pre not in cap_by_id:
                raise ValueError(f"Unknown prerequisite '{pre}' referenced by '{cid}'")
            pre_state = state.get(pre, 0)
            if pre_state == 1:
                cycle_start = path.index(pre)
                cycle = path[cycle_start:] + [pre]
                raise ValueError(
                    f"Circular prerequisite dependency detected: {' -> '.join(cycle)}"
                )
            if pre_state == 0:
                dfs(pre)
        path.pop()
        state[cid] = 2

    for cid in sorted(cap_by_id):
        if state.get(cid, 0) == 0:
            dfs(cid)


def _apply_runtime_availability(
    matrix: dict[str, Any],
    available_ids: set[str] | None,
    unavailable_ids: set[str] | None,
    status_overrides: dict[str, str] | None,
) -> tuple[dict[str, dict[str, Any]], dict[str, Any], list[str]]:
    """Build per-call capability map with runtime availability & drift checks."""
    cap_by_id = {cap["id"]: dict(cap) for cap in matrix["capabilities"]}
    applied_overrides: dict[str, str] = {}
    runtime_unavailable: list[str] = []
    unindexed_available: list[str] = []
    drift_warnings: list[str] = []

    if available_ids is not None:
        unindexed_available = sorted(available_ids - set(cap_by_id.keys()))
        for cid, cap in cap_by_id.items():
            if cid not in available_ids and cap["status"] != "unavailable":
                cap["status"] = "unavailable"
                runtime_unavailable.append(cid)
        if unindexed_available:
            drift_warnings.append(
                "Inventory drift: unindexed live capabilities detected ("
                + ", ".join(unindexed_available)
                + "); rely on native Antigravity skill discovery for newly installed items."
            )

    if unavailable_ids:
        for cid in sorted(unavailable_ids):
            if cid in cap_by_id:
                cap_by_id[cid]["status"] = "unavailable"
                if cid not in runtime_unavailable:
                    runtime_unavailable.append(cid)

    if status_overrides:
        for cid, new_status in sorted(status_overrides.items()):
            if new_status not in VALID_CAPABILITY_STATUSES:
                raise ValueError(f"Invalid override status '{new_status}' for '{cid}'")
            if cid in cap_by_id:
                cap_by_id[cid]["status"] = new_status
                applied_overrides[cid] = new_status
                if new_status == "unavailable" and cid not in runtime_unavailable:
                    runtime_unavailable.append(cid)

    drift_info = {
        "matrixSchemaVersion": matrix.get("schemaVersion", "unknown"),
        "appliedOverrides": applied_overrides,
        "runtimeUnavailable": sorted(runtime_unavailable),
        "unindexedAvailable": unindexed_available,
    }
    return cap_by_id, drift_info, drift_warnings


def _phrase_matches(text_lower: str, phrase: str) -> bool:
    """Match a keyword or multi-word phrase using smart word/symbol boundaries."""
    escaped = re.escape(phrase.lower())
    left = r"(?<!\w)" if (phrase[0].isalnum() or phrase[0] == "_") else ""
    right = r"(?!\w)" if (phrase[-1].isalnum() or phrase[-1] == "_") else r"(?![a-zA-Z_+])"
    return bool(re.search(f"{left}{escaped}{right}", text_lower))


def classify_intents(prompt_lower: str, matrix: dict[str, Any]) -> list[dict[str, Any]]:
    """Score and rank matching intents from the prompt."""
    scored: list[tuple[int, int, dict[str, Any]]] = []
    for idx, intent in enumerate(matrix["intents"]):
        hits = [kw for kw in intent["keywords"] if _phrase_matches(prompt_lower, kw)]
        if hits:
            scored.append((len(hits), -idx, {"intent": intent, "matchedKeywords": hits}))
    scored.sort(key=lambda item: (item[0], item[1]), reverse=True)
    if scored:
        return [item[2] for item in scored]

    fallback_intents = [
        intent
        for intent in matrix["intents"]
        if intent["id"] in {"planning_and_requirements", "research_and_docs"}
    ]
    return [{"intent": intent, "matchedKeywords": []} for intent in fallback_intents]


def detect_stacks(
    prompt_lower: str, matrix: dict[str, Any], explicit_stacks: list[str] | None = None
) -> list[str]:
    """Detect matching technology stacks from prompt keywords and explicit overrides."""
    detected: list[str] = []
    explicit = set(explicit_stacks or [])
    sanitized_for_react = re.sub(r"(?<!\w)react\s+native(?!\w)", "", prompt_lower)
    for stack in matrix["stacks"]:
        sid = stack["id"]
        target_text = sanitized_for_react if sid == "react_nextjs" else prompt_lower
        if sid in explicit or any(_phrase_matches(target_text, kw) for kw in stack["keywords"]):
            detected.append(sid)
    return detected


def _score_capability(
    cap: dict[str, Any],
    prompt_lower: str,
    intent_ids: list[str],
    intent_defaults: dict[str, set[str]],
    stack_ids: set[str],
    stack_preferred: set[str],
) -> tuple[float, list[str]]:
    """Compute relevance score and match reasons for a single capability."""
    reasons: list[str] = []
    score = 0.0

    matched_intents = [iid for iid in intent_ids if iid in cap["intents"]]
    if matched_intents:
        score += 40.0 * len(matched_intents)
        reasons.append(f"intents:{','.join(matched_intents)}")
        if intent_ids[0] in matched_intents:
            score += 20.0
        for iid in matched_intents:
            if cap["id"] in intent_defaults.get(iid, set()):
                score += 15.0

    matched_stacks = [sid for sid in stack_ids if sid in cap["stacks"]]
    if matched_stacks:
        score += 45.0 * len(matched_stacks)
        reasons.append(f"stacks:{','.join(matched_stacks)}")
        if cap["id"] in stack_preferred:
            score += 15.0

    id_phrase = cap["id"].replace("subagent:", "").replace("-", " ")
    if _phrase_matches(prompt_lower, cap["id"]) or _phrase_matches(prompt_lower, id_phrase):
        score += 55.0
        reasons.append("direct_mention")

    if score == 0.0:
        return 0.0, []

    score += cap["priority"] * 0.25
    return score, reasons


def _apply_conflicts_and_degradations(
    candidates: dict[str, dict[str, Any]],
    prompt_lower: str,
    intent_ids: list[str],
    cap_by_id: dict[str, dict[str, Any]],
    allow_swarm: bool,
) -> tuple[list[dict[str, str]], list[dict[str, str]], list[str]]:
    """Apply CONF-001..CONF-008 arbitrations, degradations, and runtime unavailability."""
    conflicts_applied: list[dict[str, str]] = []
    fallbacks: list[dict[str, str]] = []
    warnings: list[str] = []

    def defer(cid: str, reason: str) -> None:
        if cid in candidates:
            candidates[cid]["deferredReason"] = reason

    # Handle runtime-unavailable capabilities first (Finding #1).
    unavailable_hits = [
        cid for cid, entry in candidates.items() if entry["cap"]["status"] == "unavailable"
    ]
    for cid in unavailable_hits:
        fb = candidates[cid]["cap"].get("fallback")
        defer(cid, "runtime_unavailable")
        warnings.append(f"Runtime unavailable: '{cid}' is marked unavailable in this session.")
        if fb:
            target_id = fb["targetId"]
            if target_id in cap_by_id and cap_by_id[target_id]["status"] != "unavailable":
                fallbacks.append(
                    {
                        "forCapability": cid,
                        "fallbackCapability": target_id,
                        "mode": fb["mode"],
                        "reason": fb["reason"],
                    }
                )
                if target_id not in candidates:
                    candidates[target_id] = {
                        "cap": cap_by_id[target_id],
                        "score": candidates[cid]["score"],
                        "reasons": [f"fallback_for:{cid}"],
                    }

    # CONF-004: Replace degraded chrome-devtools-plugin skills with subagent:browser.
    degraded_hits = [
        cid for cid, entry in candidates.items() if entry["cap"]["status"] == "degraded"
    ]
    if degraded_hits:
        browser_intent_active = (
            "browser_runtime_verification" in intent_ids
            or any(
                _phrase_matches(prompt_lower, kw)
                for kw in ("chrome-devtools", "devtools", "browser", "lcp", "cookie", "heap")
            )
        )
        max_degraded_score = max(candidates[cid]["score"] for cid in degraded_hits)
        for cid in degraded_hits:
            fb = candidates[cid]["cap"].get("fallback")
            target_id = fb["targetId"] if fb else "subagent:browser"
            defer(cid, f"CONF-004: degraded ({fb['reason'] if fb else 'unavailable'})")
            if (browser_intent_active or candidates[cid]["score"] >= 60.0) and (
                target_id in cap_by_id and cap_by_id[target_id]["status"] != "unavailable"
            ):
                fallbacks.append(
                    {
                        "forCapability": cid,
                        "fallbackCapability": target_id,
                        "mode": fb["mode"] if fb else "fallback",
                        "reason": fb["reason"] if fb else "Degraded capability",
                    }
                )
        if (
            browser_intent_active
            and "subagent:browser" in cap_by_id
            and cap_by_id["subagent:browser"]["status"] != "unavailable"
        ):
            if "subagent:browser" not in candidates:
                candidates["subagent:browser"] = {
                    "cap": cap_by_id["subagent:browser"],
                    "score": max(95.0, max_degraded_score),
                    "reasons": ["fallback:CONF-004"],
                }
            conflicts_applied.append(
                {
                    "ruleId": "CONF-004",
                    "action": f"Routed degraded browser skills ({', '.join(degraded_hits)}) to subagent:browser.",
                }
            )

    # CONF-002: Motion specialists override generic impeccable in motion-focused prompts.
    has_motion_specialist = any(
        cid in MOTION_SPECIALIST_IDS and "deferredReason" not in candidates[cid]
        for cid in candidates
    )
    has_redesign = any(_phrase_matches(prompt_lower, hint) for hint in REDESIGN_HINTS)
    if "motion_and_interaction_polish" in intent_ids and has_motion_specialist and not has_redesign:
        if "impeccable" in candidates:
            defer("impeccable", "CONF-002: deferred in favor of specialized motion skills")
        conflicts_applied.append(
            {
                "ruleId": "CONF-002",
                "action": "Prioritized Emil Kowalski motion skills over generic impeccable motion guidance.",
            }
        )

    # CONF-001: Arbitrate UI critique vs micro-interaction polish vs baseline checklist.
    if (
        "impeccable" in candidates
        and "deferredReason" not in candidates["impeccable"]
        and "emil-design-eng" in candidates
        and "deferredReason" not in candidates["emil-design-eng"]
        and "web-design-guidelines" in candidates
        and not _phrase_matches(prompt_lower, "guideline")
    ):
        defer("web-design-guidelines", "CONF-001: deferred to avoid redundant UI audit overlap")
        conflicts_applied.append(
            {
                "ruleId": "CONF-001",
                "action": "Prioritized impeccable + emil-design-eng; deferred web-design-guidelines.",
            }
        )

    # CONF-003: Library docs vs live web research clarity note.
    if (
        "context7_context7" in candidates
        and "deferredReason" not in candidates["context7_context7"]
        and "parallel_parallel-search" in candidates
        and "deferredReason" not in candidates["parallel_parallel-search"]
    ):
        conflicts_applied.append(
            {
                "ruleId": "CONF-003",
                "action": "Sequenced context7_context7 for SDK/API docs alongside parallel_parallel-search for live specs.",
            }
        )

    # CONF-005: Swarm suppression when /swarm is not active.
    if not allow_swarm:
        for swarm_id in ("swarm_pane", "swarm_monitor"):
            if swarm_id in candidates:
                defer(swarm_id, "CONF-005: swarm skills require explicit /swarm session")
        if "antigravity_platform_and_discovery" in intent_ids:
            conflicts_applied.append(
                {
                    "ruleId": "CONF-005",
                    "action": "Suppressed swarm_pane/swarm_monitor because /swarm was not explicitly invoked.",
                }
            )

    # CONF-007: Exclusivity between subagent-driven-development and executing-plans.
    if (
        "subagent-driven-development" in candidates
        and "deferredReason" not in candidates["subagent-driven-development"]
        and "executing-plans" in candidates
    ):
        defer("executing-plans", "CONF-007: deferred in favor of subagent-driven-development")
        conflicts_applied.append(
            {
                "ruleId": "CONF-007",
                "action": "Selected subagent-driven-development and deferred executing-plans.",
            }
        )

    return conflicts_applied, fallbacks, warnings


def _collect_selected_advisories(
    selected: list[dict[str, Any]],
    sandbox: bool,
    fallbacks: list[dict[str, str]],
    warnings: list[str],
) -> None:
    """Attach sandbox, auth, and LIM-003 warnings for capabilities in the final selected plan."""
    for entry in selected:
        cap = entry["cap"]
        cid = cap["id"]
        if cid == "run-workflow":
            warnings.append(
                "LIM-003: run-workflow documentation specifies python3, which resolves to a broken Windows Store alias on this host; verify E3.1 or fall back to invoke_subagent."
            )
        if sandbox and cap["status"] == "installed-sandbox-constrained":
            fb = cap.get("fallback")
            if fb:
                fallbacks.append(
                    {
                        "forCapability": cid,
                        "fallbackCapability": fb["targetId"],
                        "mode": fb["mode"],
                        "reason": fb["reason"],
                    }
                )
            warnings.append(
                f"CONF-006: {cid} is installed-sandbox-constrained; fallback guidance attached."
            )
        elif cap["status"] == "registered-auth-unverified":
            warnings.append(
                f"LIM-007: {cid} status is registered-auth-unverified; confirm Figma sign-in before relying on live node access."
            )


def _expand_prerequisites_and_enforce_budget(
    candidates: dict[str, dict[str, Any]],
    cap_by_id: dict[str, dict[str, Any]],
    max_per_phase: int,
    max_total: int,
) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    """Select top capabilities, inject non-deferred prerequisites, and enforce cardinality caps."""
    blocked_ids = {
        cid for cid, entry in candidates.items() if "deferredReason" in entry
    } | {
        cid for cid, cap in cap_by_id.items() if cap["status"] in {"degraded", "unavailable"}
    }

    active_pool = [
        entry for entry in candidates.values() if "deferredReason" not in entry
    ]
    active_pool.sort(
        key=lambda e: (-e["score"], PHASE_INDEX[e["cap"]["phaseSlot"]], e["cap"]["id"])
    )

    deferred: list[dict[str, str]] = [
        {
            "id": cid,
            "reason": entry["deferredReason"],
            "phaseSlot": entry["cap"]["phaseSlot"],
        }
        for cid, entry in candidates.items()
        if "deferredReason" in entry
    ]

    selected_map: dict[str, dict[str, Any]] = {}
    phase_counts: dict[str, int] = {p: 0 for p in PHASE_ORDER}

    def resolve_needed_with_prereqs(cid: str) -> tuple[list[str], str | None]:
        needed: list[str] = []
        stack = [cid]
        visited: set[str] = set()
        while stack:
            curr = stack.pop()
            if curr in visited or curr in selected_map:
                continue
            if curr in blocked_ids:
                return [], f"blocked_by_deferred_prerequisite:{curr}"
            visited.add(curr)
            cap = cap_by_id[curr]
            for pre in cap.get("requiresBefore", []):
                if pre in blocked_ids:
                    return [], f"blocked_by_deferred_prerequisite:{pre}"
                if pre not in selected_map and pre not in visited:
                    stack.append(pre)
            needed.append(curr)
        if len(selected_map) + len(needed) > max_total:
            return [], "capability_count_cap"
        simulated_phases = dict(phase_counts)
        for item_id in needed:
            slot = cap_by_id[item_id]["phaseSlot"]
            simulated_phases[slot] = simulated_phases.get(slot, 0) + 1
            if simulated_phases[slot] > max_per_phase:
                return [], "capability_count_cap"
        return needed, None

    for entry in active_pool:
        cid = entry["cap"]["id"]
        if cid in selected_map:
            continue
        to_add, reject_reason = resolve_needed_with_prereqs(cid)
        if reject_reason is not None:
            deferred.append(
                {
                    "id": cid,
                    "reason": reject_reason,
                    "phaseSlot": entry["cap"]["phaseSlot"],
                }
            )
            continue
        for add_id in to_add:
            if add_id in candidates:
                item_entry = dict(candidates[add_id])
            else:
                item_entry = {
                    "cap": cap_by_id[add_id],
                    "score": entry["score"] + 1.0,
                    "reasons": [f"prerequisite_for:{cid}"],
                }
            selected_map[add_id] = item_entry
            slot = cap_by_id[add_id]["phaseSlot"]
            phase_counts[slot] = phase_counts.get(slot, 0) + 1

    ordered = _topological_phase_sort(list(selected_map.values()))
    return ordered, deferred


def _topological_phase_sort(entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Sort selected entries by phaseSlot, placing requiresBefore strictly upstream."""
    entry_by_id = {e["cap"]["id"]: e for e in entries}
    remaining = set(entry_by_id.keys())
    ordered: list[dict[str, Any]] = []

    while remaining:
        ready = [
            cid
            for cid in remaining
            if all(pre not in remaining for pre in entry_by_id[cid]["cap"].get("requiresBefore", []))
        ]
        if not ready:
            raise ValueError(
                "Circular prerequisite dependency detected during topological sort: "
                + ", ".join(sorted(remaining))
            )
        ready.sort(
            key=lambda cid: (
                PHASE_INDEX[entry_by_id[cid]["cap"]["phaseSlot"]],
                -entry_by_id[cid]["score"],
                cid,
            )
        )
        chosen = ready[0]
        ordered.append(entry_by_id[chosen])
        remaining.remove(chosen)
    return ordered


def resolve_route(
    prompt: str,
    *,
    stacks: list[str] | None = None,
    sandbox: bool = True,
    allow_swarm: bool = False,
    available_ids: set[str] | None = None,
    unavailable_ids: set[str] | None = None,
    status_overrides: dict[str, str] | None = None,
    matrix_path: Path = DEFAULT_MATRIX_PATH,
) -> dict[str, Any]:
    """Classify task, select capabilities, arbitrate conflicts, and emit ordered route."""
    matrix = load_matrix(matrix_path)
    cap_by_id, drift_info, drift_warnings = _apply_runtime_availability(
        matrix,
        available_ids=available_ids,
        unavailable_ids=unavailable_ids,
        status_overrides=status_overrides,
    )
    validate_acyclic_prerequisites(cap_by_id)

    prompt_lower = prompt.lower()
    matched_intents = classify_intents(prompt_lower, matrix)
    intent_ids = [item["intent"]["id"] for item in matched_intents]
    intent_defaults = {
        item["intent"]["id"]: set(item["intent"]["defaultCapabilities"])
        for item in matched_intents
    }

    detected_stacks = detect_stacks(prompt_lower, matrix, explicit_stacks=stacks)
    stack_set = set(detected_stacks)
    stack_preferred = {
        cid
        for stack in matrix["stacks"]
        if stack["id"] in stack_set
        for cid in stack["preferredCapabilities"]
    }

    candidates: dict[str, dict[str, Any]] = {}
    for cid, cap in cap_by_id.items():
        if not allow_swarm and cid in {"swarm_pane", "swarm_monitor"}:
            if _phrase_matches(prompt_lower, cid):
                candidates[cid] = {
                    "cap": cap,
                    "score": 10.0,
                    "reasons": ["direct_mention"],
                }
            continue
        score, reasons = _score_capability(
            cap, prompt_lower, intent_ids, intent_defaults, stack_set, stack_preferred
        )
        if score > 0.0:
            candidates[cid] = {"cap": cap, "score": score, "reasons": reasons}

    conflicts_applied, fallbacks, warnings = _apply_conflicts_and_degradations(
        candidates, prompt_lower, intent_ids, cap_by_id, allow_swarm=allow_swarm
    )
    warnings = drift_warnings + warnings

    budget = matrix["budget"]
    selected, deferred = _expand_prerequisites_and_enforce_budget(
        candidates,
        cap_by_id,
        max_per_phase=budget["maxSkillsPerPhase"],
        max_total=budget["maxTotalSkillsPerPlan"],
    )
    _collect_selected_advisories(selected, sandbox=sandbox, fallbacks=fallbacks, warnings=warnings)

    phases_grouped: list[dict[str, Any]] = []
    for phase in PHASE_ORDER:
        items = [
            {
                "id": e["cap"]["id"],
                "kind": e["cap"]["kind"],
                "provider": e["cap"]["provider"],
                "status": e["cap"]["status"],
                "requiresBefore": e["cap"]["requiresBefore"],
                "reasons": e["reasons"],
            }
            for e in selected
            if e["cap"]["phaseSlot"] == phase
        ]
        if items:
            phases_grouped.append({"phaseSlot": phase, "capabilities": items})

    continuity_matched = "continuity_handover_and_governance" in intent_ids
    governance_check: dict[str, Any] = {
        "ruleApplied": "CONF-008",
        "preserveHostGovernance": True,
        "uncommittedLocalWorkNotShared": True,
        "directRealTimeInterAgentComms": False,
    }
    if continuity_matched:
        governance_check["e0ContinuityArtifacts"] = ["START_HERE.md", "CONTINUATION_STATE.json"]
        governance_check["plannedFutureCommands"] = [
            "/eos-init",
            "/eos-continue",
            "/eos-checkpoint",
            "/eos-handover",
            "/eos-audit",
            "/eos-status",
        ]
        governance_check["futureCommandsImplemented"] = False

    return {
        "prompt": prompt,
        "sandbox": sandbox,
        "allowSwarm": allow_swarm,
        "matchedIntents": [
            {
                "id": item["intent"]["id"],
                "title": item["intent"]["title"],
                "matchedKeywords": item["matchedKeywords"],
            }
            for item in matched_intents
        ],
        "detectedStacks": detected_stacks,
        "budget": {
            "maxPerPhase": budget["maxSkillsPerPhase"],
            "maxTotal": budget["maxTotalSkillsPerPlan"],
            "selectedTotal": len(selected),
            "enforcementKind": "capability_count_cap",
            "measuredTokenBudget": False,
            "note": "Enforces capability cardinality limits as a progressive-disclosure heuristic; does not measure external SKILL.md token counts.",
        },
        "inventoryDrift": drift_info,
        "orderedIds": [e["cap"]["id"] for e in selected],
        "phases": phases_grouped,
        "deferred": deferred,
        "conflictsApplied": conflicts_applied,
        "fallbacks": fallbacks,
        "warnings": warnings,
        "governanceCheck": governance_check,
    }


def format_markdown(result: dict[str, Any]) -> str:
    """Render a concise human-readable routing plan in Markdown."""
    lines = [
        "## Engineering-OS Route Plan",
        f"- **Intents:** {', '.join(i['id'] for i in result['matchedIntents'])}",
        f"- **Stacks:** {', '.join(result['detectedStacks']) or 'none detected (stack-agnostic)'}",
        f"- **Capability Cap (heuristic, non-token):** {result['budget']['selectedTotal']} / {result['budget']['maxTotal']} active capabilities (max {result['budget']['maxPerPhase']} per phase)",
        "",
        "### Ordered Execution Phases",
    ]
    for group in result["phases"]:
        caps = ", ".join(f"`{c['id']}` ({c['status']})" for c in group["capabilities"])
        lines.append(f"- **{group['phaseSlot']}**: {caps}")
    if result["fallbacks"]:
        lines.append("\n### Fallbacks")
        for fb in result["fallbacks"]:
            lines.append(
                f"- `{fb['forCapability']}` -> `{fb['fallbackCapability']}` ({fb['mode']}): {fb['reason']}"
            )
    if result["warnings"]:
        lines.append("\n### Warnings")
        for w in result["warnings"]:
            lines.append(f"- {w}")
    return "\n".join(lines)


def _parse_status_overrides(raw_items: list[str]) -> dict[str, str]:
    overrides: dict[str, str] = {}
    for item in raw_items:
        if "=" not in item:
            raise ValueError(f"Expected <id>=<status> for --status-override, got {item!r}")
        cid, status = item.split("=", 1)
        overrides[cid.strip()] = status.strip()
    return overrides


def main() -> int:
    parser = argparse.ArgumentParser(description="Resolve Engineering-OS skill/MCP/subagent route.")
    parser.add_argument("--prompt", required=True, help="Task or user prompt description.")
    parser.add_argument("--stack", action="append", default=[], help="Optional explicit stack ID.")
    parser.add_argument("--no-sandbox", action="store_true", help="Indicate unsandboxed execution.")
    parser.add_argument("--allow-swarm", action="store_true", help="Indicate active /swarm session.")
    parser.add_argument(
        "--available-id",
        action="append",
        default=[],
        help="Repeatable live session capability ID for drift filtering.",
    )
    parser.add_argument(
        "--unavailable",
        action="append",
        default=[],
        help="Repeatable capability ID known to be unavailable in this session.",
    )
    parser.add_argument(
        "--status-override",
        action="append",
        default=[],
        help="Repeatable <id>=<status> override for runtime status changes.",
    )
    parser.add_argument("--format", choices=("json", "markdown"), default="json", help="Output format.")
    args = parser.parse_args()

    result = resolve_route(
        args.prompt,
        stacks=args.stack or None,
        sandbox=not args.no_sandbox,
        allow_swarm=args.allow_swarm,
        available_ids=set(args.available_id) if args.available_id else None,
        unavailable_ids=set(args.unavailable) if args.unavailable else None,
        status_overrides=_parse_status_overrides(args.status_override) if args.status_override else None,
    )
    if args.format == "markdown":
        print(format_markdown(result))
    else:
        print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
