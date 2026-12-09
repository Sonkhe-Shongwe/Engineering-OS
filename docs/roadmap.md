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
  - *Deliverables:* [docs/architecture.md](architecture.md), [docs/engineering-decision-register.md](engineering-decision-register.md), [docs/roadmap.md](roadmap.md), [docs/acceptance-criteria.md](acceptance-criteria.md), [docs/validation-strategy.md](validation-strategy.md).
  - *Verification Gate:* All relative links resolve cleanly; `E0`–`E7` packages match `CONTINUATION_STATE.json`.
- **`E0.5` — Automated Validation & Local Git Checkpoint** (`verified`)
  - *Deliverables:* [scripts/validate_plugin.py](../scripts/validate_plugin.py), local Git repo on `main`, annotated tag `e0-foundation`.
  - *Verification Gate:* `python scripts/validate_plugin.py` exits `0` after final edit; `git status` clean; zero Git remotes; zero global install.

---

## Phase E1: Intelligent Skill Routing (`not_started`)

- **`E1.1` — Routing Taxonomy & Intent Classification Matrix:** Map task intents, risk tiers, and fallback rules across all 92 skills and 3 MCPs without duplicating skill instructions. *Gate:* 100% of registered skills mapped with deterministic conflict-resolution order.
- **`E1.2` — Engineering-OS Router Skill (`skills/engineering-router/SKILL.md`):** Author progressive-disclosure routing skill (`SKILL.md` + `references/`) following Antigravity one-level scan and frontmatter rules. *Gate:* Validator confirms valid skill directory, frontmatter `name == folder`, and concise token footprint.
- **`E1.3` — Plugin Runtime Rules (`rules/AGENTS.md`) Within Budget:** Author concise plugin-scoped operational rules (`< 8 KB`) enforcing router consultation and fallback discipline. *Gate:* Combined rules size verified comfortably inside Antigravity's `24 KB` / `20,000`-token budget.
- **`E1.4` — Deterministic Routing Scenario Verification:** Test routing matrix against >= 12 representative engineering prompts (UI, Postgres, Rust/C++, security audit, browser QA degraded fallback, research). *Gate:* Documented pass report with 0 duplicate/conflicting skill assignments.

---

## Phase E2: Specialist Engineering Agents (`not_started`)

- **`E2.1` — Agent Role Architecture & Tool Allowlist Design:** Define non-overlapping custom subagent roles, model tiers (`flash`, `pro`, `inherit`), and exact built-in tool allowlists (avoiding Antigravity's unmapped-tool hang bug). *Gate:* Design matrix verified against live tool declarations.
- **`E2.2` — Product, Requirements & Architecture Custom Subagents:** Author `agents/product-researcher.md`, `agents/requirements-engineer.md`, and `agents/system-architect.md`. *Gate:* Valid YAML frontmatter and schema checks.
- **`E2.3` — Implementation, UI, Security & Integration Subagents:** Author specialist build/review subagents integrating Superpowers, Impeccable/MWG, and Trail of Bits skills. *Gate:* Frontmatter, skill-path, and read/write boundary verification.
- **`E2.4` — Independent Acceptance Auditor Subagent & Schema Verification:** Author read-only `agents/acceptance-auditor.md` (no edit/write tools) and test invocation of each custom subagent in a controlled dry run. *Gate:* Every subagent loads and completes a bounded verification task without hanging.

---

## Phase E3: Dynamic Engineering Workflows (`not_started`)

- **`E3.1` — Windows `run_workflow` Runtime Compatibility Verification:** Test `run_workflow` on this Windows host specifically checking the `python3` PATH alias behavior (`LIM-003`) and document/implement a safe Windows-compatible workaround. *Gate:* Minimal `run_workflow` hello/trajectory test succeeds on Windows.
- **`E3.2` — Discovery-to-Architecture Pipeline Script:** Build `workflows/discover_and_architect.py` chaining research, requirements, and architecture agents with JSON-schema `finish` outputs. *Gate:* Successful end-to-end execution returning valid structured artifacts.
- **`E3.3` — Parallel Build-and-Verify Workflow Script:** Build `workflows/parallel_build_verify.py` using `parallel(..., workspace="branch")` and TDD verification gates. *Gate:* Successful parallel execution and clean result aggregation.
- **`E3.4` — Independent Audit & Release-Readiness Workflow:** Build `workflows/acceptance_audit.py` combining `differential-review`, `verification-before-completion`, and independent acceptance scoring. *Gate:* Workflow catches an intentionally planted regression in a test fixture.

---

## Phase E4: Project Intelligence and Continuity (`not_started`)

- **`E4.1` — Project Knowledge Schema & Decision Memory:** Extend continuity schemas for target projects (`PROJECT_MEMORY.json` / ADR templates) to persist architecture, conventions, and verification history across sessions. *Gate:* Schema validation tests pass on sample project memories.
- **`E4.2` — Automated Checkpoint & State Sync Skill and Helper:** Create `skills/continuity-manager/SKILL.md` and Python helper to refresh `CONTINUATION_STATE.json` from verified Git/test evidence without fabricating status. *Gate:* Helper rejects unverified `verified`/`accepted` state transitions.
- **`E4.3` — Windows-Native Safeguard Hooks (`hooks.json`):** Author root `hooks.json` using Windows-compatible `python` / `cmd` handlers (`PreToolUse` safety guardrails, `SessionStart` / `PreInvocation` debounced continuity reminder) strictly obeying camelCase protojson contracts. *Gate:* Unit tests feed sample protojson payloads on stdin and assert valid stdout JSON.
- **`E4.4` — Interruption-Recovery Drill & Context Budget Audit:** Simulate mid-task interruption and verify a fresh session resumes cleanly from `START_HERE.md` + `CONTINUATION_STATE.json`. *Gate:* Zero lost state and verified rule/context budget compliance.

---

## Phase E5: ChatGPT and GitHub Collaboration (`not_started`)

- **`E5.1` — Structured Handoff & Review Packet Format for ChatGPT:** Define deterministic, secret-scrubbed review/architecture handoff packets and response-ingestion rules. *Gate:* Packet generator strips secrets and validates schema.
- **`E5.2` — GitHub Issue, PR & CI Collaboration Playbooks and Templates:** Create skills/templates for issue triage, PR descriptions, review-response verification (`receiving-code-review`), and GitHub Actions (`github-actions-templates`). *Gate:* Templates validated and tested locally without requiring forced remote push.
- **`E5.3` — External Input Trust-Boundary & Secret-Leak Verification:** Add automated untrusted-input sanitization and secret-pattern scanning before external handoffs. *Gate:* Negative test suite catches planted tokens/prompt-injection markers.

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
