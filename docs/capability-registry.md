# Engineering-OS Capability Registry

This registry records the **empirically inspected** capabilities on this workstation as of `2026-12-09`. Nothing is marked operational unless verified directly in tool output or local filesystem inspection.

## 1. Status Taxonomy

| Status | Meaning |
| :--- | :--- |
| `verified-operational` | Invoked live during Phase E0 and confirmed working |
| `active-connected` | Registered as an active MCP/runtime tool in this session; not yet invoked live |
| `installed-operational` | Present on disk as pure Markdown guidance / local binary with no unmet runtime dependency |
| `installed-sandbox-constrained` | Installed, but full execution requires network access or external binary access restricted in standard sandbox |
| `registered-auth-unverified` | Registered in active MCP tool list, but account/auth status is unconfirmed |
| `degraded` | Skills or definitions are installed, but a required companion MCP server or runtime tool is missing |
| `unavailable` | Not installed or fails execution on this host |

## 2. Host Environment & CLI Tools

| Tool / Surface | Observed Version / State | Status | Notes & Workarounds |
| :--- | :--- | :--- | :--- |
| Operating System | Windows | `verified-operational` | Native target environment |
| Shell | PowerShell `5.1.26100.9818` | `verified-operational` | Use `;` instead of `&&` / `||` |
| `git` | `2.55.0.windows.5` | `verified-operational` | Configured identity: `Sonkhe-Shongwe` |
| `python` | `Python 3.12.3` | `verified-operational` | Standard library available offline |
| `python3` | WindowsApps alias (`ResourceUnavailable`) | `unavailable` | Host `python3` broken in shell (`LIM-003`), while `run_workflow` uses bundled Python `3.13.18` cleanly (`E3.1` verified) |
| `node` / `npm` / `npx` | Node `v24.22.0`, `npm.ps1`, `npx.ps1` | `installed-sandbox-constrained` | Local binary works; remote `@latest` installs need network |
| `uv` | `uv.exe` (`~/.local/bin/uv.exe`) | `installed-operational` | Present on PATH |
| `agy` (Antigravity CLI) | `1.5.27` (`%LOCALAPPDATA%\agy\bin\agy.exe`) | `verified-operational` | Installed via official `install.ps1` (`LIM-001` resolved); `agy plugin validate --strict` passed (`0` findings on staged & installed `v0.6.2` payload) |
| `gh` (GitHub CLI) | Installed; `config.yml` access denied in sandbox | `installed-sandbox-constrained` | Blocked in standard sandbox; remote publishing out of E0 scope |
| `jq` | Not installed | `unavailable` | Replaced by Python `json` module |
| `bash` | `WindowsApps\bash.exe` (WSL launcher) | `installed-sandbox-constrained` | Avoid in Engineering-OS scripts/hooks |

## 3. Antigravity Native Runtime & Built-In Skills

- **Execution Model:** Dual-phase Orchestrator (Planning + Execution) with `enter_plan_mode`, `update_steps`, `update_focus`, `ask_question`, `schedule`, and `swarm` (only when `/swarm` is active). Status: `verified-operational`.
- **Built-In Subagents (`4`):** `self`, `research` (read-only sandbox), `browser` (built-in webview agent; `Model: "flash"` default), `image-generator`, plus runtime `define_subagent`. Status: `active-connected`.
- **Dynamic Workflows (`run_workflow`):** Status: **`verified-operational`** (`E3.1`–`E3.4`). Empirically uses Antigravity's bundled Python `3.13.18` runtime rather than the broken `python3.exe` Store alias; supports `parallel()`, `pipeline()`, `trajectory()`, JSON-schema `finish` outputs, and `workspace="branch"` worktree isolation on Windows (`LIM-008`: custom un-installed `agents/*.md` `type_name` does not resolve until globally installed).
- **Built-In Skills (`13`):** `agy-customizations`, `antigravity-guide`, `automation`, `conversations`, `generative_ui`, `mcp-app-development`, `migrate-agent-settings`, `migrate-workflows`, `plugin`, `run-workflow`, `swarm_monitor`, `swarm_pane`, `ui-plugin-navigation`. Status: `installed-operational`.

## 4. Global Governance

- **Universal Software Engineering Constitution (`RULE[user_global]`):** Active across 11 sections (Engineering Autonomy, Ambition, Research & Technical Accuracy, Methodology, Intelligent Delegation, Design Quality, Verification & Correctness, Project Continuity, Cost & Resource Discipline, Security & Approval Boundaries, Definition of Completion). Status: `verified-operational`.

## 5. Installed Plugins (`7` in `~/.gemini/config/plugins/`)

| Plugin | Version | Skills | MCP Server | Empirical Status | Observations & Fallbacks |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `superpowers` | `7.0.2-agy.a9b6a98c` | `15` | None | `installed-operational` (with Windows hook caveat) | Skills: `brainstorming`, `diagnosing-superpowers`, `dispatching-parallel-agents`, `executing-plans`, `finishing-a-development-branch`, `receiving-code-review`, `requesting-code-review`, `subagent-driven-development`, `systematic-debugging`, `test-driven-development`, `using-git-worktrees`, `using-superpowers`, `verification-before-completion`, `writing-plans`, `writing-skills`. `hooks.json` invokes `bash ./hooks/session-start-jetski.sh` (`LIM-006`). |
| `context7` | `1.0.1` | `1` | `context7_context7` (`resolve-library-id`, `query-docs` eager) | `active-connected` | Skill: `context7-mcp`. Streamable HTTP `https://mcp.context7.com/mcp`. |
| `parallel` | `0.10.2` | `0` | `parallel_parallel-search` (7 lazy tools) | `verified-operational` | Streamable HTTP `https://mcp.parallel.ai/mcp`. `web_fetch` live-tested in E0 against official `antigravity.google` docs. |
| `modern-web-guidance-plugin` | `1.0.4` | `2` | None | `installed-sandbox-constrained` | Skills: `modern-web-guidance`, `chrome-extensions`. `modern-web-guidance` invokes `npx -y modern-web-guidance@latest` (requires npm/network; `LIM-005`). |
| `chrome-devtools-plugin` | `1.10.1` | `6` | **None configured** | `degraded` | Skills: `a11y-debugging`, `chrome-devtools`, `cookie-debugging`, `debug-optimize-lcp`, `memory-leak-debugging`, `troubleshooting`. No `mcp_config.json` in plugin, global `mcp_config.json` is empty, and no server appears in `<mcp_servers>`. Fallback: native `browser` subagent (`LIM-002`). |
| `figma` | `2.2.239-agy.82ddeba0` | `18` | `figma_figma` (lazy tools via `.antigravity-plugin/mcp_config.json`) | `registered-auth-unverified` | 18 design/FigJam/Weave/SwiftUI/shader skills. `list_plugin_accounts` returned no declared sign-ins; `whoami` untested (`LIM-007`). |

## 6. Standalone Global Skills (`37` in `~/.gemini/config/skills/`)

| Ecosystem Family | Count | Skill Names | Status | Runtime Notes |
| :--- | :--- | :--- | :--- | :--- |
| **Impeccable** | `1` | `impeccable` (`v4.13.2`, engine `0.1.36`) | `installed-sandbox-constrained` | Binary cached & SHA-256 verified (`25,366,408` bytes) at `%USERPROFILE%\.impeccable\bin\0.1.36\impeccable.exe`. Launcher outside workspace is sandbox-constrained; has documented "Launcher unavailable" fallback (`PRODUCT.md`, `DESIGN.md`, `reference/craft-floor.md`). |
| **Emil Kowalski / Motion & Design** | `17` | `animate`, `animate-expo`, `animation-performance`, `animation-vocabulary`, `apple-design`, `ask-sonner`, `break-ui`, `choreograph`, `emil-design-eng`, `find-animation-opportunities`, `fix-layout-shift`, `gestures`, `improve-animations`, `interrupt-ui`, `mobile-native`, `remove-animations`, `write-swift` | `installed-operational` | Pure Markdown guidance & rubrics; zero external binary blockers. |
| **Vercel Engineering** | `3` | `vercel-composition-patterns`, `vercel-react-best-practices`, `web-design-guidelines` | `installed-operational` | Pure Markdown guidance for React/Next.js and UI review. |
| **Supabase** | `1` | `supabase-postgres-best-practices` | `installed-operational` | Pure Markdown Postgres/RLS/schema/index guidance. |
| **Trail of Bits** | `8` | `code-maturity-assessor`, `differential-review`, `modern-cpp`, `modern-python`, `property-based-testing`, `rust-review`, `spec-to-code-compliance`, `supply-chain-risk-auditor` | `installed-operational` | Pure Markdown engineering & security review methodologies. |
| **Wshobson** | `6` | `api-design-principles`, `architecture-patterns`, `deployment-pipeline-design`, `github-actions-templates`, `ml-pipeline-workflow`, `nodejs-backend-patterns` | `installed-operational` | Pure Markdown architecture, backend, ML, and CI/CD guidance. |
| **Ecosystem Discovery** | `1` | `find-skills` | `installed-sandbox-constrained` | Uses `npx skills find/add/update` requiring network access (`LIM-005`). |

## 7. Summary Totals & Degradation Ledger

- **Discovered Global/Built-In Skills Total:** `92` (`13` built-in + `42` plugin-bundled + `37` standalone global).
- **Engineering-OS Plugin Skills (`globallyInstalled: true`):** `7` (`engineering-router`, `eos-init`, `eos-continue`, `eos-checkpoint`, `eos-status`, `eos-handover`, `eos-audit`). Installed globally in `%USERPROFILE%\.gemini\config\plugins\engineering-os\` (`v0.6.2`, `36` files) with verified backups; auto-discovered in fresh Antigravity sessions (`<user_rules>`, `7` `<skills>`, `7` `<subagents>`, live `PreToolUse` hook firing, live `eos-continue` + `engineering-router` skill runs), with `3/7` specialist agents (`acceptance-auditor`, `requirements-engineer`, `security-integration-reviewer`) invoking natively via `run_workflow` while `4/7` (`product-researcher`, `system-architect`, `software-implementer`, `ui-design-engineer`) fail executor startup on `call_mcp_tool` (`LIM-012`; see [e6-runtime-readiness-report.md](e6-runtime-readiness-report.md)).
- **Active MCP Servers:** `3` (`context7_context7`, `parallel_parallel-search`, `figma_figma`).
- **Immediate Attention / Degradation Items:**
  1. `chrome-devtools-plugin` lacks an active MCP server (`LIM-002`) — route runtime UI inspection to `browser` subagent until configured.
  2. `LIM-012` invalid `call_mcp_tool` in `4/7` `agents/*.md` `tools:` frontmatter — Antigravity's executor rejects `call_mcp_tool` (`unknown component: tool "call_mcp_tool" not found in registry`) and expects `inheritMcp: true` instead; use the verified `3` working custom agents + built-in `research`/`self` in `run_workflow` until an authorized source patch removes `call_mcp_tool` and upgrades the global install.
  3. `python3.exe` alias failure in shell (`LIM-003`) — `run_workflow` runtime resolved this via bundled Python `3.13.18` (`E3.1`); standalone scripts continue using `python`.
  4. Windows Standard Sandbox `asyncio` / `socket.socketpair` loopback block (`LIM-009`) — offline Python tests use socket-free bounded coroutine execution instead of `asyncio.run()`.
  5. `run_workflow` `agent()` lacks native per-call wall-clock timeout (`LIM-010`) — hard OS timeouts apply to local `subprocess.run()` and `hooks.json` handlers while multi-agent workflows use cooperative `deadline_sec` bounds.
  6. `PreToolUse` hook enforcement boundary (`LIM-011`) — hook guards prevent targeted accidental mutations but do not isolate arbitrary indirect terminal commands; OS workspace sandbox and `sourceTreeSha256` freshness verification remain the authoritative integrity controls.
