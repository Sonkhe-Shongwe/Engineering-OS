---
name: engineering-router
description: >-
  Intelligently classifies engineering tasks, detects technology stacks, composes
  complementary installed skills in dependency order, resolves overlapping or degraded
  capabilities with graceful fallbacks, and enforces progressive-disclosure context budgets.
  Use for multi-domain tasks, stack-specific feature delivery, capability conflicts, or
  degraded tool fallbacks; skip for trivial single-skill requests where native Antigravity
  skill discovery is already sufficient.
---

# Engineering-OS Intelligent Skill Router

Coordinate Antigravity's native primitives, MCP servers, and installed specialist skills without duplicating third-party instructions or overloading the context window.

## Native-First Gate

Skip this router when a prompt clearly maps to a single installed skill (for example, a direct `"run property-based tests on parser.py"` request where no sequencing, conflict arbitration, or degraded fallback is needed). Activate this router whenever a task spans multiple engineering phases, combines stack-specific skills, involves overlapping UI/docs/motion skills, or touches degraded/sandbox-constrained capabilities.

## Routing Procedure

1. **Preserve Existing Repository Governance (`CONF-008`)**
   - Inspect target repository `AGENTS.md`, `GEMINI.md`, `START_HERE.md`, and `CONTINUATION_STATE.json` if present.
   - Yield to established repository governance; never overwrite host rules or assume uncommitted local work is shared.
2. **Resolve the Deterministic Route**
   - Run the Windows-native resolver from `<skill-base-dir>` (the directory containing this `SKILL.md` file) so invocation works from any target repository working directory, or consult [routing-matrix.json](references/routing-matrix.json) directly as a zero-command fallback:

   ```powershell
   python <skill-base-dir>/scripts/resolve_route.py --prompt "<task summary>" --format markdown
   ```

   - Cross-check against the session's live `<skills>` and `<mcp_servers>` list: pass `--unavailable <id>` or `--status-override <id>=<status>` if local availability changed, and let native Antigravity skill discovery handle newly installed unindexed skills.
   - Use `--format json` when feeding future dynamic workflows or automation, `--stack <id>` to pin a stack, and `--no-sandbox` only when external network/binary execution is explicitly authorized.
3. **Inspect Dependencies, Conflicts, and Fallbacks**
   - Execute `requiresBefore` prerequisites strictly before dependent skills or MCP calls (e.g., `figma-design-to-code` before `figma_figma`, `writing-plans` before `subagent-driven-development`, `verification-before-completion` before `finishing-a-development-branch`).
   - Apply emitted conflict arbitrations (`CONF-001`–`CONF-008`) and check [fallback-playbooks.md](references/fallback-playbooks.md) for any `degraded`, `installed-sandbox-constrained`, or `registered-auth-unverified` capability.
4. **Enforce Progressive-Disclosure Capability Caps**
   - Load **at most `3` skills per active phase** and **at most `6` total skills** across the plan (a cardinality heuristic; external `SKILL.md` token counts are not measured at runtime).
   - Read each external `SKILL.md` only when entering its phase; never inline third-party skill content into Engineering-OS files.
5. **Respect Phase Boundaries**
   - Phase `E2` specialist subagents (`agents/*.md`), Phase `E3` dynamic workflow scripts (`workflows/*.py`), Phase `E4` continuity skills (`eos-init`, `eos-continue`, `eos-checkpoint`, `eos-status`) + `hooks.json`, and Phase `E5` collaboration/audit skills (`eos-handover`, `eos-audit`) exist as Engineering-OS components (global plugin runtime loading deferred per `LIM-008`); Phase `E6` practical validation and Phase `E7` distribution remain **planned** (`not_started`). Never claim direct synchronous agent-to-agent messaging or grant unearned acceptance.

## Verification

- Confirm every selected capability is operational (or its documented fallback is active) before execution.
- Run `verification-before-completion` and task-appropriate tests/runtime checks before claiming completion.
