# Engineering-OS

A reusable, technology-independent engineering orchestration plugin for **Google Antigravity** that coordinates native runtime primitives, expert-authored skills, specialist agents, and evidence-backed workflows to design, build, test, and maintain professional software.

## Project Status

| Dimension | Current State |
| :--- | :--- |
| **Current Phase** | **E2 — Specialist Engineering Agents** (`verified` locally; awaiting human acceptance) |
| **Completed Phases** | `E0` (`accepted`), `E1` (`verified` & audit-reconciled), `E2` (`verified`) |
| **Planned Phases (Not Implemented)** | `E3` Dynamic Workflows, `E4` Project Intelligence & Continuity, `E5` ChatGPT & GitHub Collaboration, `E6` Practical Validation, `E7` Optimization & Distribution |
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
├── plugin.json                              # Strict Antigravity v1 plugin manifest
├── README.md                                # Plugin overview (this file)
├── AGENTS.md                                # Repository-scoped always-on rule (no frontmatter)
├── START_HERE.md                            # Session onboarding and handoff guide
├── CONTINUATION_STATE.json                  # Machine-readable project state & checkpoint ledger
├── .gitignore                               # Windows, Python, Node, IDE, and secret ignores
├── assets/
│   └── logo.svg                             # 128x128 transparent high-contrast plugin icon
├── agents/
│   ├── product-researcher.md                # Read-only product intelligence & SDK docs agent
│   ├── requirements-engineer.md             # Read-only scope & acceptance-criteria agent
│   ├── system-architect.md                  # Read-only system, API & schema architecture agent
│   ├── software-implementer.md              # Sandboxed TDD backend/systems/CLI implementer
│   ├── ui-design-engineer.md                # Sandboxed web/mobile UI/UX implementer
│   ├── security-integration-reviewer.md     # Read-only source + sandboxed security/test reviewer
│   └── acceptance-auditor.md                # Strictly read-only independent acceptance auditor
├── rules/
│   └── AGENTS.md                            # Compact plugin runtime routing rules (no frontmatter)
├── skills/
│   └── engineering-router/
│       ├── SKILL.md                         # Hybrid native-first skill routing instructions
│       ├── references/
│       │   ├── routing-matrix.json          # 99-capability routing, dependency & conflict matrix
│       │   └── fallback-playbooks.md        # Graceful degradation playbooks (LIM-001..LIM-008)
│       └── scripts/
│           └── resolve_route.py             # Deterministic CWD-independent route resolver
├── schemas/
│   ├── continuation-state.schema.json       # JSON Schema (Draft 2020-12) for CONTINUATION_STATE.json
│   ├── routing-matrix.schema.json           # JSON Schema (Draft 2020-12) for routing-matrix.json
│   └── agent-frontmatter.schema.json        # JSON Schema (Draft 2020-12) for agents/*.md
├── scripts/
│   └── validate_plugin.py                   # Zero-dependency Windows-native repository validator
├── tests/
│   ├── test_e1_routing.py                   # 24 unit tests (coverage, CLI, 16 scenarios & 5 audit fixes)
│   └── test_e2_agents.py                    # 5 unit tests (agent schema, tools & role isolation)
└── docs/
    ├── architecture.md                      # Layered system & Antigravity plugin topology
    ├── capability-registry.md               # Empirical inventory of local runtime, plugins & skills
    ├── skill-integration-strategy.md        # Non-duplication routing & fallback composition rules
    ├── routing-taxonomy.md                  # E1 intents, stacks, slots, caps & conflict rules
    ├── agent-architecture.md                # E2 7-agent role architecture & tool boundaries
    ├── e1-verification-report.md            # Executed E1 verification & budget evidence
    ├── e1-audit-reconciliation.md           # Triage & resolution of 6 independent E1 audit findings
    ├── e2-verification-report.md            # Executed E2 validation & bounded live subagent report
    ├── engineering-decision-register.md     # Architectural Decision Records (ADR-001 through ADR-013)
    ├── roadmap.md                           # Phased E0–E7 decomposition into measurable packages
    ├── acceptance-criteria.md               # Measurable pass/fail gates for E0–E2 & planned phases
    └── validation-strategy.md               # Multi-layer local, schema, and CLI validation strategy
```

> **Note on deferred plugin subdirectories:** `workflows/` and `hooks.json` are intentionally omitted until Phases `E3`–`E4` so no empty stubs or untested runtime definitions are shipped prematurely.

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

## Boundaries & Non-Goals (Current Phase E2)

- Does **not** modify the global `Universal Software Engineering Constitution` (`RULE[user_global]`), `~/.gemini/config/`, installed plugins, or third-party skills.
- Does **not** install `engineering-os` globally yet.
- Does **not** introduce paid services or unsupported Antigravity manifest fields.
