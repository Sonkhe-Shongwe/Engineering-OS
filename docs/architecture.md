# Engineering-OS Architecture

## 1. Architectural Principles

1. **Orchestration Over Duplication:** Coordinate existing Antigravity primitives, installed plugins, MCP servers, and standalone global skills rather than copying or modifying third-party skill content.
2. **Progressive Disclosure & Context Discipline:** Keep always-on rules compact (`AGENTS.md` strictly `< 24 KB`, aggregate rules budget `< 20,000` tokens) and load specialist skills, references, and schemas on demand.
3. **Technology-Independent Core:** Separate engineering lifecycle orchestration (research, requirements, architecture, verification, continuity) from language- and framework-specific adapters supplied by routed specialist skills.
4. **Windows-Native First:** Support Windows (`PowerShell 5.1`, `Python 3.12` via `python`, `Git`) natively with zero hard dependencies on `bash`, `jq`, or the broken `python3.exe` Windows Store alias.
5. **Evidence-Backed Progression:** Enforce explicit verification gates between `proposed`, `implemented`, `tested`, `verified`, and `accepted` states.
6. **Zero Additional Cost:** Operate entirely within installed local runtimes and existing free/hosted Antigravity MCP integrations.
7. **Cross-Platform Continuity & Asynchronous Multi-Agent Collaboration:** Design all state, architectural decisions, handovers, and acceptance evidence as versioned, machine-readable repository artifacts with private GitHub repositories serving as the authoritative shared checkpoint and communication layer for published project state—never assuming access to uncommitted local work or real-time inter-agent communication, at zero additional expenditure.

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
| 9 | Independent acceptance auditing | `E2`–`E3`, `E5` | Dedicated read-only Acceptance Auditor subagent (`tools` omit file-edit tools) + `/eos-audit` verification separation | Planned |
| 10 | Persistent project knowledge & continuity | `E0`, `E4` | Universal versioned `CONTINUATION_STATE.json`, persistent ADRs/specs/evidence, repository reconciliation, and `/eos-init`, `/eos-continue`, `/eos-checkpoint`, `/eos-status` | Foundation (`E0`) |
| 11 | ChatGPT & GitHub collaboration | `E5` | Private GitHub authoritative published state, structured bidirectional handovers (`/eos-handover`), branch ownership safeguards, and untrusted-input trust boundary | Planned |
| 12 | Automated engineering safeguards | `E0`, `E4` | `validate_plugin.py` (`E0`), Windows-native `hooks.json` (`PreToolUse`/`Stop`, concurrent modification & branch-ownership guards in `E4`) | Foundation (`E0`) |

## 5. Cross-Platform Project Continuity & Multi-Agent Collaboration Architecture

Cross-platform project continuity and asynchronous multi-agent collaboration are first-class architectural requirements of Engineering-OS, realized cleanly in Phases `E4` and `E5` while constraining `E1`–`E3` interfaces:

1. **Authoritative Shared State Model (Zero Cost):** Local development pairs with **private GitHub repositories** as durable shared project knowledge and the authoritative checkpoint and communication layer for *published* project state (standard Git + private GitHub repositories, requiring zero paid services).
2. **Explicit Non-Assumptions & Trust Boundaries:**
   - **Never assume uncommitted local work is visible:** External agents, models, and workstations see only committed and pushed repository state (or explicitly exported handover artifacts). Uncommitted or unpushed local changes are strictly local-only until reconciled and checkpointed.
   - **Never claim direct real-time inter-agent communication:** Interoperability across Antigravity, ChatGPT, and other compatible engineering agents is strictly asynchronous, artifact-mediated, and repository-reconciled.
3. **Universal Versioned Continuation Protocol:** Versioned, schema-validated `CONTINUATION_STATE.json` paired with persistent ADRs, specifications, acceptance evidence, and progress records enables deterministic recovery across conversations, AI models, computers, and development environments.
4. **Structured Bidirectional Engineering Handovers:** Outbound and inbound handover packets use a deterministic, secret-scrubbed, versioned format anchored to Git commit SHAs/tags, requiring repository reconciliation and trust-boundary validation before resuming or applying external proposals.
5. **Branch Ownership, Concurrent Modification Safeguards & Independent Auditing:** Explicit branch ownership/lease metadata, divergence and dirty-tree reconciliation checks prior to checkpointing, interruption-safe atomic state updates, and strict separation between implementer roles and read-only independent acceptance auditing.
6. **Compatibility with Existing Repositories & Governance:** Non-destructive adoption/overlay mode detects and preserves existing `AGENTS.md` / `GEMINI.md`, ADR logs, CI workflows, and branch protection policies without overwriting established project governance.
7. **Planned Reusable Lifecycle Command Surface (`E4`–`E5`, via native Antigravity plugin skills `/<skill-name>` — not implemented in E0):**
   - `/eos-init`: Non-destructive initialization in new or existing governed repositories.
   - `/eos-continue`: Repository reconciliation, state loading, and interruption recovery across sessions, models, or machines.
   - `/eos-checkpoint`: Dirty-tree/divergence checks, validation gate execution, and interruption-safe state checkpointing.
   - `/eos-handover`: Secret-scrubbed outbound handover generation and reconciled inbound packet ingestion for Antigravity, ChatGPT, and compatible agents.
   - `/eos-audit`: Independent implementation vs acceptance verification using read-only auditor boundaries.
   - `/eos-status`: Concise, evidence-backed status reporting from machine-readable project state.
8. **Architectural Implications for Phases `E1`–`E3` (Design Constraints Only — Not Implemented in E0):**
   - **`E1` (Skill Routing):** Reserve clean intent categories in the routing taxonomy for continuity, handover, repository reconciliation, and existing-repo governance preservation without duplicating or overwriting host rules.
   - **`E2` (Specialist Agents):** Enforce strict separation between implementer subagents and the read-only independent Acceptance Auditor (`tools` omit file-edit tools), and require subagents to cite committed/verifiable repository evidence rather than ephemeral chat context.
   - **`E3` (Dynamic Workflows):** Emit structured, schema-validated progress and acceptance-evidence outputs compatible with the universal continuation protocol, and isolate parallel workers on `workspace="branch"` with explicit branch-ownership metadata to prevent concurrent modification collisions.

## 6. Multi-Project Isolation & Framework-Version Compatibility Architecture

Multiple completely independent software repositories (for example, a **Weather App** and a **Device Monitoring App**) can consume the same shared `engineering-os` plugin installation without ever cross-contaminating project state:

1. **Strict Six-Dimension Per-Repository Isolation:** Shared framework rules, skills, specialist agents, and dynamic workflows must resolve target state strictly from the active target workspace (`WORKSPACES[0]` / explicit `repositoryRoot`) and keep these six dimensions isolated per repository:
   - **Repository Identity & Working Directory:** Canonical repository identifier, remote origin, and workspace root.
   - **Requirements & Architecture:** Product specs, architecture docs, and ADRs stored inside each repository's own tree.
   - **Continuation State & Engineering History:** Per-repository `CONTINUATION_STATE.json` and progress ledgers — never merged into a global singleton or stored inside the Engineering-OS plugin directory.
   - **Branch Ownership & Checkpoints:** Independent Git branches, branch-ownership leases, tags, and commit SHAs per repository.
   - **Development Environments & Credentials:** Distinct `.env`, runtime toolchains, secrets, and MCP/account bindings per project, never cached in shared plugin files.
   - **Verification Evidence & Acceptance Criteria:** Independent test reports, runtime/browser checks, and acceptance scorecards tied solely to that repository's commit SHA.
2. **Stateless Shared Plugin Design:** The `engineering-os` plugin directory (`skills/`, `agents/`, `rules/`, `workflows/`) must remain read-only/stateless with respect to target repositories. Project-specific outputs are scoped strictly to the target repository (or its explicitly isolated workflow branch) and never persisted inside `engineering-os`.
3. **Framework-Version Compatibility (`E4` & `E5` Contract):** Every target-repo continuation manifest (`E4`) and bidirectional handover packet (`E5`) records `schemaVersion`, `frameworkVersion` (the `engineering-os` plugin semver), and `repositoryIdentity`. `E4` reconciliation and `E5` handover validation must verify compatibility across framework upgrades and reject mismatched `repositoryIdentity` or incompatible major `schemaVersion` payloads before applying state or resuming work.

## 7. Windows & Sandbox Compatibility Model

1. **Dual-Mode Execution Awareness:** Standard sandbox mode permits full read/write inside the workspace and scratch/artifact directories with no network access and no arbitrary external writes. Commands requiring network or out-of-workspace binaries (`npx`, `impeccable.exe`, `gh`) either use documented offline fallbacks or run with explicit sandbox bypass only when authorized.
2. **Python Binary Discipline:** Always invoke `python` (`3.12.3` verified). Never invoke `python3` in local scripts because `python3.exe` is an inaccessible Windows Store alias on this workstation; resolving this for `run_workflow` is an explicit prerequisite (`E3.1`).
3. **No POSIX Assumptions:** Repository scripts and future `hooks.json` entries must run via `python` or `cmd /c` / PowerShell 5.1 without `bash`, `sh`, or `jq`.
