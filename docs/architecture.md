# Engineering-OS Architecture

## 1. Architectural Principles

1. **Orchestration Over Duplication:** Coordinate existing Antigravity primitives, installed plugins, MCP servers, and standalone global skills rather than copying or modifying third-party skill content.
2. **Progressive Disclosure & Context Discipline:** Keep always-on rules compact (`AGENTS.md` strictly `< 24 KB`, aggregate rules budget `< 20,000` tokens) and load specialist skills, references, and schemas on demand.
3. **Technology-Independent Core:** Separate engineering lifecycle orchestration (research, requirements, architecture, verification, continuity) from language- and framework-specific adapters supplied by routed specialist skills.
4. **Windows-Native First:** Support Windows (`PowerShell 5.1`, `Python 3.12` via `python`, `Git`) natively with zero hard dependencies on `bash`, `jq`, or the broken `python3.exe` Windows Store alias.
5. **Evidence-Backed Progression:** Enforce explicit verification gates between `proposed`, `implemented`, `tested`, `verified`, and `accepted` states.
6. **Zero Additional Cost:** Operate entirely within installed local runtimes and existing free/hosted Antigravity MCP integrations.

## 2. Layered System Architecture

```mermaid
flowchart TD
    L0["Layer 0: Governance (Global Constitution + Repo AGENTS.md)"]
    L1["Layer 1: Antigravity Runtime (Orchestrator, Subagents, Browser, Terminal Sandbox, Workflows, MCP)"]
    L2["Layer 2: Engineering-OS Orchestration (E1 Router, E2 Agents, E3 Workflows, E4 Continuity, E5 Collab)"]
    L3["Layer 3: Installed Ecosystem (Superpowers, Context7, Parallel, MWG, Impeccable, Emil, Vercel, Supabase, ToB, Wshobson, Figma)"]

    L0 --> L1
    L1 --> L2
    L2 --> L3
```

### Layer Responsibilities

- **Layer 0 — Governance:** Global `Universal Software Engineering Constitution` (`RULE[user_global]`) defines universal engineering autonomy, verification, security, and completion standards. Repository [AGENTS.md](../AGENTS.md) adds workspace-specific constraints without duplicating or overriding global governance.
- **Layer 1 — Antigravity Native Runtime:** Provides dual-phase plan/execute orchestration, built-in subagents (`self`, `research`, `browser`, `image-generator`), `define_subagent`, PowerShell 5.1 terminal sandbox, `run_workflow`, and MCP transport.
- **Layer 2 — Engineering-OS Orchestration (Phases E0–E5):** Packages deterministic skill routing (`E1`), custom role-scoped subagents (`E2`), reusable multi-stage dynamic workflows (`E3`), continuity & Windows-native safeguard hooks (`E4`), and structured external collaboration packets (`E5`).
- **Layer 3 — Specialist Ecosystem:** 92 discovered skills (13 built-in, 42 plugin-bundled, 37 standalone global) plus 3 active MCP servers (`context7_context7`, `parallel_parallel-search`, `figma_figma`) inventoried in [capability-registry.md](capability-registry.md).

## 3. Native Antigravity Plugin Topology

Engineering-OS conforms strictly to the official Antigravity plugin specification (`https://antigravity.google/schemas/v1/plugin.json`).

### Phase E0 Active Surface (Implemented)

- [plugin.json](../plugin.json) — strict v1 manifest (`additionalProperties: false`).
- [assets/logo.svg](../assets/logo.svg) — `128x128` square transparent SVG icon.
- [README.md](../README.md) — user-facing plugin documentation (UI/Marketplace display; never auto-injected into agent context).
- [AGENTS.md](../AGENTS.md) — plain Markdown workspace rule (`no` YAML frontmatter, `<= 24,000` bytes).
- [START_HERE.md](../START_HERE.md) & [CONTINUATION_STATE.json](../CONTINUATION_STATE.json) — deterministic session continuity protocol backed by [schemas/continuation-state.schema.json](../schemas/continuation-state.schema.json).
- [scripts/validate_plugin.py](../scripts/validate_plugin.py) — zero-dependency validation suite.

### Deferred Plugin Directories (Phases E1–E4 — Not Created in E0)

Per [engineering-decision-register.md](engineering-decision-register.md) (`ADR-003`), runtime plugin subdirectories are deferred until their governing phase to avoid shipping empty stubs:

| Component Path | Planned Phase | Antigravity Discovery & Format Constraint |
| :--- | :--- | :--- |
| `skills/<skill-name>/SKILL.md` | `E1`, `E4`, `E5` | One-level scan inside `skills/`; YAML frontmatter `name` must match folder name |
| `rules/AGENTS.md` or `rules/<rule>.md` | `E1` | `AGENTS.md` uses no frontmatter; `rules/*.md` requires valid `trigger` (`always_on \| model_decision \| glob \| manual`) and string `globs` |
| `agents/<agent-name>.md` | `E2` | One-level scan; YAML frontmatter (`name`, `description`, `model`, `tools`, `subagent`, `mainAgent`, `commandExecutionPolicy`) with exact verified built-in tool names |
| `workflows/*.py` | `E3` | Dynamic workflow scripts using `phase`, `agent`, `parallel`, `pipeline`, `trajectory` after Windows `python3` alias verification (`E3.1`) |
| `hooks.json` | `E4` | Must live directly at plugin root; executed via `cmd /c` on Windows; strict camelCase protojson stdin/stdout |

## 4. Target Capabilities Mapping

| # | Target Capability | Primary Phase | Antigravity Mechanism & Ecosystem Leverage | E0 Status |
| :--- | :--- | :--- | :--- | :--- |
| 1 | Intelligent skill selection & routing | `E1` | `skills/engineering-router/SKILL.md` + `rules/AGENTS.md` routing to all 92 skills | Planned |
| 2 | Comprehensive product research & intelligence | `E1`–`E3` | `parallel_parallel-search`, `context7_context7`, `research` subagent, `impeccable:init` | Planned |
| 3 | Requirements engineering | `E2`–`E3` | `superpowers:brainstorming`, `writing-plans`, `spec-to-code-compliance`, Requirements Agent | Planned |
| 4 | Software & system architecture | `E2`–`E3` | `architecture-patterns`, `api-design-principles`, `supabase-postgres-best-practices`, Architect Agent | Planned |
| 5 | Professional UI/UX orchestration | `E1`–`E3` | `modern-web-guidance`, `impeccable`, Emil Kowalski suite, Vercel, `figma`, `browser` | Planned |
| 6 | Specialist engineering agents | `E2` | Custom `agents/*.md` subagents with scoped `tools` and `model` tiers | Planned |
| 7 | Autonomous multi-stage workflows | `E3` | `run_workflow` Python scripts (`parallel()`, `pipeline()`, `workspace="branch"`) | Planned |
| 8 | System integration & verification | `E2`–`E3` | `superpowers:verification-before-completion`, `differential-review`, `browser` / DevTools | Planned |
| 9 | Independent acceptance auditing | `E2`–`E3` | Dedicated read-only Acceptance Auditor subagent (`tools` omit file-edit tools) | Planned |
| 10 | Persistent project knowledge & continuity | `E0`, `E4` | `START_HERE.md`, `CONTINUATION_STATE.json`, schema validation, E4 state sync | Foundation (`E0`) |
| 11 | ChatGPT & GitHub collaboration | `E5` | Structured handoff packets, PR/issue templates, untrusted-input trust boundary | Planned |
| 12 | Automated engineering safeguards | `E0`, `E4` | `validate_plugin.py` (`E0`), Windows-native `hooks.json` (`PreToolUse`/`Stop` in `E4`) | Foundation (`E0`) |

## 5. Windows & Sandbox Compatibility Model

1. **Dual-Mode Execution Awareness:** Standard sandbox mode permits full read/write inside the workspace and scratch/artifact directories with no network access and no arbitrary external writes. Commands requiring network or out-of-workspace binaries (`npx`, `impeccable.exe`, `gh`) either use documented offline fallbacks or run with explicit sandbox bypass only when authorized.
2. **Python Binary Discipline:** Always invoke `python` (`3.12.3` verified). Never invoke `python3` in local scripts because `python3.exe` is an inaccessible Windows Store alias on this workstation; resolving this for `run_workflow` is an explicit prerequisite (`E3.1`).
3. **No POSIX Assumptions:** Repository scripts and future `hooks.json` entries must run via `python` or `cmd /c` / PowerShell 5.1 without `bash`, `sh`, or `jq`.
