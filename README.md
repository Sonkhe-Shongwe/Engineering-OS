# Engineering-OS

A reusable, technology-independent engineering orchestration plugin for **Google Antigravity** that coordinates native runtime primitives, expert-authored skills, specialist agents, and evidence-backed workflows to design, build, test, and maintain professional software.

## Project Status

| Dimension | Current State |
| :--- | :--- |
| **Current Phase** | **E6 — Comprehensive Practical Validation** (`in_progress`: `E6.1` runtime readiness & AcademIQ baseline; `E6.2`–`E6.5` `not_started`) |
| **Completed Phases** | `E0` (`accepted`), `E1`–`E5` (`verified` & audit-reconciled including `AUD-E5-01`–`07`) |
| **Planned Phases (Not Implemented)** | `E6.2`–`E6.5` Practical Validation, `E7` Optimization & Distribution |
| **Global Installation** | Not installed globally yet (`git.globallyInstalled: false`) |
| **Remote Repository** | Public GitHub repository: https://github.com/Sonkhe-Shongwe/Engineering-OS (`origin`, `git.remotePublished: true`) |

## Core Philosophy

- **Maximum practical engineering autonomy** with minimal unnecessary human intervention.
- **Orchestration over duplication**: routes to existing installed capabilities instead of cloning or modifying third-party skills.
- **Evidence-backed verification**: separates `proposed`, `implemented`, `tested`, and `accepted` states; never claims completion without runtime evidence.
- **Zero additional financial expenditure**: relies strictly on installed tools, local runtimes, and free-tier/hosted MCP capabilities already present.
- **Windows-native compatibility**: authored and verified for Windows (`PowerShell 5.1`, `Python 3.12`, `Git`) without POSIX-only assumptions (`bash`, `jq`, `python3`).
- **Persistent project intelligence & cross-platform collaboration**: deterministic session continuity via [START_HERE.md](START_HERE.md) and schema-validated [CONTINUATION_STATE.json](CONTINUATION_STATE.json), architected in E0 (`ADR-009`–`ADR-011`) for asynchronous GitHub-backed checkpoints and bidirectional Antigravity/ChatGPT handovers in Phases `E4`–`E5`.

## Repository Structure

```text
Engineering-OS/
├── plugin.json                              # Strict Antigravity v1 plugin manifest (v0.6.2)
├── hooks.json                               # Root Windows-native Antigravity lifecycle hooks
├── README.md                                # Plugin overview (this file)
├── AGENTS.md                                # Repository-scoped always-on rule (no frontmatter)
├── START_HERE.md                            # Session onboarding and handoff guide
├── CONTINUATION_STATE.json                  # Universal v2.0.0 continuation & integrity ledger
├── .gitignore                               # Windows, Python, Node, IDE, and secret ignores
├── assets/
│   └── logo.svg                             # 128x128 transparent high-contrast plugin icon
├── agents/
│   ├── product-researcher.md                # Read-only product intelligence & SDK docs agent
│   ├── requirements-engineer.md             # Strictly read-only scope & acceptance-criteria agent
│   ├── system-architect.md                  # Read-only system, API & schema architecture agent
│   ├── software-implementer.md              # Sandboxed TDD backend/systems/CLI implementer
│   ├── ui-design-engineer.md                # Sandboxed web/mobile UI/UX implementer
│   ├── security-integration-reviewer.md     # Behaviourally non-editing sandboxed reviewer
│   └── acceptance-auditor.md                # Strictly read-only independent acceptance auditor
├── hooks/
│   └── eos_hook_handler.py                  # Strict camelCase protojson hook & guard handler
├── workflows/
│   ├── e3_compat_probe.py                   # E3.1 live Windows run_workflow compatibility probe
│   ├── discover_and_architect.py            # E3.2 adaptive discovery-to-architecture workflow
│   ├── parallel_build_verify.py             # E3.3 parallel DAG/branch/corroborated workflow
│   └── acceptance_audit.py                  # E3.4 independent deterministic + read-only audit workflow
├── rules/
│   └── AGENTS.md                            # Compact plugin runtime routing rules (no frontmatter)
├── skills/
│   ├── engineering-router/
│   │   ├── SKILL.md                         # Hybrid native-first skill routing instructions
│   │   ├── references/
│   │   │   ├── routing-matrix.json          # 99-capability routing, dependency & conflict matrix
│   │   │   └── fallback-playbooks.md        # Graceful degradation playbooks (LIM-001..LIM-010)
│   │   └── scripts/
│   │       └── resolve_route.py             # Deterministic CWD-independent route resolver
│   ├── eos-init/SKILL.md                    # E4 non-destructive continuity init & v2 migration
│   ├── eos-continue/SKILL.md                # E4 cross-environment state recovery skill
│   ├── eos-checkpoint/SKILL.md              # E4 atomic verification-tied checkpoint skill
│   ├── eos-status/SKILL.md                  # E4 deterministic integrity & freshness status skill
│   ├── eos-handover/SKILL.md                # E5 bidirectional Antigravity/ChatGPT handover skill
│   └── eos-audit/SKILL.md                   # E5 read-only independent audit skill
├── schemas/
│   ├── continuation-state.schema.json       # JSON Schema (Draft 2020-12) for v2.0.0 continuity state
│   ├── handover-packet.schema.json          # JSON Schema (Draft 2020-12) for v1.0.0 handover packets
│   ├── routing-matrix.schema.json           # JSON Schema (Draft 2020-12) for routing-matrix.json
│   ├── agent-frontmatter.schema.json        # JSON Schema (Draft 2020-12) for agents/*.md
│   └── workflow-output.schema.json          # JSON Schema (Draft 2020-12) for E3 v1.1.0 workflow outputs
├── scripts/
│   ├── validate_plugin.py                   # Zero-dependency Windows-native repository validator
│   ├── eos_continuity.py                    # Universal v2.0.0 continuation & isolation CLI
│   ├── eos_handover.py                      # Bidirectional handover export/ingest/acknowledge & audit CLI
│   └── eos_install_helper.py                # Reversible runtime payload install, backup & rollback CLI
├── tests/
│   ├── test_e1_routing.py                   # 25 unit tests (coverage, CLI, 16 scenarios & audit fixes)
│   ├── test_e2_agents.py                    # 7 unit tests (agent schema, permission tiers & portability)
│   ├── test_e3_workflows.py                 # 11 socket-free E3 workflow & audit regression tests
│   ├── test_e4_continuity.py                # 13 E4 continuity, two-repo isolation, hook & audit fix tests
│   ├── test_e5_collaboration.py             # 16 E5 handover, trust-boundary, audit hardening & R2 tests
│   └── test_e6_install_rollback.py          # 4 E6 runtime payload & isolated rollback fixture tests
└── docs/
    ├── architecture.md                      # Layered system, Antigravity topology & multi-repo isolation
    ├── capability-registry.md               # Empirical inventory of local runtime, plugins & skills
    ├── skill-integration-strategy.md        # Non-duplication routing & fallback composition rules
    ├── routing-taxonomy.md                  # E1 intents, stacks, slots, caps & conflict rules
    ├── agent-architecture.md                # E2 7-agent role architecture & 4-tier tool boundaries
    ├── workflow-architecture.md             # E3 dynamic workflow architecture, timeouts & safeguards
    ├── continuity-protocol.md               # E4 universal v2.0.0 continuation & recovery protocol
    ├── collaboration-protocol.md            # E5 8-step asynchronous Antigravity <-> GitHub <-> ChatGPT loop
    ├── templates/
    │   ├── pr-audit-checklist.md            # GitHub PR/review checklist preserving branch ownership
    │   └── handover-summary.md              # GitHub comment/artifact handover summary template
    ├── e1-verification-report.md            # Executed E1 verification & budget evidence
    ├── e1-audit-reconciliation.md           # Triage & resolution of 6 independent E1 audit findings
    ├── e2-verification-report.md            # Executed E2 validation & bounded live subagent report
    ├── e2-audit-reconciliation.md           # Triage & resolution of 4 independent E2 audit findings
    ├── e3-verification-report.md            # Executed E3 live workflows, root-cause fix & unit evidence
    ├── e3-audit-reconciliation.md           # Triage & resolution of 6 independent E3 audit findings
    ├── e4-verification-report.md            # Executed E4 continuity, isolation, hook & recovery evidence
    ├── e4-audit-reconciliation.md           # Triage & resolution of 7 independent E4 audit findings
    ├── e5-verification-report.md            # Executed E5 handover, trust-boundary & audit evidence
    ├── e5-audit-reconciliation.md           # Triage & resolution of 7 independent E5 audit findings
    ├── e6-runtime-readiness-report.md       # Empirical runtime readiness (LIM-001/008) & AcademIQ plan
    ├── engineering-decision-register.md     # Architectural Decision Records (ADR-001 through ADR-019)
    ├── roadmap.md                           # Phased E0–E7 decomposition into measurable packages
    ├── acceptance-criteria.md               # Measurable pass/fail gates for E0–E5 & planned phases
    └── validation-strategy.md               # Multi-layer local, schema, and CLI validation strategy
```

## Quick Verification

Run the Windows-native validation and routing scenario test suites from the repository root:

```powershell
python scripts/validate_plugin.py
python -m unittest discover -s tests -v
```

When the Antigravity CLI (`agy`) is available on `PATH`, run strict native manifest validation as well:

```powershell
agy plugin validate --strict .
```

## Boundaries & Non-Goals (Current Phase E6.1)

- Does **not** modify the global `Universal Software Engineering Constitution` (`RULE[user_global]`), `~/.gemini/config/`, installed plugins, or third-party skills.
- Does **not** install `engineering-os` globally yet.
- Does **not** introduce paid services or unsupported Antigravity manifest fields.
