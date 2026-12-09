# START HERE — Engineering-OS Onboarding & Handoff

Welcome to **Engineering-OS**. This file provides a deterministic starting point for both human engineers and fresh Antigravity agent sessions.

## 1. Current State (60-Second Orientation)

- **Repository:** Public Antigravity plugin repository (`engineering-os` `v0.3.0`) — https://github.com/Sonkhe-Shongwe/Engineering-OS.
- **Completed Scope:** **Phase E0 (`accepted`)**, **Phase E1 — Intelligent Skill Routing (`verified`, audit-reconciled)**, and **Phase E2 — Specialist Engineering Agents (`verified`)** (`E2.1`–`E2.4`).
- **Not Yet Implemented:** Phases `E3`–`E7` (dynamic workflows, continuity hooks, ChatGPT/GitHub playbooks, practical validation trial, and distribution).
- **Next Authorized Package:** `E3.1 — Windows run_workflow Runtime Compatibility Verification` (requires explicit user authorization to begin Phase E3).

## 2. Ordered Reading Sequence

Read these files in order at the start of any new session:

1. [CONTINUATION_STATE.json](CONTINUATION_STATE.json) — authoritative machine-readable phase, package, verification, and limitation ledger.
2. [AGENTS.md](AGENTS.md) — always-on repository engineering rules.
3. [docs/architecture.md](docs/architecture.md) — system layers, Antigravity plugin topology, and target capability mapping.
4. [docs/capability-registry.md](docs/capability-registry.md) — empirically inspected status of local tools, MCP servers, plugins, and skills.
5. [docs/skill-integration-strategy.md](docs/skill-integration-strategy.md) — composition and fallback rules across the installed ecosystem.
6. [docs/roadmap.md](docs/roadmap.md) — full `E0`–`E7` package decomposition and exit gates.

## 3. Document Map

| File | Purpose |
| :--- | :--- |
| [plugin.json](plugin.json) | Strict Antigravity v1 plugin manifest (`name: "engineering-os"`, `v0.3.0`) |
| [README.md](README.md) | User-facing overview and repository directory guide |
| [AGENTS.md](AGENTS.md) | Repository-scoped workspace rules (plain Markdown, `< 24 KB`) |
| [rules/AGENTS.md](rules/AGENTS.md) | Compact plugin runtime routing rules (plain Markdown, `< 8 KB`) |
| [skills/engineering-router/SKILL.md](skills/engineering-router/SKILL.md) | Intelligent hybrid skill, MCP & subagent router |
| [docs/agent-architecture.md](docs/agent-architecture.md) | Phase E2 7-specialist subagent roster and role-isolation rules |
| [CONTINUATION_STATE.json](CONTINUATION_STATE.json) | Persistent checkpoint state validated against [schemas/continuation-state.schema.json](schemas/continuation-state.schema.json) |
| [docs/architecture.md](docs/architecture.md) | Layered architecture and Antigravity primitive mapping |
| [docs/capability-registry.md](docs/capability-registry.md) | Observed status of 92 skills, 6 plugins, 3 MCP servers, and host CLIs |
| [docs/skill-integration-strategy.md](docs/skill-integration-strategy.md) | Non-duplication ownership matrix and graceful degradation rules |
| [docs/routing-taxonomy.md](docs/routing-taxonomy.md) | Phase E1 intents, stacks, phase slots, capability caps, and `CONF-001`–`CONF-008` |
| [docs/e1-verification-report.md](docs/e1-verification-report.md) | Executed E1 test/validator evidence and rule budget measurements |
| [docs/e1-audit-reconciliation.md](docs/e1-audit-reconciliation.md) | Triage and resolution of 6 independent E1 audit findings |
| [docs/e2-verification-report.md](docs/e2-verification-report.md) | Executed E2 validation, agent tests, and bounded live subagent report |
| [docs/engineering-decision-register.md](docs/engineering-decision-register.md) | `ADR-001` through `ADR-013` |
| [docs/roadmap.md](docs/roadmap.md) | Measurable packages for Phases `E0`–`E7` |
| [docs/acceptance-criteria.md](docs/acceptance-criteria.md) | Objective pass/fail acceptance gates |
| [docs/validation-strategy.md](docs/validation-strategy.md) | Multi-layer validation protocol and known test gaps |
| [scripts/validate_plugin.py](scripts/validate_plugin.py) | Automated Windows-native schema, link, budget, and state validator |
| [tests/test_e1_routing.py](tests/test_e1_routing.py) | Deterministic coverage, CLI, 16 scenarios, and 5 audit regression tests |
| [tests/test_e2_agents.py](tests/test_e2_agents.py) | E2 agent schema, tool allowlist, and role-isolation tests |

## 4. Local Verification Commands

Run these commands in PowerShell from the repository root to verify plugin and routing integrity:

```powershell
python scripts/validate_plugin.py
python -m unittest discover -s tests -v
git status --short --branch
git log -1 --stat
git tag -l
```

## 5. Resuming Work (Phase E3 Handoff)

When the user authorizes **Phase E3 (Dynamic Engineering Workflows)**:

1. Confirm `python scripts/validate_plugin.py` and `python -m unittest discover -s tests -v` pass on the clean `e2-agents` baseline.
2. Execute package `E3.1` per [docs/roadmap.md](docs/roadmap.md) and [docs/agent-architecture.md](docs/agent-architecture.md).
3. Record all changes and verification results in [CONTINUATION_STATE.json](CONTINUATION_STATE.json) before concluding.
