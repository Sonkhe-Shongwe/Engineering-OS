# Engineering-OS Routing Taxonomy (`E1.1`)

This document specifies the Phase E1 intent taxonomy, technology-stack adapters, dependency sequencing model, context-budget limits, and future-phase compatibility contracts encoded in [routing-matrix.json](../skills/engineering-router/references/routing-matrix.json) and validated against [routing-matrix.schema.json](../schemas/routing-matrix.schema.json).

## 1. Ecosystem Coverage (`99` Canonical Entries)

The routing matrix indexes **100%** of the inspected local Antigravity ecosystem (`99` total capabilities) without copying or modifying any third-party skill:

- **Skills (`92`):** `13` built-in Antigravity skills + `42` plugin-bundled skills (`15` Superpowers, `1` Context7, `2` Modern Web Guidance, `6` degraded Chrome DevTools, `18` auth-unverified Figma) + `37` standalone global skills (`1` Impeccable, `17` Emil Kowalski, `3` Vercel, `1` Supabase, `8` Trail of Bits, `6` Wshobson, `1` Find Skills).
- **MCP Servers (`3`):** `context7_context7`, `parallel_parallel-search`, `figma_figma`.
- **Built-In Subagents (`4`):** `subagent:self`, `subagent:research`, `subagent:browser`, `subagent:image-generator`.

## 2. Canonical Intent Taxonomy (`16` Intents)

1. `planning_and_requirements` — scoping, brainstorming, multi-step planning, spec alignment.
2. `research_and_docs` — version-accurate library/SDK docs (`context7_context7`) and live web search (`parallel_parallel-search`).
3. `system_and_api_architecture` — Clean/Hexagonal/DDD architecture and REST/GraphQL API contracts.
4. `database_postgres` — PostgreSQL/Supabase schemas, migrations, RLS, indexes, and tuning.
5. `frontend_web_ui` — HTML/CSS/DOM standards, React/Next.js composition/performance, and UI craft.
6. `motion_and_interaction_polish` — spring physics, choreography, gestures, frame budgets, CLS, and micro-interactions.
7. `mobile_and_native_apple` — touch-native mobile web, Expo/Reanimated, Apple HIG, and Swift 6.
8. `figma_design_bridge` — Figma design-to-code, Code Connect, file/library authoring, FigJam diagrams, and Weave.
9. `backend_and_systems` — Node.js/Express/Fastify, modern Python (`uv`/`ruff`/`ty`), and modern C++20/23/26.
10. `ml_and_devops_cicd` — end-to-end MLOps pipelines, canary CI/CD, and GitHub Actions workflows.
11. `testing_and_debugging` — TDD, property-based testing, root-cause debugging, and completion verification.
12. `security_and_compliance_audit` — differential PR security review, Rust unsafe/concurrency review, supply-chain audits, and smart-contract maturity.
13. `browser_runtime_verification` — live browser QA, worst-case UI stress testing, and degraded Chrome DevTools fallback.
14. `antigravity_platform_and_discovery` — Antigravity plugins, skills, hooks, MCP apps, dynamic workflows, and skill discovery.
15. `chrome_extensions` — Manifest V3 extension architecture and verification.
16. `continuity_handover_and_governance` — **reserved slot** for planned `E4`/`E5` cross-platform continuity, repository reconciliation, bidirectional ChatGPT/GitHub handovers, branch ownership, and existing-repo governance preservation.

## 3. Dependency-Aware Phase Slots & Context Budget

Selected capabilities are ordered strictly along canonical engineering slots:

```text
discover -> plan -> design -> implement -> polish -> verify -> audit -> handoff -> meta
```

- **Hard Prerequisite Expansion (`requiresBefore`):** Any mandatory prerequisite (e.g., `writing-plans` before `subagent-driven-development`, `figma-design-to-code` before `figma_figma`, `figma-use` before `figma-generate-design`, `verification-before-completion` before `finishing-a-development-branch`) is automatically injected upstream in dependency order unless deferred/unavailable, and circular prerequisites are rejected via DAG validation.
- **Capability-Count Caps (Heuristic, Non-Token):** Maximum **`3`** active capabilities per phase slot and **`6`** total active capabilities per resolved plan; lower-priority overflow is moved to `deferred` with reason `"capability_count_cap"`. These caps limit capability cardinality and do not measure external `SKILL.md` token counts.

## 4. Conflict Arbitration Summary (`CONF-001`–`CONF-008`)

- `CONF-001`: Arbitrate `impeccable` vs `emil-design-eng` vs `web-design-guidelines`.
- `CONF-002`: Prefer Emil Kowalski motion specialists over generic `impeccable` for motion-centric prompts.
- `CONF-003`: Prefer `context7_context7` for library APIs; `parallel_parallel-search` for live specs/advisories/research.
- `CONF-004`: Replace `degraded` `chrome-devtools-plugin` capabilities with `subagent:browser` plus an explicit degradation notice (`LIM-002`).
- `CONF-005`: Never auto-select `swarm_pane`/`swarm_monitor` unless `/swarm` is active; attach `LIM-003` `python3` warning when `run-workflow` is selected.
- `CONF-006`: Attach documented sandbox fallback playbooks for `modern-web-guidance`, `impeccable`, and `find-skills` (`LIM-004`, `LIM-005`).
- `CONF-007`: Enforce exclusivity between `subagent-driven-development` and `executing-plans`.
- `CONF-008`: Preserve host repository governance; never assume uncommitted local work is published or claim direct real-time inter-agent communication; keep planned `E4`/`E5` `/eos-*` commands clearly non-implemented in `E1`.

## 5. Compatibility With Future Phases (`E2`–`E5`)

- **`E2` (Specialist Agents):** Custom subagent definitions will query `routing-matrix.json` by `intents` and `phaseSlot` to scope minimal `skills` and tool allowlists without duplicating routing logic.
- **`E3` (Dynamic Workflows):** Workflow scripts (`run_workflow`) will invoke `resolve_route.py --format json` to obtain structured, schema-checked capability plans and `LIM-003` checks.
- **`E4`–`E5` (Continuity & Collaboration):** `continuity_handover_and_governance` and `CONF-008` reserve clean integration hooks for `/eos-init`, `/eos-continue`, `/eos-checkpoint`, `/eos-handover`, `/eos-audit`, and `/eos-status` without prematurely implementing them in `E1`.
