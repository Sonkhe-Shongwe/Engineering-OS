# Engineering-OS Acceptance Criteria

## 1. Status Lifecycle Definitions

Engineering-OS strictly separates lifecycle states and never promotes a deliverable without evidence:

| State | Meaning | Required Evidence |
| :--- | :--- | :--- |
| `proposed` | Specified in design or roadmap only | Documented scope and exit gate |
| `implemented` | Artifacts authored on disk | Files present and structurally complete |
| `tested` | Automated or runtime checks executed | Recorded command output |
| `verified` | All applicable automated gates pass after the final edit | Clean post-edit run of validator + Git checks (`0` failures) |
| `accepted` | Reviewed and approved by the human user / independent auditor | Explicit human sign-off |

---

## 2. Phase E0 Acceptance Matrix (Foundation and Architecture)

| ID | Criterion | Verification Method | Target State in E0 |
| :--- | :--- | :--- | :--- |
| `AC-E0-01` | `plugin.json` complies strictly with `https://antigravity.google/schemas/v1/plugin.json` (`additionalProperties: false`, valid kebab-case `name`, non-brand-prefixed `name`/`displayName`, `<= 3` non-empty `suggestedPrompts`). | `scripts/validate_plugin.py` | `verified` |
| `AC-E0-02` | `assets/logo.svg` exists at the relative `logo` path declared in `plugin.json` and is a valid non-empty `.svg` asset. | `scripts/validate_plugin.py` | `verified` |
| `AC-E0-03` | All required E0 files (`README.md`, `AGENTS.md`, `START_HERE.md`, `CONTINUATION_STATE.json`, `schemas/continuation-state.schema.json`, `.gitignore`, `scripts/validate_plugin.py`, and all 7 `docs/*.md` files) exist and are non-empty. | `scripts/validate_plugin.py` | `verified` |
| `AC-E0-04` | `AGENTS.md` contains **no** YAML frontmatter (`---`) and is strictly `<= 24,000` bytes. | `scripts/validate_plugin.py` | `verified` |
| `AC-E0-05` | No empty placeholder plugin directories (`skills/`, `agents/`, `rules/`) or unimplemented `hooks.json` / `mcp_config.json` exist in Phase E0. | `scripts/validate_plugin.py` | `verified` |
| `AC-E0-06` | `CONTINUATION_STATE.json` validates against `schemas/continuation-state.schema.json`, lists all E0 artifacts, marks `E1`–`E7` strictly `not_started`, and records actual verification metrics. | `scripts/validate_plugin.py` | `verified` |
| `AC-E0-07` | Zero broken relative Markdown links across `README.md`, `AGENTS.md`, `START_HERE.md`, and `docs/*.md`. | `scripts/validate_plugin.py` | `verified` |
| `AC-E0-08` | `docs/capability-registry.md` accurately reflects empirically inspected tools, plugins, MCPs, and known degradations without claiming untested tools work. | Direct inspection against session tool outputs | `verified` |
| `AC-E0-09` | `docs/roadmap.md` decomposes all 8 phases (`E0`–`E7`) into measurable implementation packages matching `CONTINUATION_STATE.json`. | Cross-check `docs/roadmap.md` vs `CONTINUATION_STATE.json` | `verified` |
| `AC-E0-10` | Validation script runs cleanly on native Windows (`python scripts/validate_plugin.py`) with zero `bash`/`jq`/`python3` dependencies. | PowerShell execution & script hygiene check | `verified` |
| `AC-E0-11` | Local Git initialized on branch `main`, clean working tree post-commit, annotated tag `e0-foundation` created, and `git remote -v` is empty. | `git status`, `git log -1`, `git tag -l`, `git remote -v` | `verified` |
| `AC-E0-12` | Zero changes outside this workspace: global constitution, `~/.gemini/config/`, installed plugins/skills untouched; plugin NOT globally installed. | Constraint audit & `CONTINUATION_STATE.json` flags | `verified` |

---

## 3. Planned Exit Gates for Future Phases (`E1`–`E7`)

All gates below are **planned** (`not_started`) and carry zero completion credit in Phase E0:

- **Phase E1 Exit Gate:** Router skill and compact `rules/AGENTS.md` pass all structure/budget checks and deterministically route >= 12 multi-domain test scenarios without skill duplication.
- **Phase E2 Exit Gate:** Custom subagents (`agents/*.md`) pass frontmatter/tool-name validation and complete isolated test invocations including a read-only `acceptance-auditor`.
- **Phase E3 Exit Gate:** Windows `run_workflow` compatibility confirmed (`E3.1`), and discovery, parallel build/verify, and independent audit workflows run end-to-end with schema-checked `finish` outputs.
- **Phase E4 Exit Gate:** Continuity state helper and Windows-native `hooks.json` pass stdin/stdout protojson contract tests and survive a simulated session interruption drill.
- **Phase E5 Exit Gate:** ChatGPT handoff packets and GitHub collaboration templates pass secret-scrubbing and untrusted-input boundary tests.
- **Phase E6 Exit Gate:** End-to-end autonomous delivery trial on an isolated reference project passes automated test/runtime checks and an independent acceptance audit.
- **Phase E7 Exit Gate:** `agy plugin validate --strict .` exits `0`, token/latency targets are measured, and human release sign-off is granted prior to any global install or GitHub publish.
