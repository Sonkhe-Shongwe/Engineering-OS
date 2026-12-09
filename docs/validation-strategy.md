# Engineering-OS Validation Strategy

## 1. Multi-Layer Validation Model

Engineering-OS treats validation as an executable gate rather than a manual checklist. Checks are organized into five progressive layers:

| Layer | Focus | Phase Scope | Execution Mechanism |
| :--- | :--- | :--- | :--- |
| **Layer 1** | Manifest, Routing Matrix & JSON Schema compliance | `E0`+ | `python scripts/validate_plugin.py` |
| **Layer 2** | Repository structure, skill frontmatter, rule budgets & link integrity | `E0`+ | `python scripts/validate_plugin.py` |
| **Layer 3** | Windows-native & sandbox compatibility | `E0`+ | Script hygiene checks + sandboxed PowerShell execution |
| **Layer 4** | Antigravity CLI native plugin validation | `E7` (or whenever `agy` installed) | `agy plugin validate --strict .` |
| **Layer 5** | Behavioral routing, agent, workflow & E2E trial verification | `E1`–`E6` | `python -m unittest discover -s tests -v`, hook tests, reference project trial |

## 2. Automated Checks (`scripts/validate_plugin.py` & `tests/test_e1_routing.py`)

[scripts/validate_plugin.py](../scripts/validate_plugin.py) runs offline using Python 3.12 stdlib only and enforces:

1. **Strict `plugin.json` Validation:**
   - Parses JSON and verifies `name` matches `^[a-z0-9]+(-[a-z0-9]+)*$`.
   - Enforces `additionalProperties: false` against the official `https://antigravity.google/schemas/v1/plugin.json` property allowlist.
   - Verifies `name` and `displayName` do not start with `antigravity`, `gemini`, `claude`, or `cursor`.
   - Verifies `suggestedPrompts` has at most 3 non-blank strings, `author` uses only valid keys, and `logo` resolves to an existing local image asset.
2. **Required Deliverable Presence:** Confirms every Phase E0 and Phase E1 artifact exists and is non-empty.
3. **Rule & Skill Compliance:** Confirms `AGENTS.md` and `rules/AGENTS.md` have no leading YAML frontmatter (`---`), fit within `8,000` bytes (`rules/AGENTS.md`) and `24,000` bytes combined, `skills/` obeys one-level scan depth, and every `skills/*/SKILL.md` passes frontmatter `name == folder_name` validation.
4. **No Premature Future-Phase Stubs:** Verifies no `agents/`, `workflows/`, or `hooks.json` exist while `currentPhase.id` is `E0` or `E1`.
5. **Routing Matrix Integrity:** Validates [routing-matrix.json](../skills/engineering-router/references/routing-matrix.json) against [routing-matrix.schema.json](../schemas/routing-matrix.schema.json), confirming `99` unique capabilities (`92` skills + `3` MCPs + `4` subagents) and valid cross-references.
6. **`CONTINUATION_STATE.json` Schema & Honesty Audit:**
   - Validates required fields and types against [schemas/continuation-state.schema.json](../schemas/continuation-state.schema.json).
   - Verifies `git.remotePublished == false`, `git.globallyInstalled == false`, and all phases after `currentPhase.id` (`E2`–`E7`) remain strictly `not_started`.
   - Confirms every path in `artifacts` exists on disk.
7. **Markdown Link Integrity:** Parses relative links across all Markdown docs, rules, and skill files (ignoring fenced code blocks) and verifies every local file target resolves inside the workspace.
8. **Windows-Native Script Hygiene:** Confirms scripts in `scripts/`, `skills/*/scripts/`, and `tests/` avoid `#!/bin/bash`, `jq`, and `python3` dependencies.

[tests/test_e1_routing.py](../tests/test_e1_routing.py) executes `19` automated unit tests (`3` ecosystem-coverage/CLI tests + `16` multi-domain routing, prerequisite, conflict, and fallback scenarios).

## 3. Running Local Verification (PowerShell 5.1)

Run from the repository root:

```powershell
python scripts/validate_plugin.py
python -m unittest discover -s tests -v
git status --short --branch
git log -1 --stat
git tag -l
git remote -v
```

### Pass/Fail Interpretation

- Exit code `0` with `FAILED: 0` from `validate_plugin.py` and `OK` from `unittest` are required **after the final edit** before Phase E1 can be marked `verified`.
- Any non-zero exit code blocks checkpoint tagging until fixed and re-verified.

## 4. Known Validation Gaps (Explicitly Recorded)

- **Antigravity CLI Validation Deferred (`LIM-001`):** `agy` is not on `PATH` on this workstation, so `agy plugin validate --strict .` cannot be executed yet. It is explicitly listed under `unexecutedChecks` in [CONTINUATION_STATE.json](../CONTINUATION_STATE.json) and must be run when `agy` is available (and as a mandatory gate in `E7.2`).
- **Live Global Plugin Auto-Discovery Deferred (`LIM-008`):** Global installation into `~/.gemini/config/plugins/` is prohibited in Phase E1 (`ADR-008`), so live cross-workspace plugin loading is deferred until authorized (`E6`/`E7`).
- **Future Behavioral Suites (`E2`–`E6`):** Subagent invocations, Windows `run_workflow` runs, protojson hook tests, ChatGPT/GitHub handovers, and end-to-end trial verification remain `not_started`.
