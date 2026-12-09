# Engineering-OS Implementation Roadmap

Every phase (`E0`–`E7`) is decomposed into measurable implementation packages with explicit deliverables and verification gates. Only **Phase E0** is implemented; Phases `E1`–`E7` are `not_started`.

---

## Phase E0: Foundation and Architecture (`verified`)

- **`E0.1` — Plugin Manifest & Repository Scaffold** (`verified`)
  - *Deliverables:* [plugin.json](../plugin.json), [assets/logo.svg](../assets/logo.svg), [.gitignore](../.gitignore), [README.md](../README.md).
  - *Verification Gate:* Strict Antigravity v1 schema validation (`0` unknown properties, valid `logo` path).
- **`E0.2` — Governance & Continuity Protocol** (`verified`)
  - *Deliverables:* [AGENTS.md](../AGENTS.md), [START_HERE.md](../START_HERE.md), [schemas/continuation-state.schema.json](../schemas/continuation-state.schema.json), [CONTINUATION_STATE.json](../CONTINUATION_STATE.json).
  - *Verification Gate:* `AGENTS.md` plain Markdown (no frontmatter, `<= 24,000` bytes); `CONTINUATION_STATE.json` schema-valid with zero inflated progress.
- **`E0.3` — Empirical Ecosystem Registry & Integration Strategy** (`verified`)
  - *Deliverables:* [docs/capability-registry.md](capability-registry.md), [docs/skill-integration-strategy.md](skill-integration-strategy.md).
  - *Verification Gate:* All 92 skills, 6 plugins, 3 MCP servers, and host tool statuses match observed session evidence; zero external files modified.
- **`E0.4` — Architecture, ADRs, Roadmap, Criteria & Validation Docs** (`verified`)
  - *Deliverables:* [docs/architecture.md](architecture.md), [docs/engineering-decision-register.md](engineering-decision-register.md) (`ADR-001`–`ADR-011`), [docs/roadmap.md](roadmap.md), [docs/acceptance-criteria.md](acceptance-criteria.md), [docs/validation-strategy.md](validation-strategy.md).
  - *Verification Gate:* All relative links resolve cleanly; `E0`–`E7` packages match `CONTINUATION_STATE.json`; cross-platform continuity & multi-agent collaboration architectural requirements incorporated.
- **`E0.5` — Automated Validation & Local Git Checkpoint** (`verified`)
  - *Deliverables:* [scripts/validate_plugin.py](../scripts/validate_plugin.py), local Git repo on `main`, annotated tags `e0-foundation` and `e0-foundation-r1`.
  - *Verification Gate:* `python scripts/validate_plugin.py` exits `0` after final edit; `git status` clean; zero Git remotes; zero global install.

---

## Phase E1: Intelligent Skill Routing (`not_started`)

- *Architectural Implications Considered (Design Constraint):* Routing taxonomy must reserve intent categories for continuity, handover, repository reconciliation, and existing-repo governance preservation without overwriting host repository rules.

- **`E1.1` — Routing Taxonomy & Intent Classification Matrix:** Map task intents, risk tiers, and fallback rules across all 92 skills and 3 MCPs without duplicating skill instructions. *Gate:* 100% of registered skills mapped with deterministic conflict-resolution order.
- **`E1.2` — Engineering-OS Router Skill (`skills/engineering-router/SKILL.md`):** Author progressive-disclosure routing skill (`SKILL.md` + `references/`) following Antigravity one-level scan and frontmatter rules. *Gate:* Validator confirms valid skill directory, frontmatter `name == folder`, and concise token footprint.
- **`E1.3` — Plugin Runtime Rules (`rules/AGENTS.md`) Within Budget:** Author concise plugin-scoped operational rules (`< 8 KB`) enforcing router consultation and fallback discipline. *Gate:* Combined rules size verified comfortably inside Antigravity's `24 KB` / `20,000`-token budget.
- **`E1.4` — Deterministic Routing Scenario Verification:** Test routing matrix against >= 12 representative engineering prompts (UI, Postgres, Rust/C++, security audit, browser QA degraded fallback, research). *Gate:* Documented pass report with 0 duplicate/conflicting skill assignments.

---

## Phase E2: Specialist Engineering Agents (`not_started`)

- *Architectural Implications Considered (Design Constraint):* Enforce strict separation between implementer subagents and the read-only independent Acceptance Auditor (`tools` omit file-edit tools), and require subagent outputs to reference committed/verifiable repository evidence rather than ephemeral chat context.

- **`E2.1` — Agent Role Architecture & Tool Allowlist Design:** Define non-overlapping custom subagent roles, model tiers (`flash`, `pro`, `inherit`), and exact built-in tool allowlists (avoiding Antigravity's unmapped-tool hang bug). *Gate:* Design matrix verified against live tool declarations.
- **`E2.2` — Product, Requirements & Architecture Custom Subagents:** Author `agents/product-researcher.md`, `agents/requirements-engineer.md`, and `agents/system-architect.md`. *Gate:* Valid YAML frontmatter and schema checks.
- **`E2.3` — Implementation, UI, Security & Integration Subagents:** Author specialist build/review subagents integrating Superpowers, Impeccable/MWG, and Trail of Bits skills. *Gate:* Frontmatter, skill-path, and read/write boundary verification.
- **`E2.4` — Independent Acceptance Auditor Subagent & Schema Verification:** Author read-only `agents/acceptance-auditor.md` (no edit/write tools) and test invocation of each custom subagent in a controlled dry run. *Gate:* Every subagent loads and completes a bounded verification task without hanging.

---

## Phase E3: Dynamic Engineering Workflows (`not_started`)

- *Architectural Implications Considered (Design Constraint):* Workflow `finish` outputs must emit structured, schema-validated progress and acceptance-evidence records compatible with the universal continuation protocol, and parallel editing workflows must run on isolated `workspace="branch"` targets with explicit branch-ownership metadata.

- **`E3.1` — Windows `run_workflow` Runtime Compatibility Verification:** Test `run_workflow` on this Windows host specifically checking the `python3` PATH alias behavior (`LIM-003`) and document/implement a safe Windows-compatible workaround. *Gate:* Minimal `run_workflow` hello/trajectory test succeeds on Windows.
- **`E3.2` — Discovery-to-Architecture Pipeline Script:** Build `workflows/discover_and_architect.py` chaining research, requirements, and architecture agents with JSON-schema `finish` outputs. *Gate:* Successful end-to-end execution returning valid structured artifacts.
- **`E3.3` — Parallel Build-and-Verify Workflow Script:** Build `workflows/parallel_build_verify.py` using `parallel(..., workspace="branch")` and TDD verification gates. *Gate:* Successful parallel execution and clean result aggregation.
- **`E3.4` — Independent Audit & Release-Readiness Workflow:** Build `workflows/acceptance_audit.py` combining `differential-review`, `verification-before-completion`, and independent acceptance scoring. *Gate:* Workflow catches an intentionally planted regression in a test fixture.

---

## Phase E4: Project Intelligence and Continuity (`not_started`)

- **`E4.1` — Universal Versioned Continuation Protocol & Existing-Repo Compatibility:** Define the versioned machine-readable state schema (`PROJECT_MEMORY` / `CONTINUATION_STATE`), persistent ADRs/specs/acceptance-evidence/progress records, and non-destructive overlay compatibility preserving existing repository governance (`AGENTS.md`, `GEMINI.md`, CI, branch protections) at zero cost. *Gate:* Schema and governance-preservation tests pass on both greenfield and existing-repo fixtures.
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

---

## Phase E7: Optimization and Distribution (`not_started`)

- **`E7.1` — Token Budget & Routing Latency Optimization:** Profile prompt/rule/skill token footprint and trim redundancies. *Gate:* Measured token reduction with zero loss of routing accuracy.
- **`E7.2` — Antigravity CLI Strict Validation & Global Installation Guide:** Run `agy plugin validate --strict .`, verify clean global installation/uninstallation procedures, and update `README.md`. *Gate:* `agy plugin validate --strict .` exits `0`.
- **`E7.3` — Packaging, Versioning & Changelog Automation:** Establish semantic versioning workflow, release checklist, and automated pre-release validation script. *Gate:* Dry-run release bundle passes all checks.
- **`E7.4` — Distribution Readiness & Release Sign-Off:** Final security/supply-chain review (`differential-review`, `supply-chain-risk-auditor`) and explicit user release sign-off before any GitHub push or Marketplace submission. *Gate:* Human acceptance recorded.
