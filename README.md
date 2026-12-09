# Engineering-OS

A reusable, technology-independent engineering orchestration plugin for **Google Antigravity** that coordinates native runtime primitives, expert-authored skills, specialist agents, and evidence-backed workflows to design, build, test, and maintain professional software.

## Project Status

| Dimension | Current State |
| :--- | :--- |
| **Current Phase** | **E0 — Foundation and Architecture** (`verified` locally; awaiting human acceptance) |
| **Implemented Phases** | `E0` only |
| **Planned Phases (Not Implemented)** | `E1` Skill Routing, `E2` Specialist Agents, `E3` Dynamic Workflows, `E4` Project Intelligence & Continuity, `E5` ChatGPT & GitHub Collaboration, `E6` Practical Validation, `E7` Optimization & Distribution |
| **Global Installation** | Not installed globally yet (`git.globallyInstalled: false`) |
| **Remote Publishing** | Not published to GitHub yet (`git.remotePublished: false`) |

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
├── schemas/
│   └── continuation-state.schema.json       # JSON Schema (Draft 2020-12) for CONTINUATION_STATE.json
├── scripts/
│   └── validate_plugin.py                   # Zero-dependency Windows-native repository validator
└── docs/
    ├── architecture.md                      # Layered system & Antigravity plugin topology
    ├── capability-registry.md               # Empirical inventory of local runtime, plugins & skills
    ├── skill-integration-strategy.md        # Non-duplication routing & fallback composition rules
    ├── engineering-decision-register.md     # Architectural Decision Records (ADR-001 through ADR-011)
    ├── roadmap.md                           # Phased E0–E7 decomposition into measurable packages
    ├── acceptance-criteria.md               # Measurable pass/fail gates for E0 and planned phases
    └── validation-strategy.md               # Multi-layer local, schema, and CLI validation strategy
```

> **Note on deferred plugin subdirectories:** Per `ADR-003`, `skills/`, `agents/`, `rules/`, `hooks.json`, and `mcp_config.json` are intentionally omitted in Phase E0 so no empty stubs or untested runtime definitions are shipped prematurely. They will be introduced in Phases `E1`–`E4`.

## Quick Verification

Run the Windows-native validation suite from the repository root:

```powershell
python scripts/validate_plugin.py
```

When the Antigravity CLI (`agy`) is available on `PATH`, run strict native manifest validation as well:

```powershell
agy plugin validate --strict .
```

## Boundaries & Non-Goals (Phase E0)

- Does **not** modify the global `Universal Software Engineering Constitution` (`RULE[user_global]`), `~/.gemini/config/`, installed plugins, or third-party skills.
- Does **not** install `engineering-os` globally or publish to GitHub.
- Does **not** introduce paid services or unsupported Antigravity manifest fields.
