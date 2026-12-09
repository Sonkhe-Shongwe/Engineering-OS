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

## 2. Phase E0 Acceptance Matrix (Foundation and Architecture — `accepted`)

| ID | Criterion | Verification Method | Current State |
| :--- | :--- | :--- | :--- |
| `AC-E0-01` | `plugin.json` complies strictly with `https://antigravity.google/schemas/v1/plugin.json` (`additionalProperties: false`, valid kebab-case `name`, non-brand-prefixed `name`/`displayName`, `<= 3` non-empty `suggestedPrompts`). | `scripts/validate_plugin.py` | `accepted` |
| `AC-E0-02` | `assets/logo.svg` exists at the relative `logo` path declared in `plugin.json` and is a valid non-empty `.svg` asset. | `scripts/validate_plugin.py` | `accepted` |
| `AC-E0-03` | All required E0 files (`README.md`, `AGENTS.md`, `START_HERE.md`, `CONTINUATION_STATE.json`, `schemas/continuation-state.schema.json`, `.gitignore`, `scripts/validate_plugin.py`, and all 7 `docs/*.md` files) exist and are non-empty. | `scripts/validate_plugin.py` | `accepted` |
| `AC-E0-04` | `AGENTS.md` contains **no** YAML frontmatter (`---`) and is strictly `<= 24,000` bytes. | `scripts/validate_plugin.py` | `accepted` |
| `AC-E0-05` | No empty placeholder plugin directories (`skills/`, `agents/`, `rules/`) or unimplemented `hooks.json` / `mcp_config.json` exist in Phase E0. | `scripts/validate_plugin.py` | `accepted` |
| `AC-E0-06` | `CONTINUATION_STATE.json` validates against `schemas/continuation-state.schema.json`, lists all E0 artifacts, marks future phases strictly `not_started`, and records actual verification metrics. | `scripts/validate_plugin.py` | `accepted` |
| `AC-E0-07` | Zero broken relative Markdown links across `README.md`, `AGENTS.md`, `START_HERE.md`, and `docs/*.md`. | `scripts/validate_plugin.py` | `accepted` |
| `AC-E0-08` | `docs/capability-registry.md` accurately reflects empirically inspected tools, plugins, MCPs, and known degradations without claiming untested tools work. | Direct inspection against session tool outputs | `accepted` |
| `AC-E0-09` | `docs/roadmap.md` decomposes all 8 phases (`E0`–`E7`) into measurable implementation packages matching `CONTINUATION_STATE.json`. | Cross-check `docs/roadmap.md` vs `CONTINUATION_STATE.json` | `accepted` |
| `AC-E0-10` | Validation script runs cleanly on native Windows (`python scripts/validate_plugin.py`) with zero `bash`/`jq`/`python3` dependencies. | PowerShell execution & script hygiene check | `accepted` |
| `AC-E0-11` | Local Git initialized on branch `main`, clean working tree post-commit, annotated checkpoint tag(s) (`e0-foundation` / `e0-foundation-r1`) created, and `git remote -v` is empty. | `git status`, `git log -1`, `git tag -l`, `git remote -v` | `accepted` |
| `AC-E0-12` | Zero changes outside this workspace: global constitution, `~/.gemini/config/`, installed plugins/skills untouched; plugin NOT globally installed. | Constraint audit & `CONTINUATION_STATE.json` flags | `accepted` |
| `AC-E0-13` | Cross-platform continuity and multi-agent collaboration requirements (`ADR-009`–`ADR-011`) incorporated into architecture, decision register, roadmap, and `E4`/`E5` acceptance criteria, with `E1`–`E3` design constraints documented, prior ADRs preserved/reconciled, and zero premature `E1`–`E5` implementation. | Inspection of docs, `CONTINUATION_STATE.json`, and validator output | `accepted` |

---

## 3. Phase E1 Acceptance Matrix (Intelligent Skill Routing — `verified`)

| ID | Criterion | Verification Method | Current State |
| :--- | :--- | :--- | :--- |
| `AC-E1-01` | `routing-matrix.json` conforms to `schemas/routing-matrix.schema.json` and maps 100% of the `99` inspected capabilities (`92` skills, `3` MCP servers, `4` built-in subagents) with zero duplicates. | `scripts/validate_plugin.py` & `test_e1_routing.py` | `verified` |
| `AC-E1-02` | `skills/engineering-router/SKILL.md` obeys Antigravity's one-level `skills/` scan depth and YAML frontmatter `name == folder_name` contract. | `scripts/validate_plugin.py` | `verified` |
| `AC-E1-03` | `rules/AGENTS.md` uses plain Markdown (no frontmatter) at `<= 8,000` bytes (`2,999` bytes measured), and combined `AGENTS.md` + `rules/AGENTS.md` stays well within `24,000` bytes (`6,250` bytes measured). | `scripts/validate_plugin.py` | `verified` |
| `AC-E1-04` | Deterministic intent classification and stack awareness handle multi-domain and stack-specific prompts cleanly (including React/Next.js, Expo/Swift, Rust, Python, C++, Postgres, Chrome Extensions, ML/CI). | `test_e1_routing.py` (`16` scenarios) | `verified` |
| `AC-E1-05` | Dependency-aware sequencing enforces `requiresBefore` prerequisites strictly upstream (e.g., `figma-design-to-code` before `figma_figma`). | `test_e1_routing.py` | `verified` |
| `AC-E1-06` | Context-budget enforcement caps every resolved plan at `<= 3` active capabilities per phase slot and `<= 6` total capabilities with zero duplicates. | `test_e1_routing.py` | `verified` |
| `AC-E1-07` | Conflict arbitration (`CONF-001`–`CONF-008`) and graceful degradation fallbacks (`LIM-002` `chrome-devtools` -> `subagent:browser`, `LIM-004`/`LIM-005` sandbox fallbacks, `LIM-003` `python3` warning, no unprompted `/swarm`) are verified in execution. | `test_e1_routing.py` | `verified` |
| `AC-E1-08` | Continuity/governance rule (`CONF-008`) preserves existing repo governance, distinguishes local uncommitted work from published state, makes zero real-time comms claims, and keeps E2–E7 `not_started`. | `test_e1_routing.py` & `validate_plugin.py` | `verified` |
| `AC-E1-09` | Zero modifications to global constitution, `~/.gemini/config/`, third-party skills, or unrelated repositories; zero paid dependencies; zero global install or GitHub push. | Workspace & Git audit | `verified` |
| `AC-E1-10` | Live global plugin auto-discovery (`~/.gemini/config/plugins/`) and `agy plugin validate --strict .` are explicitly documented as deferred/unexecuted (`LIM-001`, `LIM-008`) rather than claimed tested. | [docs/e1-verification-report.md](e1-verification-report.md) | `verified` |

---

## 4. Phase E2 Acceptance Matrix (Specialist Engineering Agents — `verified`)

| ID | Criterion | Verification Method | Current State |
| :--- | :--- | :--- | :--- |
| `AC-E2-01` | `schemas/agent-frontmatter.schema.json` enforces strict Antigravity subagent metadata and verified built-in tool allowlists (`additionalProperties: false`). | `scripts/validate_plugin.py` & `tests/test_e2_agents.py` | `verified` |
| `AC-E2-02` | All `7` specialist subagents sit directly under `agents/<name>.md` (one-level scan depth), match `name == file stem`, and reference existing `skills/engineering-router` paths. | `scripts/validate_plugin.py` & `tests/test_e2_agents.py` | `verified` |
| `AC-E2-03` | Only `software-implementer` and `ui-design-engineer` carry `write_file`/`edit_file` (`commandExecutionPolicy: sandbox`); all `5` research, requirements, architecture, security-review, and audit agents omit write/edit tools, and `docs/agent-architecture.md` distinguishes technically read-only Tier 1 roles (`requirements-engineer`, `acceptance-auditor`) from behaviourally non-editing sandboxed reviewer Tier 3 (`security-integration-reviewer`, zero `call_mcp_tool`, `inheritMcp: false`, clean-tree guard). | `scripts/validate_plugin.py` & `tests/test_e2_agents.py` | `verified` |
| `AC-E2-04` | `acceptance-auditor` enforces strict read-only independence (`tools: [read_file, send_message]`, `commandExecutionPolicy: off`, `inheritMcp: false`). | `scripts/validate_plugin.py` & `tests/test_e2_agents.py` | `verified` |
| `AC-E2-05` | Agent instructions align with `engineering-router` without hardcoded CWD-relative `skills/engineering-router/references/` invocations in agent bodies, follow Windows-native `python`/PowerShell discipline and `ADR-009` non-assumption rules, and have zero dangling capability references. | `tests/test_e2_agents.py` & `scripts/validate_plugin.py` | `verified` |
| `AC-E2-06` | Bounded live read-only `define_subagent` runs (`eos-acceptance-auditor` and `eos-system-architect` — 2 of 7 personas only, distinct from installed plugin `agents/*.md` execution) execute cleanly without hanging, and surfaced findings are resolved. | [docs/e2-verification-report.md](e2-verification-report.md) | `verified` |
| `AC-E2-07` | Independent E1 and E2 audit findings (`AUD-E1-01`–`AUD-E1-06`, `AUD-E2-01`–`AUD-E2-04`) are reconciled with regression tests and acyclic DAG validation. | [docs/e1-audit-reconciliation.md](e1-audit-reconciliation.md) & [docs/e2-audit-reconciliation.md](e2-audit-reconciliation.md) | `verified` |
| `AC-E2-08` | Static configuration validation vs. `define_subagent` prompt tests (`2/7`) vs. live global plugin discovery (`0/7`, `LIM-008`) are explicitly separated. | [docs/e2-verification-report.md](e2-verification-report.md) & `validate_plugin.py` | `verified` |

---

## 5. Phase E3 Acceptance Matrix (Dynamic Engineering Workflows — `verified`)

| ID | Criterion | Verification Method | Current State |
| :--- | :--- | :--- | :--- |
| `AC-E3-01` | Windows `run_workflow` compatibility probe (`E3.1`) executes live on Windows (`58s`), confirming bundled Python `3.13.18` execution, structured `finish` schema return, `parallel()`, `pipeline()`, `trajectory()`, `workspace="branch"` worktree isolation, and exact recording of un-installed plugin `type_name` failure (`LIM-008`). | Live `run_workflow` (`e3_compat_probe.py`) & [e3-verification-report.md](e3-verification-report.md) | `verified` |
| `AC-E3-02` | `workflows/discover_and_architect.py` detects host governance, routes via `resolve_route.py` (`timeout=15`), adapts/skips stages by task complexity, and completes live (`2m17s`) + offline (`trivial`, `focused`, `complex`) with schema-valid output. | Live `run_workflow` + `test_e3_workflows.py` | `verified` |
| `AC-E3-03` | `workflows/parallel_build_verify.py` validates acyclic DAG + disjoint `ownedPaths` pre-flight, assigns `eos/w<wave>/<id>` branch ownership on `workspace="branch"`, caps `max_retries <= 3`, halts duplicate `rootCauseSignature` loops (`task-591` live + offline tests), and passes wave retry tests. | Live `run_workflow` + `test_e3_workflows.py` | `verified` |
| `AC-E3-04` | `workflows/acceptance_audit.py` enforces deterministic secret/local-path/weakened-test hard gates alongside independent read-only audit agents, passing live clean target audit (`task-592`, `59s`, `PASS`) and catching planted regressions live (`task-593`, `16s`, `FAIL`) and offline. | Live `run_workflow` + `test_e3_workflows.py` | `verified` |
| `AC-E3-05` | All `4` `workflows/*.py` scripts compile with `ast.PyCF_ALLOW_TOP_LEVEL_AWAIT`, use stdlib-only self-contained imports, conform to `schemas/workflow-output.schema.json`, and pass Windows script + socket-free offline sandbox test verification (`_run_coro`, zero `asyncio` hang). | `scripts/validate_plugin.py` & `test_e3_workflows.py` | `verified` |

---

## 6. Planned Exit Gates & Acceptance Criteria for Future Phases (`E4`–`E7`)

All gates and criteria below are **planned** (`not_started`) and carry zero completion credit in Phase E3:

### Summary Exit Gates (`E6`–`E7`)

- **Phase E6 Exit Gate:** End-to-end autonomous delivery trial on an isolated reference project plus mandatory two-repository isolation and continuation drill (`AC-E6-05`) pass automated test/runtime checks and an independent acceptance audit.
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
| `AC-E4-07` | Target continuation state encodes `schemaVersion`, `frameworkVersion`, and `repositoryIdentity`, maintains stateless plugin isolation, and validates or migrates framework upgrades without cross-project contamination. | Version-compatibility & multi-project negative tests | `E4.1`, `E4.4` |

### Planned Acceptance Criteria — Phase E5: ChatGPT and GitHub Collaboration (`not_started`)

| ID | Criterion | Verification Method | Target Phase |
| :--- | :--- | :--- | :--- |
| `AC-E5-01` | Private GitHub repository workflow acts as the authoritative shared checkpoint and communication layer for published state (`remote SHA/tag`-anchored), at zero additional financial expenditure. | GitHub collaboration workflow & metadata check | `E5.2` |
| `AC-E5-02` | Structured bidirectional handover packets enable deterministic outbound and inbound engineering collaboration across Antigravity, ChatGPT, and compatible agents via `/eos-handover`. | Round-trip schema & reconciliation tests | `E5.1` |
| `AC-E5-03` | Handover and reconciliation tooling explicitly distinguishes local uncommitted state from published GitHub state and makes zero claims of direct real-time inter-agent communication. | Negative test asserting uncommitted-work & real-time-claim rejection | `E5.1`, `E5.3` |
| `AC-E5-04` | Independent implementation vs acceptance auditing (`/eos-audit`) enforces read-only auditor separation and requires verifiable repository evidence before marking acceptance. | Auditor boundary & regression-detection test | `E5.1`, `E5.2` |
| `AC-E5-05` | GitHub issue, PR, and CI playbooks integrate `receiving-code-review` and `github-actions-templates` while preserving target-repo branch ownership and review gates. | Template validation & PR-review dry run | `E5.2` |
| `AC-E5-06` | Trust-boundary scanner scrubs secrets and flags untrusted prompt-injection markers across inbound/outbound handover packets prior to ingestion or export. | Automated secret-leak & injection negative tests | `E5.3` |
| `AC-E5-07` | Handover packets declare `schemaVersion`, `frameworkVersion`, and `repositoryIdentity` and deterministically reject cross-repository or incompatible-framework packets before ingestion. | Cross-repo & framework-mismatch negative tests | `E5.1`, `E5.3` |

### Planned Acceptance Criteria — Phase E6: Comprehensive Practical Validation (`not_started`)

| ID | Criterion | Verification Method | Target Phase |
| :--- | :--- | :--- | :--- |
| `AC-E6-01` | Isolated multi-stack reference project executes end-to-end delivery (`research` -> `requirements` -> `architecture` -> `build` -> `verify` -> `continuity`). | Live reference trial + test/runtime evidence | `E6.1`, `E6.2` |
| `AC-E6-02` | Degradation paths (`chrome-devtools` absent, sandboxed `npx`, unavailable launchers) trigger documented fallbacks without silent failure. | Fault-injection degradation trial | `E6.3` |
| `AC-E6-03` | Independent read-only `acceptance-auditor` evaluates trial artifacts and emits an evidence-backed scorecard. | Independent audit execution | `E6.4` |
| `AC-E6-04` | Existing-repository governance, branch protections, and uncommitted-vs-published boundaries hold throughout practical trial execution. | Repository diff & governance audit | `E6.2`, `E6.4` |
| `AC-E6-05` | Mandatory **Two-Repository Isolation & Continuation Drill**: two independent repositories (e.g., Weather App and Device Monitoring App) share one Engineering-OS installation while preserving completely separate repository identities/working directories, requirements/architecture, continuation states/histories, branch ownership/checkpoints, environments/credentials, and verification evidence/acceptance criteria with zero cross-project state contamination. | Two-repository end-to-end isolation & cross-checkpoint negative test | `E6.5` |
