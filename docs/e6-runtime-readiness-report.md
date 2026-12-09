# Phase E6 Runtime Readiness & AcademIQ Compatibility Report

- **Date:** `2026-12-09`
- **Framework Version:** `engineering-os` `v0.6.2`
- **Scope:** Empirical investigation of `LIM-001` (`agy` CLI), `LIM-008` (Antigravity plugin discovery, `run_workflow` custom `type_name`, hooks, and cross-workspace isolation), and non-destructive **AcademIQ** E6 validation readiness.

---

## 1. `LIM-001` Investigation: Antigravity CLI (`agy`)

- **Host Check:** Searched `PATH` and standard Windows install locations (`%LOCALAPPDATA%`, `%USERPROFILE%\.local`, `%USERPROFILE%\.gemini`, `%ProgramFiles%`) for `agy*.exe` — **not installed** on this workstation.
- **Official Installation & Validation Contract (fetched from `antigravity.google/docs/getting-started.md` & `build-plugins.md`):**
  - Windows PowerShell installer: `irm https://antigravity.google/cli/install.ps1 | iex` (default location `%LOCALAPPDATA%\agy\bin\agy.exe`).
  - Official strict validation command: `agy plugin validate --strict <plugin-dir>` (plus `--json` for CI filtering of expected multi-tool root `AGENTS.md` warnings).
- **Status:** `agy plugin validate --strict .` remains **unexecuted** (`LIM-001` retained) until the owner installs `agy` CLI or authorizes installation. [scripts/validate_plugin.py](../scripts/validate_plugin.py) continues enforcing strict local v1 schema, frontmatter, hook, workflow, and hygiene checks offline (`0` failures).

---

## 2. `LIM-008` Empirical Runtime Readiness Probes

All runtime probes were executed using a **reversible workspace-scoped staging directory** inside the session scratch folder (zero modifications to `~/.gemini/config/`, global plugins, or external repositories) and cleaned up immediately afterward.

### 2.1 Live Language Server `GetAllPlugins` Discovery

Queried the active Antigravity Language Server (`ANTIGRAVITY_LS_ADDRESS` / `ANTIGRAVITY_CSRF_TOKEN`) across three distinct test workspaces:

| Probe Workspace | Mechanism Tested | Observed `GetAllPlugins` Result |
| :--- | :--- | :--- |
| `ws-plugin-dir` | Standard workspace plugin folder `.agents/plugins/engineering-os/` | **Discovered cleanly (`disabled: false`, `dir: "engineering-os"`):** all `7` skills (`engineering-router`, `eos-audit`, `eos-checkpoint`, `eos-continue`, `eos-handover`, `eos-init`, `eos-status`), all `7` custom agents (`acceptance-auditor`, `product-researcher`, `requirements-engineer`, `security-integration-reviewer`, `software-implementer`, `system-architect`, `ui-design-engineer`), plugin rule `rules/AGENTS.md`, and `hooks: true` ([hooks.json](../hooks.json)). |
| `ws-plugins-json` | `.agents/plugins.json` pointing `entries[0].path` to external plugin parent folder | **Not discovered (`[]`):** tested with both Windows backslash and POSIX forward-slash paths; `GetAllPlugins` did not expand `.agents/plugins.json` indirection. |
| `ws-clean` | Empty workspace with no `.agents/plugins/` | **Absent (`[]`):** confirms strict cross-workspace isolation when not globally installed. |

### 2.2 Hook Execution & `run_workflow` Custom `type_name` Resolution

- **Windows Hook Execution (`cmd /c`):** Invoked `cmd /c python hooks/eos_hook_handler.py --event pre-tool-write` with `PLUGIN_ROOT` pointing to the staged `.agents/plugins/engineering-os` plugin and `cwd` pointing to `ws-clean`. Returned exit code `0` and strict protojson `{"decision": "deny", "reason": "Cross-project isolation guard: refusing write inside shared Engineering-OS plugin root from an external repository."}`.
- **`run_workflow` Custom `type_name` Probe (`LIM-008`):** Executed `run_workflow` with `Cwd` set to `ws-plugin-dir` calling `agent(..., type_name="acceptance-auditor", model="flash_lite")`. Observed exact runtime response:
  - `WorkflowError: failed to resolve agent "acceptance-auditor": subagent "acceptance-auditor" not found or not allowed to be invoked`.
- **Empirical Conclusion:** Workspace-staged `.agents/plugins/engineering-os/` is fully valid for Antigravity Language Server discovery (skills, rules, 7 agents, hooks) and preserves cross-workspace isolation, **but** `run_workflow` custom `type_name` resolution across external workspaces and automatic multi-repo plugin discovery without copying `.agents/plugins/engineering-os/` into each target repo depend on either global installation (`~/.gemini/config/plugins/engineering-os/`) or per-workspace `.agents/plugins/` staging (with workflows continuing to use verified `research`/`self` runtime types until custom `type_name` resolution is verified under a supported install).

---

## 3. Corrected Global Installation Procedure, Payload Inventory, Backup & Rollback (Approval Required)

Per `AGENTS.md` Section 7 and owner instructions, **zero changes have been made to `~/.gemini/config/`** and `agy` CLI is not yet installed. The corrected, reversible global installation procedure below addresses Findings 4 and 5 and is ready for execution once explicit final approval is granted.

### 3.1 Official Antigravity CLI (`agy`) Installation & Strict Validation

1. **Install `agy` CLI (Windows PowerShell, requires network & owner approval):**
   ```powershell
   irm https://antigravity.google/cli/install.ps1 | iex
   ```
   Expected binary location: `%LOCALAPPDATA%\agy\bin\agy.exe`.
2. **Verify CLI binary and strict plugin manifest/component compliance:**
   ```powershell
   agy --version
   agy plugin validate --strict "$env:USERPROFILE\.gemini\config\plugins\engineering-os"
   ```
   *(If validating the source repository directly, `agy plugin validate --json .` may emit an expected multi-tool warning on root `AGENTS.md` while strictly validating all plugin components under `rules/`, `skills/`, `agents/`, `hooks.json`, and `plugin.json`.)*

### 3.2 Precise Target Scope & Runtime Dependency Inventory

- **Target Installation Directory:** `%USERPROFILE%\.gemini\config\plugins\engineering-os\`
- **Preserved Outside Scope:** Existing `config.json` preferences, all third-party plugins (`superpowers`, `context7`, `parallel`, `modern-web-guidance-plugin`, `chrome-devtools-plugin`, `figma`), standalone global skills (`~/.gemini/config/skills/`), and `Sonkhe-Shongwe/AcademIQ-`.
- **Runtime Payload (`11` top-level entries, `35` verified required paths, `36` files total via [eos_install_helper.py](../scripts/eos_install_helper.py)):**

| Entry | Purpose & Runtime Dependencies |
| :--- | :--- |
| `plugin.json`, `README.md`, `hooks.json` | Antigravity v1 manifest, plugin detail documentation, and root Windows-native lifecycle hooks (`cmd /c python hooks/...`). |
| `assets/logo.svg` | 128x128 square transparent icon referenced by `plugin.json`. |
| `rules/AGENTS.md` | Compact plain-Markdown runtime routing rules (`3,107` bytes, `< 8 KB`). |
| `skills/` (`7` skills) | `engineering-router` (plus `references/routing-matrix.json`, `references/fallback-playbooks.md`, `scripts/resolve_route.py`), `eos-init`, `eos-continue`, `eos-checkpoint`, `eos-status`, `eos-handover`, `eos-audit`. |
| `agents/` (`7` specialists) | `product-researcher.md`, `requirements-engineer.md`, `system-architect.md`, `software-implementer.md`, `ui-design-engineer.md`, `security-integration-reviewer.md`, `acceptance-auditor.md`. |
| `workflows/` (`4` scripts) | `e3_compat_probe.py`, `discover_and_architect.py` (invokes `skills/engineering-router/scripts/resolve_route.py`), `parallel_build_verify.py`, `acceptance_audit.py` (stdlib-only top-level `await` scripts). |
| `hooks/eos_hook_handler.py` | Strict camelCase protojson handler for `PreToolUse`, `SessionStart`, `PreInvocation`. |
| `scripts/` & `schemas/` | `eos_continuity.py`, `eos_handover.py`, `eos_install_helper.py`, `validate_plugin.py`, and all `5` Draft 2020-12 schemas (`continuation-state`, `handover-packet`, `routing-matrix`, `agent-frontmatter`, `workflow-output`). |

- **Explicitly Excluded Repository-Only Entries:** `.git/`, `.eos/`, `tests/`, `docs/`, root `AGENTS.md`, `START_HERE.md`, `CONTINUATION_STATE.json`, `.gitignore`.

### 3.3 Backup, Reversible Installation & Prior-Install-Restoring Rollback

1. **Automated Helper (Recommended, SHA-256 verified):**
   ```powershell
   $stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
   $backupDir = "$env:USERPROFILE\.gemini\config\backups\pre-eos-$stamp"
   # Verify payload inventory first (read-only):
   python scripts/eos_install_helper.py inventory --source .
   # Backup any prior config.json / engineering-os and atomically stage runtime payload:
   python scripts/eos_install_helper.py install --source . --config-root "$env:USERPROFILE\.gemini\config" --backup-dir $backupDir --confirm-global-install
   # Full rollback (removes current install AND restores prior engineering-os + config.json if backup recorded them):
   python scripts/eos_install_helper.py rollback --config-root "$env:USERPROFILE\.gemini\config" --backup-dir $backupDir --confirm-global-install
   ```
2. **Equivalent Standalone PowerShell 5.1 Backup & Rollback Commands:**
   ```powershell
   # Backup
   $stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
   $backupDir = "$env:USERPROFILE\.gemini\config\backups\pre-eos-$stamp"
   $target = "$env:USERPROFILE\.gemini\config\plugins\engineering-os"
   New-Item -ItemType Directory -Force -Path $backupDir | Out-Null
   if (Test-Path "$env:USERPROFILE\.gemini\config\config.json") { Copy-Item "$env:USERPROFILE\.gemini\config\config.json" "$backupDir\config.json" }
   if (Test-Path $target) { Copy-Item -Recurse $target "$backupDir\engineering-os" }

   # Rollback (restores prior engineering-os installation if one existed)
   if (Test-Path $target) { Remove-Item -Recurse -Force $target }
   if (Test-Path "$backupDir\engineering-os") { Copy-Item -Recurse "$backupDir\engineering-os" $target }
   if (Test-Path "$backupDir\config.json") { Copy-Item -Force "$backupDir\config.json" "$env:USERPROFILE\.gemini\config\config.json" }
   ```
- **Isolated Fixture Verification (`v0.6.2`):** Both [test_e6_install_rollback.py](../tests/test_e6_install_rollback.py) (`4/4 OK`: prior `v0.5.0` restore, fresh-install uninstall, `workflows/` + `README.md` completeness, global safety guard) and the standalone PowerShell 5.1 backup/restore snippet passed on isolated temporary config directories.

### 3.4 Post-Install Live Runtime Verification Checklist

Once approved and installed globally, execute these live checks (stopping and rolling back on any unexpected mismatch):

1. `agy plugin validate --strict "$env:USERPROFILE\.gemini\config\plugins\engineering-os"` exits `0`.
2. `agy plugin list --json` / Language Server `GetAllPlugins` RPC confirms `engineering-os` (`isGlobal: true`, `disabled: false`) with all `7` skills, all `7` agents, `rules/AGENTS.md`, `hooks: true`, and all sibling third-party plugins intact.
3. Unrelated clean test workspace verifies cross-workspace discovery (`engineering-os` active without `.agents/plugins/` copying) and `run_workflow` resolves custom `type_name="acceptance-auditor"` cleanly.
4. `hooks/eos_hook_handler.py` blocks writes from an external workspace into `%USERPROFILE%\.gemini\config\plugins\engineering-os\`.

---

## 4. Non-Destructive AcademIQ E6 Compatibility Strategy (`Sonkhe-Shongwe/AcademIQ-`)

- **Observed Target State:** `https://github.com/Sonkhe-Shongwe/AcademIQ-`, branch `main`, remote `HEAD` independently confirmed via `git ls-remote`: `fc2fb53e75bf8d5f8906b2163f6ef984be8edfc9`. **Zero modifications** have been made to AcademIQ.
- **Compatibility Principles (Non-Destructive Overlay):**
  1. **Preserve Existing Authority & History:** AcademIQ already contains comprehensive governance, product research, adopted requirements, provisional technical feasibility, and proposed logical architecture; its next proposed phase is **A4 (UI/UX & Visual Identity)**. Engineering-OS must adopt AcademIQ in **overlay mode** (`existingGovernance.overlayMode: true`) without overwriting existing governance docs, specs, or rewriting its phase/acceptance IDs.
  2. **Schema Bridging Without Competing State:** AcademIQ's existing continuation schema differs from Engineering-OS `v2.0.0`. Before running `E6.2`, inspect AcademIQ's existing continuation file read-only and either (a) map its existing phase IDs (`A1`–`A4`+), acceptance IDs, historical records, and unpublished custody flags into a non-competing `CONTINUATION_STATE.json` adapter or sidecar bridge referenced by `historicalContextRefs`, OR (b) operate via an isolated `.eos/` collaboration ledger anchored to AcademIQ's authoritative state file so there are **never two competing authoritative continuation states**.
  3. **Two-Repository Isolation (`E6.5`):** Pair AcademIQ with a second, smaller independent reference repository selected separately for `E6.5`, proving zero cross-project contamination across identities, continuation histories, branch leases, credentials, and handover ledgers.
