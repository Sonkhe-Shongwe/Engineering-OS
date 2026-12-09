# START HERE — Engineering-OS Onboarding & Handoff

Welcome to **Engineering-OS**. This file provides a deterministic starting point for both human engineers and fresh Antigravity agent sessions.

## 1. Current State (60-Second Orientation)

- **Repository:** Public Antigravity plugin repository (`engineering-os` `v0.6.2`) — https://github.com/Sonkhe-Shongwe/Engineering-OS.
- **Completed Scope:** **Phase E0 (`accepted`)** and **Phases E1–E5 (`verified`, audit-reconciled including `AUD-E5-01`–`AUD-E5-07`)**.
- **Active Scope:** **Phase E6 (`in_progress`)** — `E6.1` post-install live session verified auto-discovery (`rules/AGENTS.md`, `7` skills, `7` agents), live `PreToolUse` hook firing, live skill invocation (`eos-continue`, `engineering-router`), `3/7` custom agents in `run_workflow`, `research`/`self` fallback, and isolated `LIM-012` (`call_mcp_tool` rejected by executor in `4/7` `agents/*.md`; `E6.2`–`E6.5` and `E7` `not_started`).
- **Next Authorized Action:** Await owner decision to either (a) authorize patching the `4` `agents/*.md` files to drop `call_mcp_tool` (relying on `inheritMcp: true`) and upgrading the global install, or (b) start **AcademIQ** `E6.2` under the verified `3`-custom + `research`/`self` fallback; plus external ChatGPT review of `H7`/`H8`.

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
| [plugin.json](plugin.json) | Strict Antigravity v1 plugin manifest (`name: "engineering-os"`, `v0.6.0`) |
| [hooks.json](hooks.json) | Root Windows-native Antigravity lifecycle hooks (`PreToolUse`, `SessionStart`, `PreInvocation`) |
| [README.md](README.md) | User-facing overview and repository directory guide |
| [AGENTS.md](AGENTS.md) | Repository-scoped workspace rules (plain Markdown, `< 24 KB`) |
| [rules/AGENTS.md](rules/AGENTS.md) | Compact plugin runtime routing rules (plain Markdown, `< 8 KB`) |
| [skills/engineering-router/SKILL.md](skills/engineering-router/SKILL.md) | Intelligent hybrid skill, MCP & subagent router |
| [docs/agent-architecture.md](docs/agent-architecture.md) | Phase E2 7-specialist subagent roster and 4-tier role boundaries |
| [docs/workflow-architecture.md](docs/workflow-architecture.md) | Phase E3 adaptive workflow architecture, timeouts & `E3.1` probe findings |
| [docs/continuity-protocol.md](docs/continuity-protocol.md) | Phase E4 universal `v2.0.0` continuation protocol & recovery rules |
| [docs/collaboration-protocol.md](docs/collaboration-protocol.md) | Phase E5 8-step asynchronous Antigravity <-> GitHub <-> ChatGPT collaboration loop |
| [schemas/handover-packet.schema.json](schemas/handover-packet.schema.json) | Strict `v1.0.0` bidirectional handover contract (`additionalProperties: false`) |
| [CONTINUATION_STATE.json](CONTINUATION_STATE.json) | Persistent checkpoint state validated against [schemas/continuation-state.schema.json](schemas/continuation-state.schema.json) |
| [docs/architecture.md](docs/architecture.md) | Layered architecture and Antigravity primitive mapping |
| [docs/capability-registry.md](docs/capability-registry.md) | Observed status of 92 skills, 6 plugins, 3 MCP servers, and host CLIs |
| [docs/skill-integration-strategy.md](docs/skill-integration-strategy.md) | Non-duplication ownership matrix and graceful degradation rules |
| [docs/routing-taxonomy.md](docs/routing-taxonomy.md) | Phase E1 intents, stacks, phase slots, capability caps, and `CONF-001`–`CONF-008` |
| [docs/e1-verification-report.md](docs/e1-verification-report.md) | Executed E1 test/validator evidence and rule budget measurements |
| [docs/e1-audit-reconciliation.md](docs/e1-audit-reconciliation.md) | Triage and resolution of 6 independent E1 audit findings |
| [docs/e2-verification-report.md](docs/e2-verification-report.md) | Executed E2 validation, agent tests, and bounded live subagent report |
| [docs/e2-audit-reconciliation.md](docs/e2-audit-reconciliation.md) | Triage & resolution of 4 independent E2 audit findings (`AUD-E2-01`–`04`) |
| [docs/e3-verification-report.md](docs/e3-verification-report.md) | Executed E3 live workflows, Windows sandbox fix & unit evidence |
| [docs/e3-audit-reconciliation.md](docs/e3-audit-reconciliation.md) | Triage & resolution of 6 independent E3 audit findings (`AUD-E3-01`–`06`) |
| [docs/e4-verification-report.md](docs/e4-verification-report.md) | Executed E4 continuity, two-repo isolation, hook & recovery evidence |
| [docs/e4-audit-reconciliation.md](docs/e4-audit-reconciliation.md) | Triage & resolution of 7 independent E4 audit findings (`AUD-E4-01`–`07`) |
| [docs/e5-verification-report.md](docs/e5-verification-report.md) | Executed E5 handover, trust-boundary & read-only audit evidence |
| [docs/e5-audit-reconciliation.md](docs/e5-audit-reconciliation.md) | Triage & resolution of 7 independent E5 audit findings (`AUD-E5-01`–`07`) |
| [docs/e6-runtime-readiness-report.md](docs/e6-runtime-readiness-report.md) | Empirical Antigravity runtime readiness (`LIM-001`, `LIM-008`) & AcademIQ strategy |
| [docs/engineering-decision-register.md](docs/engineering-decision-register.md) | `ADR-001` through `ADR-020` |
| [docs/roadmap.md](docs/roadmap.md) | Measurable packages for Phases `E0`–`E7` |
| [docs/acceptance-criteria.md](docs/acceptance-criteria.md) | Objective pass/fail acceptance gates |
| [docs/validation-strategy.md](docs/validation-strategy.md) | Multi-layer validation protocol and known test gaps |
| [scripts/validate_plugin.py](scripts/validate_plugin.py) | Automated Windows-native schema, link, budget, hook, and state validator |
| [scripts/eos_continuity.py](scripts/eos_continuity.py) | Universal `v2.0.0` continuation, migration, integrity & checkpoint CLI |
| [scripts/eos_handover.py](scripts/eos_handover.py) | Bidirectional handover (`export`/`ingest`/`acknowledge`) & read-only `audit` CLI |
| [scripts/eos_install_helper.py](scripts/eos_install_helper.py) | Reversible plugin payload inventory, backup, atomic install & prior-install rollback CLI |
| [tests/test_e1_routing.py](tests/test_e1_routing.py) | Deterministic coverage, CLI, 16 scenarios, and audit regression tests |
| [tests/test_e2_agents.py](tests/test_e2_agents.py) | E2 agent schema, 4-tier tool boundary, and portability tests |
| [tests/test_e3_workflows.py](tests/test_e3_workflows.py) | E3 socket-free offline workflow, adaptive gate, and audit regression tests |
| [tests/test_e4_continuity.py](tests/test_e4_continuity.py) | E4 `v2.0.0` schema, non-destructive overlay, two-repo, hook & audit fix tests |
| [tests/test_e5_collaboration.py](tests/test_e5_collaboration.py) | E5 handover round-trip, trust-boundary, cross-repo & `AUD-E5-01`–`10` regression tests |
| [tests/test_e6_install_rollback.py](tests/test_e6_install_rollback.py) | Isolated runtime payload (`workflows/`), backup-hash verification & prior-install rollback safety tests |

## 4. Local Verification Commands

Run these commands in PowerShell from the repository root to verify plugin and routing integrity:

```powershell
python scripts/validate_plugin.py
python scripts/eos_continuity.py verify-integrity --repo .
python scripts/eos_handover.py audit --repo .
python -m unittest discover -s tests -v
git status --short --branch
git log -1 --stat
git tag -l
```

## 5. Resuming Work (Phase E6 Practical Validation)

1. Confirm `python scripts/validate_plugin.py`, `python scripts/eos_continuity.py verify-integrity --repo .`, `python scripts/eos_handover.py audit --repo .`, and `python -m unittest discover -s tests -v` pass with `0` failures.
2. Review [docs/e5-audit-reconciliation.md](docs/e5-audit-reconciliation.md) and [docs/e6-runtime-readiness-report.md](docs/e6-runtime-readiness-report.md) before proceeding from `E6.1` to `E6.2` on **AcademIQ**.
3. Record all changes and verification results in [CONTINUATION_STATE.json](CONTINUATION_STATE.json) before concluding.
