# Phase E6 Runtime Readiness & AcademIQ Compatibility Report

- **Date:** `2026-12-09`
- **Framework Version:** `engineering-os` `v0.6.1`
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

## 3. Global Installation Scope, Backup & Rollback Procedure (Approval Required)

Per `AGENTS.md` Section 7 and owner instructions, **zero changes were made to `~/.gemini/config/`**. If the owner authorizes a reversible global test installation (or chooses workspace `.agents/plugins/engineering-os/` staging for `E6.1`–`E6.5` instead), exact scope and recovery are defined below:

- **Exact Scope (when authorized):**
  - Target directory: `%USERPROFILE%\.gemini\config\plugins\engineering-os\` (copying only runtime plugin payload: `plugin.json`, `hooks.json`, `assets/`, `rules/`, `skills/`, `agents/`, `hooks/`, `scripts/`, `schemas/` — excluding `.git/`, `.eos/`, `tests/`, `docs/`).
  - Read-only verification via `GetAllPlugins` RPC and `run_workflow` custom `type_name="acceptance-auditor"` probe from an unrelated clean workspace, plus `ws-clean` isolation test.
- **Pre-Install Backup Command (PowerShell 5.1):**
  ```powershell
  $stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
  $backupDir = "$env:USERPROFILE\.gemini\config\backups\pre-eos-$stamp"
  New-Item -ItemType Directory -Force -Path $backupDir | Out-Null
  if (Test-Path "$env:USERPROFILE\.gemini\config\config.json") { Copy-Item "$env:USERPROFILE\.gemini\config\config.json" "$backupDir\config.json" }
  if (Test-Path "$env:USERPROFILE\.gemini\config\plugins\engineering-os") { Copy-Item -Recurse "$env:USERPROFILE\.gemini\config\plugins\engineering-os" "$backupDir\engineering-os" }
  ```
- **One-Command Rollback Procedure (PowerShell 5.1):**
  ```powershell
  Remove-Item -Recurse -Force "$env:USERPROFILE\.gemini\config\plugins\engineering-os" -ErrorAction SilentlyContinue
  if (Test-Path "$backupDir\config.json") { Copy-Item -Force "$backupDir\config.json" "$env:USERPROFILE\.gemini\config\config.json" }
  ```

---

## 4. Non-Destructive AcademIQ E6 Compatibility Strategy (`Sonkhe-Shongwe/AcademIQ-`)

- **Observed Target State:** `https://github.com/Sonkhe-Shongwe/AcademIQ-`, branch `main`, remote `HEAD` independently confirmed via `git ls-remote`: `fc2fb53e75bf8d5f8906b2163f6ef984be8edfc9`. **Zero modifications** have been made to AcademIQ.
- **Compatibility Principles (Non-Destructive Overlay):**
  1. **Preserve Existing Authority & History:** AcademIQ already contains comprehensive governance, product research, adopted requirements, provisional technical feasibility, and proposed logical architecture; its next proposed phase is **A4 (UI/UX & Visual Identity)**. Engineering-OS must adopt AcademIQ in **overlay mode** (`existingGovernance.overlayMode: true`) without overwriting existing governance docs, specs, or rewriting its phase/acceptance IDs.
  2. **Schema Bridging Without Competing State:** AcademIQ's existing continuation schema differs from Engineering-OS `v2.0.0`. Before running `E6.2`, inspect AcademIQ's existing continuation file read-only and either (a) map its existing phase IDs (`A1`–`A4`+), acceptance IDs, historical records, and unpublished custody flags into a non-competing `CONTINUATION_STATE.json` adapter or sidecar bridge referenced by `historicalContextRefs`, OR (b) operate via an isolated `.eos/` collaboration ledger anchored to AcademIQ's authoritative state file so there are **never two competing authoritative continuation states**.
  3. **Two-Repository Isolation (`E6.5`):** Pair AcademIQ with a second, smaller independent reference repository selected separately for `E6.5`, proving zero cross-project contamination across identities, continuation histories, branch leases, credentials, and handover ledgers.
