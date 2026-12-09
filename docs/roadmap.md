# Engineering-OS Implementation Roadmap

Every phase (`E0`–`E7`) is decomposed into measurable implementation packages with explicit deliverables and verification gates. **Phase E0** is `accepted`; **Phase E1** (`e1-routing`), **Phase E2** (`e2-agents`, audit-reconciled), and **Phase E3** (`e3-workflows`) are `verified` locally; Phases `E4`–`E7` are `not_started`.

---

## Phase E0: Foundation and Architecture (`accepted`)

- **`E0.1` — Plugin Manifest & Repository Scaffold** (`accepted`)
  - *Deliverables:* [plugin.json](../plugin.json), [assets/logo.svg](../assets/logo.svg), [.gitignore](../.gitignore), [README.md](../README.md).
  - *Verification Gate:* Strict Antigravity v1 schema validation (`0` unknown properties, valid `logo` path).
- **`E0.2` — Governance & Continuity Protocol** (`accepted`)
  - *Deliverables:* [AGENTS.md](../AGENTS.md), [START_HERE.md](../START_HERE.md), [schemas/continuation-state.schema.json](../schemas/continuation-state.schema.json), [CONTINUATION_STATE.json](../CONTINUATION_STATE.json).
  - *Verification Gate:* `AGENTS.md` plain Markdown (no frontmatter, `<= 24,000` bytes); `CONTINUATION_STATE.json` schema-valid with zero inflated progress.
- **`E0.3` — Empirical Ecosystem Registry & Integration Strategy** (`accepted`)
  - *Deliverables:* [docs/capability-registry.md](capability-registry.md), [docs/skill-integration-strategy.md](skill-integration-strategy.md).
  - *Verification Gate:* All 92 skills, 6 plugins, 3 MCP servers, and host tool statuses match observed session evidence; zero external files modified.
- **`E0.4` — Architecture, ADRs, Roadmap, Criteria & Validation Docs** (`accepted`)
  - *Deliverables:* [docs/architecture.md](architecture.md), [docs/engineering-decision-register.md](engineering-decision-register.md) (`ADR-001`–`ADR-011`), [docs/roadmap.md](roadmap.md), [docs/acceptance-criteria.md](acceptance-criteria.md), [docs/validation-strategy.md](validation-strategy.md).
  - *Verification Gate:* All relative links resolve cleanly; `E0`–`E7` packages match `CONTINUATION_STATE.json`; cross-platform continuity & multi-agent collaboration architectural requirements incorporated.
- **`E0.5` — Automated Validation & Local Git Checkpoint** (`accepted`)
  - *Deliverables:* [scripts/validate_plugin.py](../scripts/validate_plugin.py), local Git repo on `main`, annotated tags `e0-foundation` and `e0-foundation-r1`.
  - *Verification Gate:* `python scripts/validate_plugin.py` exits `0` after final edit; `git status` clean; zero Git remotes; zero global install.

---

## Phase E1: Intelligent Skill Routing (`verified`)

- *Architectural Implications Considered (Design Constraint):* Routing taxonomy reserves `continuity_handover_and_governance` and `CONF-008` for continuity, handover, repository reconciliation, and existing-repo governance preservation without overwriting host repository rules.

- **`E1.1` — Routing Taxonomy & Intent Classification Matrix** (`verified`)
  - *Deliverables:* [schemas/routing-matrix.schema.json](../schemas/routing-matrix.schema.json), [skills/engineering-router/references/routing-matrix.json](../skills/engineering-router/references/routing-matrix.json), [docs/routing-taxonomy.md](routing-taxonomy.md).
  - *Verification Gate:* 100% of registered capabilities (`92` skills + `3` MCPs + `4` subagents = `99`) mapped with `16` intents, `15` stacks, `requiresBefore`, and `CONF-001`–`CONF-008`.
- **`E1.2` — Engineering-OS Router Skill (`skills/engineering-router/SKILL.md`)** (`verified`)
  - *Deliverables:* [skills/engineering-router/SKILL.md](../skills/engineering-router/SKILL.md), [skills/engineering-router/references/fallback-playbooks.md](../skills/engineering-router/references/fallback-playbooks.md), [skills/engineering-router/scripts/resolve_route.py](../skills/engineering-router/scripts/resolve_route.py).
  - *Verification Gate:* Validator confirms one-level scan depth, frontmatter `name == folder`, valid relative links, and deterministic CLI/API resolution.
- **`E1.3` — Plugin Runtime Rules (`rules/AGENTS.md`) Within Budget** (`verified`)
  - *Deliverables:* [rules/AGENTS.md](../rules/AGENTS.md) (`2,999` bytes plain Markdown, no frontmatter).
  - *Verification Gate:* Combined `AGENTS.md` + `rules/AGENTS.md` measured at `6,250` bytes (`~1,563` tokens), well inside Antigravity's `24 KB` / `20,000`-token budget.
- **`E1.4` — Deterministic Routing Scenario Verification** (`verified`)
  - *Deliverables:* Upgraded [scripts/validate_plugin.py](../scripts/validate_plugin.py), [tests/test_e1_routing.py](../tests/test_e1_routing.py), [docs/e1-verification-report.md](e1-verification-report.md), [docs/e1-audit-reconciliation.md](e1-audit-reconciliation.md), local Git tag `e1-routing`.
  - *Verification Gate:* `24/24` unit tests pass (`16` scenarios + `3` structural/CLI tests + `5` audit regression tests) and `validate_plugin.py` passes with `0` failures.

---

## Phase E2: Specialist Engineering Agents (`verified`)

- *Architectural Implications Considered (Design Constraint):* Enforce strict separation between implementer subagents and the read-only independent Acceptance Auditor (`tools` omit file-edit tools), and require subagent outputs to reference committed/verifiable repository evidence rather than ephemeral chat context.

- **`E2.1` — Agent Role Architecture & Tool Allowlist Design** (`verified`)
  - *Deliverables:* [schemas/agent-frontmatter.schema.json](../schemas/agent-frontmatter.schema.json), [docs/agent-architecture.md](agent-architecture.md).
  - *Verification Gate:* 7 non-overlapping subagent roles with verified Antigravity built-in tool allowlists and clear `E3`/`E4`/`E5` boundaries.
- **`E2.2` — Product, Requirements & Architecture Custom Subagents** (`verified`)
  - *Deliverables:* [agents/product-researcher.md](../agents/product-researcher.md), [agents/requirements-engineer.md](../agents/requirements-engineer.md), [agents/system-architect.md](../agents/system-architect.md).
  - *Verification Gate:* Frontmatter schema checks pass; all three omit `write_file`/`edit_file` and route via `engineering-router`.
- **`E2.3` — Implementation, UI, Security & Integration Subagents** (`verified`)
  - *Deliverables:* [agents/software-implementer.md](../agents/software-implementer.md), [agents/ui-design-engineer.md](../agents/ui-design-engineer.md), [agents/security-integration-reviewer.md](../agents/security-integration-reviewer.md).
  - *Verification Gate:* Frontmatter, skill-path, Windows-native discipline, and read/write isolation verified.
- **`E2.4` — Independent Acceptance Auditor Subagent & Schema Verification** (`verified`)
  - *Deliverables:* [agents/acceptance-auditor.md](../agents/acceptance-auditor.md), [tests/test_e2_agents.py](../tests/test_e2_agents.py), [docs/e2-verification-report.md](e2-verification-report.md), Git checkpoint tag `e2-agents`.
  - *Verification Gate:* Static validator + `test_e2_agents.py` pass (`0` failures), plus bounded live read-only runs of `eos-acceptance-auditor` and `eos-system-architect` completed without hanging.

---

## Phase E3: Dynamic Engineering Workflows (`verified`)

- *Architectural Implications Considered (Design Constraint):* Workflow `finish` and top-level outputs conform to [workflow-output.schema.json](../schemas/workflow-output.schema.json) (`schemaVersion`, `frameworkVersion`, `repositoryRoot`) for future `E4` continuation compatibility, and parallel workflows enforce isolated `workspace="branch"` worktrees with disjoint `ownedPaths` and explicit `eos/w<wave>/<id>` branch-ownership metadata.

- **`E3.1` — Windows `run_workflow` Runtime Compatibility Verification (`verified`):** Executed live probe [e3_compat_probe.py](../workflows/e3_compat_probe.py) (`task-541`, `58s`), confirming Antigravity's bundled Python `3.13.18` runtime bypasses the broken `python3` alias (`LIM-003`), verifying `parallel()`, `pipeline()`, `trajectory()`, JSON `finish` schema, `workspace="branch"` isolation, and recording `WorkflowError` on un-installed plugin `type_name="acceptance-auditor"`.
- **`E3.2` — Discovery-to-Architecture Pipeline Script (`verified`):** Implemented [discover_and_architect.py](../workflows/discover_and_architect.py) with governance detection, complexity-adaptive stage skipping, `resolve_route.py` (`timeout=15`), and live `run_workflow` verification (`task-590`, `2m17s`).
- **`E3.3` — Parallel Build-and-Verify Workflow Script (`verified`):** Implemented [parallel_build_verify.py](../workflows/parallel_build_verify.py) enforcing DAG/disjoint-path pre-flight validation, `workspace="branch"` waves, `max_retries <= 3`, and duplicate `rootCauseSignature` loop termination (`task-591`, `2m17s` live parallel + duplicate-root-cause halt verification; plus offline wave/branch/retry suite).
- **`E3.4` — Independent Audit & Release-Readiness Workflow (`verified`):** Implemented [acceptance_audit.py](../workflows/acceptance_audit.py) pairing deterministic security/disclosure/regression scanning with independent read-only audit agents; verified live against clean targets (`task-592`, `59s`, `PASS`) and a planted regression fixture (`task-593`, `16s`, `FAIL`), plus [workflow-architecture.md](workflow-architecture.md) and [e3-verification-report.md](e3-verification-report.md).

---

## Phase E4: Project Intelligence and Continuity (`not_started`)

- **`E4.1` — Universal Versioned Continuation Protocol & Existing-Repo Compatibility:** Define the versioned machine-readable state schema (`PROJECT_MEMORY` / `CONTINUATION_STATE`) carrying `schemaVersion`, `frameworkVersion`, and `repositoryIdentity`, strict multi-project isolation, persistent ADRs/specs/acceptance-evidence/progress records, and non-destructive overlay compatibility preserving existing repository governance (`AGENTS.md`, `GEMINI.md`, CI, branch protections) at zero cost. *Gate:* Schema, framework-version compatibility, and governance-preservation tests pass on both greenfield and existing-repo fixtures.
- **`E4.2` — Repository Reconciliation, Interruption-Safe Checkpoints & Reusable Continuity Commands:** Build native plugin skills (`/eos-init`, `/eos-continue`, `/eos-checkpoint`, `/eos-status`) and Python helper to reconcile local vs remote Git state, enforce dirty-tree/branch-ownership checks, never assume uncommitted work is shared, and persist interruption-safe checkpoints. *Gate:* Helper rejects stale/unreconciled checkpoints and unverified `verified`/`accepted` transitions.
- **`E4.3` — Windows-Native Safeguard Hooks (`hooks.json`) & Concurrent Modification Guards:** Author root `hooks.json` using Windows-compatible `python` / `cmd` handlers (`PreToolUse` branch-ownership and concurrent-modification safety guardrails, `SessionStart` / `PreInvocation` debounced continuity reminder) strictly obeying camelCase protojson contracts. *Gate:* Unit tests feed sample protojson payloads on stdin and assert valid stdout JSON, including blocking conflicting branch writes.
- **`E4.4` — Cross-Environment Interruption-Recovery Drill & Context Budget Audit:** Simulate mid-task interruption and verify deterministic recovery across fresh conversations, AI models, workstations/checkouts, and an existing governed repository without state loss. *Gate:* Zero lost state, verified Git reconciliation, and confirmed rule/context budget compliance.

---

## Phase E5: ChatGPT and GitHub Collaboration (`not_started`)

- **`E5.1` — Structured Bidirectional Handover Protocol & Reusable Handover/Audit Commands:** Build native plugin skills (`/eos-handover`, `/eos-audit`) and versioned outbound/inbound handover packet schemas supporting Antigravity, ChatGPT, and other compatible engineering agents—strictly asynchronous and artifact-mediated with zero real-time communication claims. *Gate:* Round-trip outbound/inbound handover validation passes schema and reconciliation checks.
- **`E5.2` — Private GitHub Authoritative Checkpoint, Branch Ownership & PR/Audit Playbooks:** Define workflows and templates for using private GitHub repositories as the authoritative shared checkpoint and communication layer for published state, branch ownership leases, PR/issue collaboration (`receiving-code-review`, `github-actions-templates`), and independent implementation vs acceptance auditing. *Gate:* Templates and branch/reconciliation playbooks pass local validation with zero paid dependencies.
- **`E5.3` — External Input Trust-Boundary, Secret-Leak & Non-Assumption Verification:** Add automated secret scrubbing, untrusted-input sanitization, and negative tests verifying that uncommitted local-only assumptions, stale checkpoints, and concurrent-branch collisions are rejected before external handover or acceptance. *Gate:* Negative test suite catches planted tokens, prompt-injection markers, and stale/uncommitted-state references.

---

## Phase E6: Comprehensive Practical Validation (`not_started`)

- **`E6.1` — Reference Multi-Stack Validation Project:** Select/scaffold an isolated sandbox validation target (e.g., API + frontend + DB schema) in a separate test workspace. *Gate:* Clean isolated test harness ready.
- **`E6.2` — End-to-End Autonomous Delivery Trial:** Run Engineering-OS end-to-end (research -> requirements -> architecture -> build -> verify -> continuity) on the reference project. *Gate:* Working software verified by automated tests and browser/runtime checks.
- **`E6.3` — Degradation, Sandbox & Failure-Recovery Validation:** Test fallback paths (`chrome-devtools` absent, offline `npx`, `impeccable` launcher unavailable) and verify graceful continuation. *Gate:* All fallback paths produce accurate limitations without silent failure.
- **`E6.4` — Independent Acceptance Audit & Scorecard:** Run `acceptance-auditor` independently over the trial artifacts and publish an evidence-backed scorecard. *Gate:* All acceptance gates pass with zero fabricated claims.
- **`E6.5` — Two-Repository Isolation & Continuation Drill:** Run Engineering-OS against two completely independent repositories (e.g., Weather App and Device Monitoring App) sharing one framework installation and verify independent identities, specs, continuation histories, branches, credentials, and acceptance evidence with zero cross-project contamination. *Gate:* Both repositories resume and checkpoint cleanly with zero shared-state leakage or cross-repo mismatch acceptance.

---

## Phase E7: Optimization and Distribution (`not_started`)

- **`E7.1` — Token Budget & Routing Latency Optimization:** Profile prompt/rule/skill token footprint and trim redundancies. *Gate:* Measured token reduction with zero loss of routing accuracy.
- **`E7.2` — Antigravity CLI Strict Validation & Global Installation Guide:** Run `agy plugin validate --strict .`, verify clean global installation/uninstallation procedures, and update `README.md`. *Gate:* `agy plugin validate --strict .` exits `0`.
- **`E7.3` — Packaging, Versioning & Changelog Automation:** Establish semantic versioning workflow, release checklist, and automated pre-release validation script. *Gate:* Dry-run release bundle passes all checks.
- **`E7.4` — Distribution Readiness & Release Sign-Off:** Final security/supply-chain review (`differential-review`, `supply-chain-risk-auditor`) and explicit user release sign-off before any GitHub push or Marketplace submission. *Gate:* Human acceptance recorded.
