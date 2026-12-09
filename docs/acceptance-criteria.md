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
| `AC-E0-11` | Local Git initialized on branch `main`, clean working tree post-commit, annotated checkpoint tag(s) (`e0-foundation` / `e0-foundation-r1`) created, and `git remote -v` is empty. | `git status`, `git log -1`, `git tag -l`, `git remote -v` | `verified` |
| `AC-E0-12` | Zero changes outside this workspace: global constitution, `~/.gemini/config/`, installed plugins/skills untouched; plugin NOT globally installed. | Constraint audit & `CONTINUATION_STATE.json` flags | `verified` |
| `AC-E0-13` | Cross-platform continuity and multi-agent collaboration requirements (`ADR-009`–`ADR-011`) incorporated into architecture, decision register, roadmap, and `E4`/`E5` acceptance criteria, with `E1`–`E3` design constraints documented, prior ADRs preserved/reconciled, and zero premature `E1`–`E5` implementation. | Inspection of docs, `CONTINUATION_STATE.json`, and validator output | `verified` |

---

## 3. Planned Exit Gates for Future Phases (`E1`–`E7`)

All gates and criteria below are **planned** (`not_started`) and carry zero completion credit in Phase E0:

### Summary Exit Gates (`E1`–`E3`, `E6`–`E7`)

- **Phase E1 Exit Gate:** Router skill and compact `rules/AGENTS.md` pass all structure/budget checks, deterministically route >= 12 multi-domain test scenarios without skill duplication, and reserve continuity/handover/governance-compatibility intents without overwriting host repo rules.
- **Phase E2 Exit Gate:** Custom subagents (`agents/*.md`) pass frontmatter/tool-name validation and complete isolated test invocations, enforcing strict role separation between implementers and a read-only `acceptance-auditor` whose findings cite committed/verifiable evidence.
- **Phase E3 Exit Gate:** Windows `run_workflow` compatibility confirmed (`E3.1`), and discovery, parallel build/verify (`workspace="branch"` with branch-ownership metadata), and independent audit workflows run end-to-end emitting versioned continuation-compatible structured `finish` outputs.
- **Phase E6 Exit Gate:** End-to-end autonomous delivery trial on an isolated reference project passes automated test/runtime checks and an independent acceptance audit.
- **Phase E7 Exit Gate:** `agy plugin validate --strict .` exits `0`, token/latency targets are measured, and human release sign-off is granted prior to any global install or GitHub publish.

### Planned Acceptance Criteria — Phase E4: Project Intelligence and Continuity (`not_started`)

| ID | Criterion | Verification Method | Target Phase |
| :--- | :--- | :--- | :--- |
| `AC-E4-01` | Universal versioned continuation protocol persists machine-readable state, ADRs, specifications, acceptance evidence, and progress records under an explicit schema version. | Schema validation & fixture migration tests | `E4.1` |
| `AC-E4-02` | Repository reconciliation detects dirty working trees, unpushed commits, and remote divergence before checkpointing, preserving interruption-safe atomic checkpoints without assuming uncommitted local work is published. | Automated Git reconciliation test suite | `E4.2` |
| `AC-E4-03` | Reusable lifecycle skills (`/eos-init`, `/eos-continue`, `/eos-checkpoint`, `/eos-status`) execute cleanly on Windows with zero paid dependencies and reject unverified `verified`/`accepted` transitions. | Skill & helper CLI test run | `E4.2` |
| `AC-E4-04` | Branch ownership metadata and Windows-native `hooks.json` concurrent-modification guards block conflicting branch edits and pass strict camelCase protojson stdin/stdout tests. | Protojson hook harness & negative collision tests | `E4.3` |
| `AC-E4-05` | Cross-environment recovery drill resumes deterministically across simulated new conversations, different AI models, separate checkouts/machines, and interrupted sessions with zero state loss. | Interruption-recovery simulation drill | `E4.4` |
| `AC-E4-06` | Non-destructive adoption overlay initializes cleanly inside an existing governed repository without overwriting pre-existing `AGENTS.md`, `GEMINI.md`, CI, or branch protection rules. | Existing-repo compatibility fixture test | `E4.1`, `E4.4` |

### Planned Acceptance Criteria — Phase E5: ChatGPT and GitHub Collaboration (`not_started`)

| ID | Criterion | Verification Method | Target Phase |
| :--- | :--- | :--- | :--- |
| `AC-E5-01` | Private GitHub repository workflow acts as the authoritative shared checkpoint and communication layer for published state (`remote SHA/tag`-anchored), at zero additional financial expenditure. | GitHub collaboration workflow & metadata check | `E5.2` |
| `AC-E5-02` | Structured bidirectional handover packets enable deterministic outbound and inbound engineering collaboration across Antigravity, ChatGPT, and compatible agents via `/eos-handover`. | Round-trip schema & reconciliation tests | `E5.1` |
| `AC-E5-03` | Handover and reconciliation tooling explicitly distinguishes local uncommitted state from published GitHub state and makes zero claims of direct real-time inter-agent communication. | Negative test asserting uncommitted-work & real-time-claim rejection | `E5.1`, `E5.3` |
| `AC-E5-04` | Independent implementation vs acceptance auditing (`/eos-audit`) enforces read-only auditor separation and requires verifiable repository evidence before marking acceptance. | Auditor boundary & regression-detection test | `E5.1`, `E5.2` |
| `AC-E5-05` | GitHub issue, PR, and CI playbooks integrate `receiving-code-review` and `github-actions-templates` while preserving target-repo branch ownership and review gates. | Template validation & PR-review dry run | `E5.2` |
| `AC-E5-06` | Trust-boundary scanner scrubs secrets and flags untrusted prompt-injection markers across inbound/outbound handover packets prior to ingestion or export. | Automated secret-leak & injection negative tests | `E5.3` |
