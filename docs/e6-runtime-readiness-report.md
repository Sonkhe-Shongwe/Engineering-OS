# Phase E6 Runtime Readiness & AcademIQ Compatibility Report

- **Date:** `2026-12-09`
- **Framework Version:** `engineering-os` `v0.6.3`
- **Scope:** Empirical investigation of `LIM-001` (`agy` CLI), `LIM-008` (Antigravity global plugin discovery, `run_workflow` custom `type_name`, hooks, and cross-workspace isolation), controlled global installation of `engineering-os` `v0.6.2`, and non-destructive **AcademIQ** E6 validation readiness.

---

## 1. `LIM-001` Resolution: Antigravity CLI (`agy`)

- **Installation & Binary Verification:** Following owner authorization, executed the official Windows installer (`irm https://antigravity.google/cli/install.ps1 | iex`). Confirmed SHA-512 verification and installation at `%LOCALAPPDATA%\agy\bin\agy.exe` (`agy --version`: **`1.5.27`**). Note: active shells opened prior to installation invoke the explicit binary path (`%LOCALAPPDATA%\agy\bin\agy.exe`) until the terminal session restarts to pick up `PATH`.
- **Official Strict Validation Results (`agy plugin validate`):**
  - **Staged Clean Runtime Payload (`36` files, `35` required runtime paths including `workflows/`):** `agy plugin validate --strict <staged-dir>` exited **`0`** (`skills 7 · agents 7 · rules 1 · hooks 2 · mcpServers 0 · sidecars 0`, `Validation passed`, `findings: []`).
  - **Installed Global Payload (`%USERPROFILE%\.gemini\config\plugins\engineering-os`):** `agy plugin validate --strict` exited **`0`** with identical component counts and `0` findings.
  - **Source Repository Root (`.`):** `agy plugin validate --json .` exited **`0`** with only the documented multi-tool repository warning on root `AGENTS.md` (`rules/AGENTS.md` is the active plugin rule).
- **Status:** `LIM-001` **resolved**; [scripts/validate_plugin.py](../scripts/validate_plugin.py) remains synchronized for offline CI/sandbox checks.

---

## 2. Controlled Global Installation, Safety Verification & Live Runtime Probes (`LIM-008`)

### 2.1 Reversible Backup, Swap Hardening & Controlled Global Install

1. **Install Helper Hardening ([eos_install_helper.py](../scripts/eos_install_helper.py)):** Added pre-mutation SHA-256 backup verification (`_verify_backup_integrity`, `verify-backup`), isolated `stage` command, preserve-on-failure rename swap in `cmd_install`, and pre-swap backup hash validation + current-install preservation on failed rollback in `cmd_rollback` (`7/7` fixture tests pass in [test_e6_install_rollback.py](../tests/test_e6_install_rollback.py)).
2. **Pre-Install Backup Verification:** Executed `eos_install_helper.py backup` + `verify-backup` to `%USERPROFILE%\.gemini\config\backups\pre-eos-20261209-172439` (`hadPriorInstall: false`, `hadConfigJson: true`, `siblingPlugins`: all `6` existing plugins recorded with per-file SHA-256 manifests).
3. **Official `agy plugin install` Probe & Controlled Fallback:**
   - Invoked `agy.exe plugin install <staged-dir>`; it exited **`1`** on Windows (`Error: failed to copy plugin: installing the plugin to ...: rename .../plugin .../engineering-os: Access is denied`) while leaving `%USERPROFILE%\.gemini\config\plugins\` untouched.
   - Executed controlled fallback via official manual global plugin placement (`eos_install_helper.py install --source . --config-root "%USERPROFILE%\.gemini\config" --backup-dir "%USERPROFILE%\.gemini\config\backups\pre-eos-20261209-172623-helper" --confirm-global-install`): staged and verified **`36/36`** runtime files (including all `4` `workflows/*.py` scripts, `README.md`, `plugin.json`, `hooks.json`, `assets/logo.svg`, `rules/AGENTS.md`, `7` skills, `7` agents, `scripts/`, and `schemas/`), excluding `.git/`, `.eos/`, `tests/`, `docs/`, root `AGENTS.md`, `START_HERE.md`, and `CONTINUATION_STATE.json`.
   - Verified post-install that all **`6` sibling plugins** (`chrome-devtools-plugin`, `context7`, `figma`, `modern-web-guidance-plugin`, `parallel`, `superpowers`) match their pre-install backup SHA-256 hashes identically.

### 2.2 Live Discovery (`agy plugin list` & Language Server `GetAllPlugins`)

| Surface / Workspace | Mechanism Tested | Observed Result |
| :--- | :--- | :--- |
| **`agy plugin list --json`** | Global CLI registry | `engineering-os` listed (`enabled: true`, `version: "0.6.2"`), all `7` skills, all `7` agents, `rules: ["AGENTS.md"]`, `hooks: ["eos-branch-and-safety-guard", "eos-continuity-session-hook"]`, alongside all `6` sibling plugins. |
| **Language Server `GetAllPlugins`** (`Engineering-OS`, clean `e6_1_iso_alpha`, clean `e6_1_iso_beta`) | Live RPC with zero `.agents/plugins/` directories in test repos | Discovered globally (`isGlobal: true`, `disabled: false`, `dir: "engineering-os"`) with all `7` skills, all `7` agents, `rules/AGENTS.md`, and `hooks: true`. |
| **Pre-install Workspace Probe** | Earlier `.agents/plugins.json` indirection probe | Returned `[]` (not supported by `GetAllPlugins`; replaced by global install). |

### 2.3 Live Hook Execution, `run_workflow` Custom `type_name` & Cross-Workspace Isolation

- **Globally Installed Hooks (`cmd /c python hooks/eos_hook_handler.py`):**
  - `session-start` on `Engineering-OS`: injected sanitized `[Engineering-OS Continuity] repo=Sonkhe-Shongwe/Engineering-OS | ...`.
  - `pre-tool-write`: allowed authorized workspace file write (`{"decision": "allow"}`); **denied** write inside global `PLUGIN_ROOT` (`Cross-project isolation guard`) and external `e6_1_iso_beta` (`Path containment guard`).
  - `pre-tool-command`: **denied** `git push --force origin main`; returned `force_ask` on `git push origin main`.
- **Custom Agent `run_workflow` Probe (`LIM-008` Residual Finding):** Invoked `run_workflow` (`Cwd`: clean external workspace `e6_1_iso_alpha`, `type_name="acceptance-auditor"`, `schema={"type": "string"}`, `model="flash_lite"`). Observed verbatim failure:
  - `WorkflowError: failed to resolve agent "acceptance-auditor": subagent "acceptance-auditor" not found or not allowed to be invoked`.
  - **Conclusion:** Live global discovery (`agy plugin list --json`, `GetAllPlugins`, strict validation, hooks) is operational across workspaces, while custom `type_name` resolution inside this pre-install Antigravity conversation did not recognize the newly installed plugin subagent. Testing `run_workflow` custom `type_name` in a **newly started post-install Antigravity conversation** remains an unexecuted check (`E6.1` stays `in_progress`, and workflows continue defaulting to verified `research`/`self` runtime types until confirmed in a fresh session).
- **Cross-Workspace Continuity, Routing & Handover Isolation (`e6_1_iso_alpha` vs `e6_1_iso_beta`):**
  - Executed globally installed `resolve_route.py` (`Next.js+Postgres` vs `Rust` audit), `eos_continuity.py` (`init`, `checkpoint`, `status`, `verify-integrity`), and `eos_handover.py` (`export --allow-local-draft` -> `ingest`) across two unrelated scratch Git repositories.
  - Observed distinct `repositoryIdentity.id` (`owner/iso-alpha` vs `owner/iso-beta`), distinct `sourceTreeSha256Live`, cross-repo `ingest` rejection (`Cross-repository handover rejected`), and zero stray files written inside `Engineering-OS` or `%USERPROFILE%\.gemini\config\plugins\engineering-os\`; temporary scratch workspaces were deleted after verification.

### 2.4 Post-Install Live Session Verification: Discovered vs. Invoked Capabilities

In the fresh post-install Antigravity conversation (resumed from verified GitHub HEAD `f9eacfe8c5607351d08cd53d63cd312a93a4f5ed`), runtime discovery, hook execution, skill activation, and custom specialist invocation via `run_workflow` yielded the following exact boundary:

| Capability Category | Auto-Discovered in Live Session | Live Invocation Result | Root Cause / Verified Fallback |
| :--- | :--- | :--- | :--- |
| **Plugin Runtime Rules (`rules/AGENTS.md`)** | **Yes** (`RULE[...]`) | **Active (`PASS`)** | Automatically injected in `<user_rules>` without manual file staging. |
| **Plugin Skills (`7` total)** | **Yes** (`7/7` in `<skills>`) | **Passed (`eos-continue`, `engineering-router`)** | Read installed `SKILL.md` files and ran `eos_continuity.py continue` (`integrityValid: true`, `verificationFreshness: "fresh"`) + `resolve_route.py` (`exit 0`). |
| **Lifecycle Hooks (`2` groups in `hooks.json`)** | **Yes** (`hooks: true`) | **Active (`PASS`)** | Antigravity live `PreToolUse` handler (`eos-branch-and-safety-guard`) actively intercepted and denied a shell `run_command` referencing the protected global plugin directory. |
| **Non-MCP Specialist Agents (`3/7`):** `acceptance-auditor`, `requirements-engineer`, `security-integration-reviewer` | **Yes** (`3/3` in `<subagents>`) | **Passed (`3/3` via `run_workflow`)** | All three declare valid built-in executor tools (`read_file`, `send_message`, plus `run_command` for `security-integration-reviewer`); all three executed cleanly under `run_workflow` (`model="flash_lite"`). |
| **MCP-Declaring Specialist Agents (`4/7`):** `product-researcher`, `system-architect`, `software-implementer`, `ui-design-engineer` | **Yes** (`4/4` in `<subagents>`) | **Failed executor startup (`4/4` `LIM-012`)** | Tested `product-researcher` (`run_workflow` + `invoke_subagent`) and `system-architect`, `software-implementer`, `ui-design-engineer` (`run_workflow`): all failed with `failed to resolve components: unknown component: tool "call_mcp_tool" not found in registry`. Antigravity exposes MCP tools via `inheritMcp: true` rather than a `call_mcp_tool` entry in `tools:` (`agy plugin validate` does not yet reject unmapped tool names). |
| **Built-In `run_workflow` Fallback (`research`, `self`)** | **Yes** (built-in) | **Passed (`2/2` via `run_workflow`)** | `type_name="research"` (read-only research/architecture fallback) and `type_name="self"` (implementation fallback) executed cleanly alongside the `3` working custom agents. |

- **Empirical `E6.1` Conclusion & `v0.6.3` `LIM-012` Final Patch Result:**
  - Applied the single bounded compatibility patch (`v0.6.3`): removed invalid `call_mcp_tool` from `tools:` in `agents/product-researcher.md`, `agents/system-architect.md`, `agents/software-implementer.md`, and `agents/ui-design-engineer.md` (relying on `inheritMcp: true`), synced [agent-frontmatter.schema.json](../schemas/agent-frontmatter.schema.json), [validate_plugin.py](../scripts/validate_plugin.py), and [test_e2_agents.py](../tests/test_e2_agents.py), passed `agy plugin validate --strict` (`0` findings), and upgraded global `~/.gemini/config/plugins/engineering-os/` cleanly (`pre-eos-063-20261209-182741` backup verified).
  - Running `run_workflow` across those `4` roles inside the still-active pre-upgrade conversation (`task-670`) continued returning `unknown component: tool "call_mcp_tool" not found in registry`, indicating Antigravity caches conversation-start subagent manifests in-session.
  - Per the **Product-First Stopping Rule**, dedicated framework remediation concludes here without further patch loops: retain `E6.1` `in_progress` with `LIM-012` tracked alongside the verified **`3` native custom agents + `run_workflow` `research`/`self` fallback**, and proceed directly to **AcademIQ** (`E6.2`).

### 2.5 Non-Blocking Improvement Backlog (Deferred Per Product-First Stopping Rule)

The following non-blocking items are logged for future improvement only if demonstrated as needed during real `AcademIQ` product delivery:
1. Re-verify the `4` patched `v0.6.3` `agents/*.md` roles in a fresh conversation if MCP-capable custom subagent delegation is needed during `AcademIQ` (`LIM-012`).
2. Investigate why `agy plugin install` hits Windows `Access is denied` on rename under active Language Server watchers (`LIM-008`).
3. Configure an active MCP server for `chrome-devtools-plugin` (`LIM-002`) if built-in `browser` subagent proves insufficient.
4. Verify live `figma` OAuth sign-in (`LIM-007`) only when `Figma` MCP tools are explicitly invoked for design work.

---

## 3. Maintained Global Installation, Backup, Rollback & Residual Limitations

- **Active Global Install:** `%USERPROFILE%\.gemini\config\plugins\engineering-os\` (`v0.6.3`, `36` files).
- **Verified Backups Preserved:** `%USERPROFILE%\.gemini\config\backups\pre-eos-20261209-172439`, `%USERPROFILE%\.gemini\config\backups\pre-eos-20261209-172623-helper`, and `%USERPROFILE%\.gemini\config\backups\pre-eos-063-20261209-182741`.
- **Reversible Rollback Command (external owner PowerShell session):**
  ```powershell
  python scripts/eos_install_helper.py rollback --config-root "$env:USERPROFILE\.gemini\config" --backup-dir "$env:USERPROFILE\.gemini\config\backups\pre-eos-063-20261209-182741" --confirm-global-install
  ```
  *([eos_install_helper.py](../scripts/eos_install_helper.py) validates all backup SHA-256 hashes before mutating any installed directory, restores prior `0.6.2` or pre-install state, and preserves all sibling plugins.)*
- **Residual Installation & Rollback Limitations Retained:**
  1. `agy plugin install` fails on Windows (`rename .../plugin .../engineering-os: Access is denied`) under active watchers; install/upgrade uses `eos_install_helper.py`.
  2. Active `PreToolUse` safety hook (`eos-branch-and-safety-guard`) intentionally blocks agent shell commands containing the global plugin folder path, so operator rollback executes from an external owner shell (not an AI agent's `run_command`).
  3. Live Antigravity sessions may update `userSettings` inside `config.json`; restoring `config.json` during rollback reverts live UI/permission preferences saved after backup.

---

## 4. Non-Destructive AcademIQ E6 Compatibility Strategy (`Sonkhe-Shongwe/AcademIQ-`)

- **Observed Target State:** `https://github.com/Sonkhe-Shongwe/AcademIQ-`, branch `main`, remote `HEAD` independently confirmed via `git ls-remote`: `fc2fb53e75bf8d5f8906b2163f6ef984be8edfc9`. **Zero modifications** have been made to AcademIQ.
- **Compatibility Principles (Non-Destructive Overlay):**
  1. **Preserve Existing Authority & History:** AcademIQ already contains comprehensive governance, product research, adopted requirements, provisional technical feasibility, and proposed logical architecture; its next proposed phase is **A4 (UI/UX & Visual Identity)**. Engineering-OS must adopt AcademIQ in **overlay mode** (`existingGovernance.overlayMode: true`) without overwriting existing governance docs, specs, or rewriting its phase/acceptance IDs.
  2. **Schema Bridging Without Competing State:** AcademIQ's existing continuation schema differs from Engineering-OS `v2.0.0`. Before running `E6.2`, inspect AcademIQ's existing continuation file read-only and either (a) map its existing phase IDs (`A1`–`A4`+), acceptance IDs, historical records, and unpublished custody flags into a non-competing `CONTINUATION_STATE.json` adapter or sidecar bridge referenced by `historicalContextRefs`, OR (b) operate via an isolated `.eos/` collaboration ledger anchored to AcademIQ's authoritative state file so there are **never two competing authoritative continuation states**.
  3. **Two-Repository Isolation (`E6.5`):** Pair AcademIQ with a second, smaller independent reference repository selected separately for `E6.5`, proving zero cross-project contamination across identities, continuation histories, branch leases, credentials, and handover ledgers.
