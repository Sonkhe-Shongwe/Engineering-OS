# Engineering-OS Validation Strategy

## 1. Multi-Layer Validation Model

Engineering-OS treats validation as an executable gate rather than a manual checklist. Checks are organized into five progressive layers:

| Layer | Focus | Phase Scope | Execution Mechanism |
| :--- | :--- | :--- | :--- |
| **Layer 1** | Manifest & JSON Schema compliance | `E0`+ | `python scripts/validate_plugin.py` |
| **Layer 2** | Repository structure, rule budgets & Markdown link integrity | `E0`+ | `python scripts/validate_plugin.py` |
| **Layer 3** | Windows-native & sandbox compatibility | `E0`+ | Script hygiene checks + sandboxed PowerShell execution |
| **Layer 4** | Antigravity CLI native plugin validation | `E7` (or whenever `agy` installed) | `agy plugin validate --strict .` |
| **Layer 5** | Behavioral routing, agent, workflow & E2E trial verification | `E1`–`E6` | Scenario tests, protojson hook tests, reference project trial |

## 2. Phase E0 Automated Checks (`scripts/validate_plugin.py`)

[scripts/validate_plugin.py](../scripts/validate_plugin.py) runs offline using Python 3.12 stdlib only and enforces:

1. **Strict `plugin.json` Validation:**
   - Parses JSON and verifies `name` matches `^[a-z0-9]+(-[a-z0-9]+)*$`.
   - Enforces `additionalProperties: false` against the official `https://antigravity.google/schemas/v1/plugin.json` property allowlist.
   - Verifies `name` and `displayName` do not start with `antigravity`, `gemini`, `claude`, or `cursor`.
   - Verifies `suggestedPrompts` has at most 3 non-blank strings, `author` uses only valid keys, and `logo` resolves to an existing local image asset.
2. **Required Deliverable Presence:** Confirms every Phase E0 artifact exists and is non-empty.
3. **`AGENTS.md` Rule Compliance:** Confirms no leading YAML frontmatter (`---`) and total byte size `<= 24,000` bytes.
4. **No Premature Runtime Stubs:** Verifies no empty `skills/`, `agents/`, or `rules/` folders exist in E0, and validates any future `SKILL.md` / `agents/*.md` / `rules/*.md` files if added later.
5. **`CONTINUATION_STATE.json` Schema & Honesty Audit:**
   - Validates required fields and types against [schemas/continuation-state.schema.json](../schemas/continuation-state.schema.json).
   - Verifies `currentPhase.id == "E0"`, `git.remotePublished == false`, `git.globallyInstalled == false`.
   - Fails if any `E1`–`E7` phase or package claims a status other than `not_started`.
   - Confirms every path in `artifacts` exists on disk.
6. **Markdown Link Integrity:** Parses relative links across all Markdown docs (ignoring fenced code blocks) and verifies every local file target resolves inside the workspace.
7. **Windows-Native Script Hygiene:** Confirms scripts in `scripts/` avoid `#!/bin/bash`, `jq`, and `python3` dependencies.

## 3. Running Local Verification (PowerShell 5.1)

Run from the repository root:

```powershell
python scripts/validate_plugin.py
git status --short --branch
git log -1 --stat
git tag -l
git remote -v
```

### Pass/Fail Interpretation

- Exit code `0` with `FAILED: 0` from `validate_plugin.py` is required **after the final edit** before Phase E0 can be marked `verified`.
- Any non-zero exit code blocks checkpoint tagging until fixed and re-verified.

## 4. Known Validation Gaps in Phase E0 (Explicitly Recorded)

- **Antigravity CLI Validation Deferred (`LIM-001`):** `agy` is not on `PATH` on this workstation, so `agy plugin validate --strict .` cannot be executed yet. It is explicitly listed under `unexecutedChecks` in [CONTINUATION_STATE.json](../CONTINUATION_STATE.json) and must be run when `agy` is available (and as a mandatory gate in `E7.2`).
- **Behavioral Routing / Subagent / Workflow Tests (`E1`–`E6`):** Intentionally out of scope for Phase E0 because runtime skills, subagents, workflows, and hooks have not been authored yet.
