# Engineering-OS Implementation Roadmap

Every phase (`E0`–`E7`) is decomposed into measurable implementation packages with explicit deliverables and verification gates. **Phase E0** is `accepted`; **Phases E1–E5** (`E5` audit-reconciled `AUD-E5-01`–`07`) are `verified`; **Phase E6** is `in_progress` (`E6.1` runtime readiness & AcademIQ compatibility baseline; `E6.2`–`E6.5` `not_started`); and **Phase E7** is `not_started`.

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

## Phase E4: Project Intelligence and Continuity (`verified`)

- **`E4.1` — Universal Versioned Continuation Protocol & Existing-Repo Compatibility (`verified`):** Upgraded [schemas/continuation-state.schema.json](../schemas/continuation-state.schema.json) to `v2.0.0` with `sourceTreeSha256` revision locking, `repositoryIdentity`, `frameworkVersion`, `interruptedOperation`, `branchOwnership`, `existingGovernance`, and SHA-256 `integrity`, documented in [continuity-protocol.md](continuity-protocol.md).
- **`E4.2` — Repository Reconciliation, Interruption-Safe Checkpoints & Reusable Continuity Commands (`verified`):** Built Windows-native [scripts/eos_continuity.py](../scripts/eos_continuity.py) (`init --migrate`, `status`, `continue`, `checkpoint`, `verify-integrity`) and lifecycle skills (`eos-init`, `eos-continue`, `eos-checkpoint`, `eos-status`).
- **`E4.3` — Windows-Native Safeguard Hooks (`hooks.json`) & Concurrent Modification Guards (`verified`):** Authored root [hooks.json](../hooks.json) and [hooks/eos_hook_handler.py](../hooks/eos_hook_handler.py) enforcing `PreToolUse` plugin/traversal/branch locks and debounced `SessionStart`/`PreInvocation` protojson injections.
- **`E4.4` — Cross-Environment Interruption-Recovery Drill & Context Budget Audit (`verified`):** Verified `7/7` tests in [tests/test_e4_continuity.py](../tests/test_e4_continuity.py), dogfooded `v2.0.0` `CONTINUATION_STATE.json`, and published [e4-verification-report.md](e4-verification-report.md).

---

## Phase E5: ChatGPT and GitHub Collaboration (`verified`)

- **`E5.1` — Structured Bidirectional Handover Protocol & Reusable Handover/Audit Commands (`verified`):** Implemented strict `v1.0.0` [schemas/handover-packet.schema.json](../schemas/handover-packet.schema.json), [scripts/eos_handover.py](../scripts/eos_handover.py) (`export`, `ingest`, `acknowledge`, `audit`), atomic `.eos/handover-ledger.json` idempotency, and reusable lifecycle skills [eos-handover](../skills/eos-handover/SKILL.md) and [eos-audit](../skills/eos-audit/SKILL.md) integrated with [engineering-router](../skills/engineering-router/SKILL.md).
- **`E5.2` — GitHub Authoritative Checkpoint, Branch Ownership & PR/Audit Playbooks (`verified`):** Authored [collaboration-protocol.md](collaboration-protocol.md), [PR Audit Checklist](templates/pr-audit-checklist.md), and [Handover Summary](templates/handover-summary.md) documenting the 8-step asynchronous Antigravity <-> GitHub <-> ChatGPT workflow across public and isolated private client repositories at zero additional expenditure.
- **`E5.3` — External Input Trust-Boundary, Secret-Leak & Non-Assumption Verification (`verified`):** Enforced JSON-backslash-aware credential/local-path/prompt-injection scanning, cross-repo and spoofed-remote rejection, non-escalation checks (`selfGrantProhibited: true`, `humanSignOffRequiredForAcceptance: true`), uncommitted-work/stale-commit refusal, `directRealTimeAiToAi: false` invariant, and `6/6` negative/round-trip regression tests in [tests/test_e5_collaboration.py](../tests/test_e5_collaboration.py), plus [e5-verification-report.md](e5-verification-report.md).

---

## Phase E6: Comprehensive Practical Validation (`in_progress`)

- **`E6.1` — Antigravity Runtime Readiness & AcademIQ Compatibility Baseline (`in_progress`):** Reconcile prerequisite E5 audit findings (`AUD-E5-01`–`07`), empirically verify Antigravity runtime plugin discovery (`LIM-001`, `LIM-008`), prepare reversible global-install scope/backup/rollback (if authorized), and establish non-destructive compatibility strategy for **AcademIQ** (`Sonkhe-Shongwe/AcademIQ-`, observed HEAD `fc2fb53e75bf8d5f8906b2163f6ef984be8edfc9`, next proposed phase `A4` UI/UX and visual identity) without creating competing continuation state. *Gate:* Runtime readiness evidence + [e5-audit-reconciliation.md](e5-audit-reconciliation.md) + [e6-runtime-readiness-report.md](e6-runtime-readiness-report.md) verified.
- **`E6.2` — End-to-End Practical Delivery Trial on AcademIQ (`not_started`):** When explicitly authorized, execute Engineering-OS end-to-end on AcademIQ (preserving existing governance, research, adopted requirements, feasibility, architecture, and historical records) across `A4` UI/UX & visual identity and subsequent multi-stack implementation/verification waves with genuine GitHub-mediated ChatGPT collaboration. *Gate:* Working software verified by automated tests, browser/runtime checks, and live GitHub handover cycle.
- **`E6.3` — Degradation, Sandbox & Failure-Recovery Validation (`not_started`):** Test fallback paths (`chrome-devtools` absent, offline `npx`, `impeccable` launcher unavailable, interruption recovery) and verify graceful continuation. *Gate:* All fallback paths produce accurate limitations without silent failure.
- **`E6.4` — Independent Acceptance Audit & Scorecard (`not_started`):** Run `acceptance-auditor` and live ChatGPT source audit independently over the trial artifacts and publish an evidence-backed scorecard. *Gate:* All acceptance gates pass with zero fabricated claims.
- **`E6.5` — Two-Repository Isolation & Continuation Drill (`not_started`):** Run Engineering-OS against AcademIQ and a second smaller independent reference repository sharing one framework mode and verify independent identities, specs, continuation histories, branches, credentials, and acceptance evidence with zero cross-project contamination. *Gate:* Both repositories resume and checkpoint cleanly with zero shared-state leakage or cross-repo mismatch acceptance.

---

## Phase E7: Optimization and Distribution (`not_started`)

- **`E7.1` — Token Budget & Routing Latency Optimization:** Profile prompt/rule/skill token footprint and trim redundancies. *Gate:* Measured token reduction with zero loss of routing accuracy.
- **`E7.2` — Antigravity CLI Strict Validation & Global Installation Guide:** Run `agy plugin validate --strict .`, verify clean global installation/uninstallation procedures, and update `README.md`. *Gate:* `agy plugin validate --strict .` exits `0`.
- **`E7.3` — Packaging, Versioning & Changelog Automation:** Establish semantic versioning workflow, release checklist, and automated pre-release validation script. *Gate:* Dry-run release bundle passes all checks.
- **`E7.4` — Distribution Readiness & Release Sign-Off:** Final security/supply-chain review (`differential-review`, `supply-chain-risk-auditor`) and explicit user release sign-off before any GitHub push or Marketplace submission. *Gate:* Human acceptance recorded.
