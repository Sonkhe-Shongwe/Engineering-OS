# Engineering-OS Validation Strategy

## 1. Multi-Layer Validation Model

Engineering-OS treats validation as an executable gate rather than a manual checklist. Checks are organized into five progressive layers:

| Layer | Focus | Phase Scope | Execution Mechanism |
| :--- | :--- | :--- | :--- |
| **Layer 1** | Manifest, Routing Matrix, Agent Schema & Continuity Compliance | `E0`+ | `python scripts/validate_plugin.py` |
| **Layer 2** | Repository structure, skill/agent frontmatter, rule budgets & link integrity | `E0`+ | `python scripts/validate_plugin.py` |
| **Layer 3** | Windows-native, sandbox & public-disclosure hygiene (`0` local paths/leaks) | `E0`+ | `python scripts/validate_plugin.py` |
| **Layer 4** | Antigravity CLI native plugin validation | `E7` (or whenever `agy` installed) | `agy plugin validate --strict .` |
| **Layer 5** | Behavioral routing, agent isolation, workflow & E2E trial verification | `E1`–`E6` | `python -m unittest discover -s tests -v`, live bounded subagent runs, reference project trial |

## 2. Automated Checks (`scripts/validate_plugin.py` & `tests/test_e1_routing.py`)

[scripts/validate_plugin.py](../scripts/validate_plugin.py) runs offline using Python 3.12 stdlib only and enforces:

1. **Strict `plugin.json` Validation:**
   - Parses JSON and verifies `name` matches `^[a-z0-9]+(-[a-z0-9]+)*$`.
   - Enforces `additionalProperties: false` against the official `https://antigravity.google/schemas/v1/plugin.json` property allowlist.
   - Verifies `name` and `displayName` do not start with `antigravity`, `gemini`, `claude`, or `cursor`.
   - Verifies `suggestedPrompts` has at most 3 non-blank strings, `author` uses only valid keys, and `logo` resolves to an existing local image asset.
2. **Required Deliverable Presence:** Confirms every Phase E0 through Phase E5 artifact exists and is non-empty.
3. **Rule & Skill Compliance:** Confirms `AGENTS.md` and `rules/AGENTS.md` have no leading YAML frontmatter (`---`), fit within `8,000` bytes (`rules/AGENTS.md`) and `24,000` bytes combined, `skills/` obeys one-level scan depth, and every `skills/*/SKILL.md` passes frontmatter `name == folder_name` validation.
4. **Phase Boundary Integrity:** Ensures phase artifacts match `currentPhase.id` and later planned phases (`E6`–`E7`) stay `not_started`.
5. **Routing Matrix, Agent, Workflow, Hook & Handover Contracts:** Validates [routing-matrix.json](../skills/engineering-router/references/routing-matrix.json) (`99` capabilities, acyclic DAG), all `7` `agents/*.md` files against [agent-frontmatter.schema.json](../schemas/agent-frontmatter.schema.json), all `4` `workflows/*.py` scripts + [workflow-output.schema.json](../schemas/workflow-output.schema.json), root [hooks.json](../hooks.json), [handover-packet.schema.json](../schemas/handover-packet.schema.json), and [CONTINUATION_STATE.json](../CONTINUATION_STATE.json) `v2.0.0` canonical SHA-256 integrity.
6. **`CONTINUATION_STATE.json` Schema & Honesty Audit:**
   - Validates required fields and types against [schemas/continuation-state.schema.json](../schemas/continuation-state.schema.json).
   - Verifies `git.globallyInstalled == false`, valid remote metadata, and all phases after `currentPhase.id` (`E3`–`E7`) remain strictly `not_started`.
   - Confirms every path in `artifacts` exists on disk.
7. **Markdown Link & Public-Disclosure Hygiene:** Parses relative links across all Markdown docs, rules, skills, and agents, and enforces zero leaked local user paths or recovery artifact references.
8. **Windows-Native Script Hygiene:** Confirms scripts in `scripts/`, `skills/*/scripts/`, `workflows/`, `hooks/`, and `tests/` avoid `#!/bin/bash`, `jq`, and `python3` dependencies.

[tests/test_e1_routing.py](../tests/test_e1_routing.py) executes `25` tests, [tests/test_e2_agents.py](../tests/test_e2_agents.py) executes `7` tests, [tests/test_e3_workflows.py](../tests/test_e3_workflows.py) executes `11` socket-free workflow/regression tests, [tests/test_e4_continuity.py](../tests/test_e4_continuity.py) executes `13` continuity/isolation/hook/audit-reconciliation tests, and [tests/test_e5_collaboration.py](../tests/test_e5_collaboration.py) executes `6` bidirectional handover/trust-boundary/read-only audit tests (`62` unit tests total).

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
- **Future Practical Trial (`E6`–`E7`):** End-to-end two-repository practical validation trial (`E6`) and optimization/distribution (`E7`) remain `not_started`.
