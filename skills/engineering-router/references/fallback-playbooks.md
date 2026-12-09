# Engineering-OS Fallback Playbooks

Empirically verified graceful degradation playbooks corresponding to `knownLimitations` (`LIM-001`–`LIM-008`) and `routing-matrix.json` capability health states.

## 1. `chrome-devtools-plugin` Degraded (`LIM-002`, `CONF-004`)

- **Condition:** `chrome-devtools`, `a11y-debugging`, `debug-optimize-lcp`, `cookie-debugging`, `memory-leak-debugging`, or `troubleshooting` is matched.
- **Root Cause:** No `mcp_config.json` exists in `chrome-devtools-plugin` and no Chrome DevTools MCP server is active.
- **Fallback:** Route runtime web UI inspection, screenshots, console/DOM checks, and visual QA to the built-in **`subagent:browser`** (`invoke_subagent`, `Model: "flash"`). Explicitly report that CDP-only tools (such as heap snapshots) remain unavailable until `chrome-devtools-mcp` is configured.

## 2. `modern-web-guidance` & `find-skills` Sandbox-Constrained (`LIM-005`, `CONF-006`)

- **Condition:** Standard sandbox blocks `npx -y modern-web-guidance@latest` or `npx skills find`.
- **Fallback:**
  - For web platform standards (`modern-web-guidance`): use **`parallel_parallel-search`** (`web_search` / `web_fetch` against `developer.mozilla.org` or `web.dev`), or request explicit unsandboxed `npx` execution when network lookup is required.
  - For skill discovery (`find-skills`): use Antigravity's native **`search_marketplace`** tool or **`parallel_parallel-search`** against `skills.sh` before requesting unsandboxed `npx skills`.

## 3. `impeccable` Launcher Sandbox-Constrained (`LIM-004`, `CONF-006`)

- **Condition:** `impeccable.cmd context` fails or is blocked because `%USERPROFILE%\.impeccable\bin\0.1.36\impeccable.exe` resides outside the workspace sandbox.
- **Fallback:** Follow Impeccable's documented **"Launcher unavailable"** mode: notify the user before the next tool call, read existing `PRODUCT.md`, `DESIGN.md`, and Impeccable's `reference/craft-floor.md` directly without inventing missing context, and pair with `web-design-guidelines` if baseline UI checks are needed.

## 4. `figma_figma` Auth Unverified (`LIM-007`)

- **Condition:** Any `figma-*` skill or `figma_figma` MCP tool is selected.
- **Fallback:** Load the mandatory prerequisite skill first (`figma-design-to-code` before `get_design_context`, `figma-use` before `use_figma`, `figma-generate-diagram` before `generate_diagram`). If `figma_figma` fails authentication (`list_plugin_accounts` shows no signed-in account), pause and ask the user to connect Figma or fall back to exported design specs/screenshots.

## 5. `run-workflow` Windows `python3` Alias Risk (`LIM-003`, `CONF-005`)

- **Condition:** `run-workflow` is selected for multi-item scripted orchestration.
- **Root Cause:** `run_workflow` documentation states scripts run via `python3`, while `python3.exe` on this Windows host fails with `ResourceUnavailable` (`python` 3.12.3 works).
- **Fallback:** Keep repository scripts strictly on `python`, warn before invoking `run_workflow` until `E3.1` verifies runtime behavior, and fall back to sequential/parallel `invoke_subagent` calls if `run_workflow` fails due to `python3` resolution.

## 6. `agy` CLI Absent (`LIM-001`)

- **Condition:** Plugin validation is requested on this workstation where `agy` is not on `PATH`.
- **Fallback:** Run `python scripts/validate_plugin.py` and `python -m unittest discover -s tests -v`; log `agy plugin validate --strict .` under `unexecutedChecks`.

## 7. `superpowers` Windows Session Hook (`LIM-006`)

- **Condition:** `superpowers` relies on `bash ./hooks/session-start-jetski.sh` via WSL `bash.exe`.
- **Fallback:** Never modify `~/.gemini/config/plugins/superpowers/`; load `superpowers` skills directly via `read_file` when needed and author all Engineering-OS automation strictly for Windows (`python` / PowerShell 5.1).
