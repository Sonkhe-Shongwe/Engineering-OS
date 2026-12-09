# Engineering Decision Register

Architectural Decision Records (ADRs) established across **Phase E0 (`ADR-001`–`ADR-011`)**, **Phase E1 (`ADR-012`)**, **Phase E2 (`ADR-013`–`ADR-014`)**, **Phase E3 (`ADR-015`)**, **Phase E4 (`ADR-016`–`ADR-017`)**, **Phase E5 (`ADR-018`)**, and **E5 Audit Reconciliation / E6 Readiness (`ADR-019`)** on `2026-12-09` (`ADR-001`–`ADR-008` preserved; `ADR-006`, `ADR-008`, and `ADR-009` reconciled).

---

## ADR-001: Native Antigravity Plugin Architecture

- **Status:** Accepted
- **Date:** `2026-12-09`
- **Context:** Engineering-OS needs a portable, native Antigravity distribution and discovery unit that works cleanly across Antigravity 2.0 App, IDE extensions, and CLI without custom loaders.
- **Decision:** Package Engineering-OS as a native Antigravity plugin rooted at `plugin.json` conforming strictly to `https://antigravity.google/schemas/v1/plugin.json` (`additionalProperties: false`, `name: "engineering-os"`).
- **Alternatives Considered:** Loose `.agents/` workspace files only; custom non-standard manifest keys (`id`, `capabilities`, `phases`). Rejected because unknown keys are silently discarded by Antigravity and loose files lack unit lifecycle toggling.
- **Consequences:** All metadata lives in standard v1 `plugin.json`; framework-specific state lives in dedicated files (`CONTINUATION_STATE.json`, `docs/`).

---

## ADR-002: Orchestration Over Duplication

- **Status:** Accepted
- **Date:** `2026-12-09`
- **Context:** The workstation already contains 92 discovered skills, 6 plugins, 3 active MCP servers, and the global `Universal Software Engineering Constitution`.
- **Decision:** Engineering-OS routes, composes, and enforces gates across existing capabilities without copying, wrapping, or modifying third-party skills or global rules.
- **Alternatives Considered:** Forking or vendoring third-party skills inside `Engineering-OS/skills/`. Rejected due to maintenance drift, context bloat, and explicit user constraints.
- **Consequences:** Skill routing tables and fallback rules must track upstream availability empirically via [capability-registry.md](capability-registry.md).

---

## ADR-003: Progressive Disclosure & Deferred Plugin Subdirectories

- **Status:** Accepted
- **Date:** `2026-12-09`
- **Context:** Antigravity injects `AGENTS.md` (capped at `24,000` bytes; shared `20,000`-token rules budget) and scans `skills/`, `agents/`, and `rules/` one level deep at startup.
- **Decision:** Keep [AGENTS.md](../AGENTS.md) minimal (`< 6 KB` target), keep documentation under `docs/` for on-demand loading, and defer creating `skills/`, `agents/`, `rules/`, and `hooks.json` until Phases `E1`–`E4` rather than shipping empty stubs in E0.
- **Alternatives Considered:** Creating empty `skills/`, `agents/`, and `rules/` folders or placeholder `SKILL.md` files in E0. Rejected to prevent noise, false capability claims, and wasted context budget.
- **Consequences:** Phase E0 ships clean governance, architecture, registry, continuity, and validation tooling with zero stub runtime components.

---

## ADR-004: Windows-Native Execution First

- **Status:** Accepted
- **Date:** `2026-12-09`
- **Context:** Inspection on this Windows host showed PowerShell `5.1.26100.9818`, working `python` (`3.12.3`), absent `jq`, `bash.exe` pointing to WSL, and `python3.exe` failing with `ResourceUnavailable` (broken Windows Store App Execution Alias).
- **Decision:** Author all Phase E0 scripts and future plugin helpers using `python` (3.12 stdlib) and PowerShell 5.1 / `cmd`-compatible invocations with zero reliance on `bash`, `jq`, or `python3`.
- **Alternatives Considered:** Shelling out to `bash` scripts or `jq`. Rejected because POSIX tooling is unreliable or unavailable on native Windows.
- **Consequences:** Local tooling works deterministically inside Windows sandbox; Phase `E3.1` must verify `run_workflow`'s `python3` requirement before Phase `E3` workflows ship.

---

## ADR-005: Zero-Cost Deterministic Local Validation

- **Status:** Accepted
- **Date:** `2026-12-09`
- **Context:** `agy` CLI is not installed on `PATH` on this workstation, preventing immediate execution of `agy plugin validate --strict .`, and zero paid services are permitted.
- **Decision:** Build [scripts/validate_plugin.py](../scripts/validate_plugin.py) using Python 3.12 stdlib only to enforce the Antigravity v1 `plugin.json` schema, `AGENTS.md` size/frontmatter rules, `CONTINUATION_STATE.json` schema & truthfulness, and Markdown link integrity offline. Pair it with `agy plugin validate --strict .` whenever `agy` is available.
- **Alternatives Considered:** Relying solely on manual inspection or installing third-party npm/pip JSON schema validators. Rejected to avoid network/cost dependencies and human verification error.
- **Consequences:** Every commit and phase checkpoint has reproducible, offline `0`-cost verification evidence while honestly logging `agy CLI` as an unexecuted check.

---

## ADR-006: File-Based Continuity Protocol

- **Status:** Accepted
- **Date:** `2026-12-09`
- **Context:** Multi-phase engineering spans many conversations and context compactions. Relying on conversation memory risks losing state or overstating progress.
- **Decision:** Standardize session handoff on [START_HERE.md](../START_HERE.md) (human/agent entry point) paired with [CONTINUATION_STATE.json](../CONTINUATION_STATE.json) validated against [schemas/continuation-state.schema.json](../schemas/continuation-state.schema.json).
- **Alternatives Considered:** Markdown-only status notes or external database persistence. Rejected because Markdown status drifts easily and databases add runtime dependencies.
- **Consequences:** Any fresh session can deterministically reconstruct exact progress, tool limitations, and the next authorized package.
- **Reconciliation Note (`2026-12-09`):** `ADR-006` remains valid as the local persistence foundation and is extended by `ADR-009` and `ADR-010` into a universal, versioned cross-platform continuation protocol synchronized via private GitHub repositories for published state.

---

## ADR-007: Technology-Independent Core with Routed Stack Adapters

- **Status:** Accepted
- **Date:** `2026-12-09`
- **Context:** Engineering-OS must support web, backend, systems (Rust/C++), Python, ML, and mobile (Swift/Expo) projects.
- **Decision:** Keep Engineering-OS core lifecycle phases (Discovery, Requirements, Architecture, Build, Verify, Audit, Continuity) stack-agnostic, delegating stack specifics to routed specialist skills (Vercel, Supabase, Trail of Bits, Wshobson, Modern Web Guidance, Write-Swift).
- **Alternatives Considered:** Hardcoding a single stack (e.g., Next.js + Postgres) into core rules. Rejected as violating technology independence.
- **Consequences:** Framework-neutral orchestration remains reusable across any repository.

---

## ADR-008: Deferred Global Installation & Remote Publishing

- **Status:** Accepted
- **Date:** `2026-12-09`
- **Context:** Phase E0 explicitly forbids installing Engineering-OS globally (`~/.gemini/config/plugins/`), modifying global config, or publishing to GitHub.
- **Decision:** Keep Phase E0 strictly confined to the local Git repository on branch `main` with annotated tag `e0-foundation` and zero Git remotes. Defer global installation (`E7.2`) and remote distribution (`E7.4`) until Phases `E1`–`E6` are built and practically validated.
- **Alternatives Considered:** Symlinking into `~/.gemini/config/plugins/` during E0. Rejected as violating explicit Phase E0 constraints.
- **Consequences:** Zero side effects on the user's active global Antigravity workspace during foundation setup.
- **Reconciliation Note (`2026-12-09` — E0):** `ADR-008` governed the *Engineering-OS plugin repository itself during Phase E0* (strictly local-only, zero Git remotes, zero global install until authorized). It was reconciled with `ADR-009`, which established private GitHub repositories as the authoritative shared checkpoint and communication layer for *published project state* in Engineering-OS's `E4`/`E5` target architecture.
- **Reconciliation Note (`2026-12-09` — Public GitHub Sync):** On `2026-12-09`, the owner manually created and explicitly authorized public GitHub repository `https://github.com/Sonkhe-Shongwe/Engineering-OS`, superseding the deferred-GitHub-push and private-repo constraints for Engineering-OS itself while keeping global installation (`globallyInstalled: false`) and Phases `E2`–`E7` deferred.

---

## ADR-009: GitHub as Authoritative Shared Checkpoint & Asynchronous Collaboration Layer

- **Status:** Accepted
- **Date:** `2026-12-09`
- **Context:** Cross-machine, cross-model, and multi-agent engineering requires durable shared project knowledge with zero additional expenditure and zero fabricated real-time connectivity.
- **Decision:** Establish local development paired with **private GitHub repositories** as durable shared project knowledge and the authoritative checkpoint and communication layer for published project state. Explicitly prohibit assuming any external agent has access to uncommitted local work or claiming direct real-time inter-agent communication.
- **Alternatives Considered:** Paid hosted state databases or SaaS agent brokers; local-only files without remote authority; claiming live agent-to-agent RPC. Rejected due to cost, lack of cross-device recovery, or false runtime assumptions.
- **Consequences:** All cross-platform state exchange occurs via committed, pushed repository artifacts, pull requests, issues, or versioned handover packets anchored to Git commit SHAs/tags; local work remains explicitly local-only until reconciled and checkpointed.
- **Reconciliation Note (`2026-12-09`):** While Engineering-OS targets private GitHub repositories by default for client/team projects in `E4`/`E5`, the Engineering-OS framework repository itself (`https://github.com/Sonkhe-Shongwe/Engineering-OS`) is explicitly authorized by the owner as **public**.

---

## ADR-010: Universal Versioned Continuation Protocol & Cross-Platform Interoperability

- **Status:** Accepted
- **Date:** `2026-12-09`
- **Context:** Projects must recover deterministically across conversations, AI models (Antigravity, ChatGPT, and other compatible engineering agents), computers, and development environments, including pre-existing repositories with established governance.
- **Decision:** Standardize a universal, schema-versioned continuation protocol (`CONTINUATION_STATE.json`, persistent architectural decisions, specifications, acceptance evidence, progress records, and structured bidirectional handover packets) designed for non-destructive compatibility with existing repositories and their established governance (`AGENTS.md`, `GEMINI.md`, CI pipelines, branch protections).
- **Alternatives Considered:** Antigravity-proprietary session state; overwriting target repository governance files. Rejected because proprietary state breaks ChatGPT/multi-agent interoperability and overwriting governance disrupts existing projects.
- **Consequences:** `E1`–`E3` outputs must remain tool-agnostic and schema-friendly; `E4` and `E5` implement full repository reconciliation, cross-environment recovery, and bidirectional handover workflows.

---

## ADR-011: Branch Ownership, Concurrent Modification Safeguards, Independent Auditing & Reusable Lifecycle Commands

- **Status:** Accepted
- **Date:** `2026-12-09`
- **Context:** Parallel subagents, multiple machines, and multi-agent handovers risk conflicting branch edits, stale checkpoints, and self-grading bias.
- **Decision:** Require explicit branch ownership and concurrent-modification reconciliation safeguards, strict separation between implementation roles and independent read-only acceptance auditing, and a cohesive set of reusable native plugin skill commands (`/eos-init`, `/eos-continue`, `/eos-checkpoint`, `/eos-handover`, `/eos-audit`, `/eos-status`) planned for Phases `E4`–`E5`.
- **Alternatives Considered:** Implicit shared-branch editing; permitting implementer agents to self-certify acceptance; inventing unsupported slash-command configuration files. Rejected due to overwrite/merge risks, verification bias, and Antigravity schema non-compliance.
- **Consequences:** `E2` enforces read-only auditor tool allowlists, `E3` binds parallel workers to isolated branches with ownership metadata, and `E4`/`E5` deliver the reusable lifecycle skills and Windows-native safeguard hooks.

---

## ADR-012: Hybrid Native-First Skill Routing with Machine-Readable Composition Matrix

- **Status:** Accepted
- **Date:** `2026-12-09`
- **Context:** Antigravity natively discovers installed skill `name` and `description` metadata for single-skill tasks, but native discovery alone does not encode multi-skill dependency chains, cross-ecosystem conflict arbitration (`CONF-001`–`CONF-008`), empirical degradation fallbacks (`chrome-devtools-plugin` -> `subagent:browser`), or strict context-budget caps.
- **Decision:** Implement a hybrid native-first architecture (`E1.1`–`E1.4`): defer trivial single-skill prompts to Antigravity's native discovery while routing multi-domain, stack-composed, overlapping, or degraded tasks through `skills/engineering-router/` backed by a schema-validated `routing-matrix.json` (`99` capabilities) and deterministic Python `3.12` resolver (`resolve_route.py`), governed by a compact plain-Markdown `rules/AGENTS.md` (`2,999` bytes).
- **Alternatives Considered:** Pure Markdown prose routing rules only (non-testable, prone to drift/omission across 99 capabilities); replacing Antigravity native discovery for every trivial prompt (unnecessary token and tool overhead).
- **Consequences:** Every routing rule, dependency prerequisite, conflict arbitration, and fallback is deterministically testable offline (`tests/test_e1_routing.py`) and reusable by `E2` custom subagents and `E3` dynamic workflows without duplicating third-party skill instructions.

---

## ADR-013: Role-Scoped Specialist Subagents with Hard Read-Only Acceptance Auditor Separation

- **Status:** Accepted
- **Date:** `2026-12-09`
- **Context:** Antigravity custom subagents (`agents/*.md`) hang if unmapped tool names are listed in `tools`, and permitting implementation agents to self-certify acceptance introduces grading bias.
- **Decision:** Define **7** role-scoped custom subagents (`product-researcher`, `requirements-engineer`, `system-architect`, `software-implementer`, `ui-design-engineer`, `security-integration-reviewer`, `acceptance-auditor`) validated against `schemas/agent-frontmatter.schema.json` using strictly verified Antigravity built-in tool names. Restrict `write_file`/`edit_file` strictly to the two implementers, and isolate `acceptance-auditor` to `tools: [read_file, send_message]`, `commandExecutionPolicy: off`, `inheritMcp: false`.
- **Alternatives Considered:** Unscoped all-tool subagents; allowing implementers or reviewers with shell access to issue final `accepted` status. Rejected due to least-privilege, hang risk, and verification bias.
- **Consequences:** All subagents route skills through `skills/engineering-router` without duplicating third-party skill content; `E3.1` must verify `run_workflow` compatibility with `mainAgent: false` and automatic `finish` tool injection before Phase `E3` workflows ship.

---

## ADR-014: Multi-Project Repository Isolation & Framework-Version Compatibility

- **Status:** Accepted
- **Date:** `2026-12-09`
- **Context:** A single globally installed `engineering-os` framework will orchestrate multiple completely independent client software repositories on the same machine (for example, a Weather App and a Device Monitoring App). Any shared state inside the plugin directory or unvalidated schema assumptions risks cross-project state, branch, credential, or acceptance-evidence contamination.
- **Decision:** Keep the shared `engineering-os` framework stateless across target projects and enforce strict per-repository isolation across all six lifecycle dimensions (repository identity/working directory, requirements/architecture, continuation state/history, branch ownership/checkpoints, environments/credentials, and verification evidence/acceptance criteria). Require planned `E4` continuation manifests and `E5` handover packets to carry `schemaVersion`, `frameworkVersion`, and `repositoryIdentity`, and add a mandatory **two-repository isolation and continuation drill** to Phase `E6` acceptance criteria (`AC-E6-05`).
- **Alternatives Considered:** Storing a central multi-repo SQLite/JSON cache inside `~/.gemini/config/plugins/engineering-os/` or omitting framework version metadata from checkpoints. Rejected due to cross-project leakage risk and unsafe upgrades when the shared plugin evolves.
- **Consequences:** `E3` workflow outputs record `frameworkVersion` and `repositoryRoot` without writing project state into `engineering-os`; `E4`/`E5` implement full `frameworkVersion` + `repositoryIdentity` compatibility checks; `E6` validates two independent repositories side-by-side before `E7` distribution.

---

## ADR-015: Adaptive Dynamic Workflows & Bounded Execution Guardrails

- **Status:** Accepted
- **Date:** `2026-12-09`
- **Context:** Phase `E3` dynamic workflows (`workflows/*.py`) execute via Antigravity's `run_workflow` runtime (verified on Windows via bundled Python `3.13.18` in `E3.1`). Blindly running every specialist agent on every prompt wastes tokens and latency, concurrent branches without disjoint path ownership risk merge collisions, unbounded retries cause speculative fix loops, and offline tests inside Windows Standard Sandbox hang if they construct `asyncio` `ProactorEventLoop` loopback sockets (`socket.socketpair()`).
- **Decision:** Require all `E3` workflows (`discover_and_architect.py`, `parallel_build_verify.py`, `acceptance_audit.py`) to be self-contained stdlib-only scripts emitting [workflow-output.schema.json](../schemas/workflow-output.schema.json), defaulting to empirically verified built-in `research`/`self` runtime types until `LIM-008` global plugin loading is validated, adapting stage execution to complexity/governance/route inputs, enforcing pre-flight DAG + disjoint `ownedPaths` partitioning + `max_retries <= 3` + duplicate-`rootCauseSignature` loop stops, enforcing deterministic hard-fail audit overrides, and running offline tests through a socket-free bounded coroutine stepper (`_run_coro`).
- **Alternatives Considered:** Unconditional full-pipeline execution; importing local helper modules directly inside `run_workflow` scripts (forbidden by `run_workflow`); using `asyncio.run` inside sandboxed unit tests. Rejected due to runtime incompatibility, sandbox hangs, and loop/cost hazards.
- **Consequences:** All 4 workflows work cleanly both live under `run_workflow` and deterministically offline inside Windows Standard Sandbox.

---

## ADR-016: Universal Versioned Continuation Protocol (`v2.0.0`) & Non-Destructive Adoption

- **Status:** Accepted
- **Date:** `2026-12-09`
- **Context:** Phase `E4` requires any compatible engineering agent (Antigravity, ChatGPT, or future sessions on another workstation) to recover authoritative project state, authorization boundaries, test freshness, interrupted operations, and branch leases from GitHub/disk without conversation transcripts, while preserving existing repository governance and isolating multiple client repositories sharing one framework installation.
- **Decision:** Upgrade [continuation-state.schema.json](../schemas/continuation-state.schema.json) to `v2.0.0` (provider-neutral, `additionalProperties: false`, explicit `repositoryIdentity`, `frameworkVersion`, `sourceRevision.sourceTreeSha256` excluding `CONTINUATION_STATE.json` itself to avoid circular checkpoint invalidation, `interruptedOperation`, `branchOwnership`, `local` vs `published` checkpoints, `historicalContextRefs`, `existingGovernance`, and `integrity.canonicalSha256`). Implement `scripts/eos_continuity.py` using atomic `fsync`+`os.replace` writes, `--expected-repo-id` and `--expected-integrity` concurrency guards, non-destructive `init --migrate`, and four native plugin skills (`eos-init`, `eos-continue`, `eos-checkpoint`, `eos-status`).
- **Alternatives Considered:** Storing state centrally under `~/.gemini/config/plugins/` or hashing `HEAD` including `CONTINUATION_STATE.json` directly. Rejected due to cross-project contamination and self-referential commit-hash invalidation.
- **Consequences:** Modifying any tracked source file deterministically marks verification `stale`, cloning or committing preserves `sourceTreeSha256`, and external repos never write into `engineering-os`.

---

## ADR-017: Windows-Native Protojson Lifecycle Hooks & Concurrent Modification Guards

- **Status:** Accepted
- **Date:** `2026-12-09`
- **Context:** Antigravity `hooks.json` handlers run synchronously via `cmd /c` on Windows with strict camelCase protojson stdin/stdout, fail open on malformed output, and require explicit debouncing in `PreInvocation` to avoid repeating injections on every model call.
- **Decision:** Place [hooks.json](../hooks.json) at the plugin root delegating cleanly to Python `3.12` [eos_hook_handler.py](../hooks/eos_hook_handler.py) (zero `bash`/`sh`/`jq`/`python3`). Enforce `PreToolUse` `deny` guards on cross-project `PLUGIN_ROOT` writes, `..`/symlink path escapes, locked `branchOwnership.activeBranch`/`ownedPaths` conflicts, force-pushes/history-rewrites/global-plugin mutations; emit `force_ask` on remote pushes/remote configuration; and restrict `SessionStart`/`PreInvocation` injections to debounced `invocationNum == 0` summaries cached under `artifactDirectoryPath/scratch/`.
- **Alternatives Considered:** Shelling out to WSL `bash` scripts or omitting hook guards until `E5`. Rejected due to Windows incompatibility (`LIM-006`) and concurrent modification risks.
- **Consequences:** All hook contracts pass `cmd /c` protojson unit tests cleanly offline; live plugin-loader hook dispatch remains tracked under `LIM-008` until global installation is authorized.

---

## ADR-018: Structured Bidirectional Handover Protocol, Trust-Boundary Scanner & Read-Only Auditing

- **Status:** Accepted
- **Date:** `2026-12-09`
- **Context:** Phase `E5` establishes asynchronous collaboration between Antigravity and ChatGPT via GitHub repositories without direct live platform bridging or paid APIs, while fixing the `E4` audit findings (`AUD-E4-01`–`AUD-E4-07`). External handover artifacts imported from GitHub PRs or external reviews are untrusted inputs that could carry leaked secrets, local path references, prompt-injection directives, stale commit references, duplicate IDs, or unauthorized phase promotions.
- **Decision:** Introduce strict Draft 2020-12 schema [handover-packet.schema.json](../schemas/handover-packet.schema.json) (`v1.0.0`, `additionalProperties: false`, SHA-256 `integrity.canonicalSha256`) and Windows-native CLI [eos_handover.py](../scripts/eos_handover.py) (`export`, `ingest`, `acknowledge`, `audit`), plus reusable lifecycle skills `eos-handover` and `eos-audit` and templates under [collaboration-protocol.md](collaboration-protocol.md). Require non-escalation invariants (`selfGrantProhibited: true`, `humanSignOffRequiredForAcceptance: true`, `untrustedUntilValidated: true`), repository and sanitized remote URL matching, `publishedConfirmed` / ancestor-commit validation, atomic `.eos/handover-ledger.json` idempotency with conflicting-duplicate rejection, JSON-backslash-aware secret/leak/injection scanning, linked resolution commits, and strictly non-mutating `audit` execution.
- **Alternatives Considered:** Unstructured Markdown handover notes or permitting external reviewers to mutate `CONTINUATION_STATE.json` phase authorization directly. Rejected due to spoofability, stale-state ambiguity, and authority-escalation risks.
- **Consequences:** Both public repositories (such as `Engineering-OS` itself by explicit owner authorization) and private client repositories can exchange verifiable handover packets over GitHub commits/PRs with machine-checked trust boundaries; live external GitHub PR execution and installed-plugin dispatch remain tracked under `LIM-008` until `E6`/`E7`.

---

## ADR-019: E5 Audit Hardening — Metadata-Only Descendants, Direct Remote Probing, Immutable Packets & Multi-Dimensional Audits

- **Status:** Accepted
- **Date:** `2026-12-09`
- **Context:** Independent E5 source-level auditing (`AUD-E5-01`–`AUD-E5-07`) identified seven integrity, schema, and lifecycle-boundary defects: publishing a handover packet advanced `HEAD` and could make the packet appear stale, `.eos/` lacked a strict metadata-vs-source boundary, caller-supplied `--live-remote-sha` could assert `live_remote_verified` without probing `origin`, `_verify_handover_structure` skipped nested schema validation, `acknowledge` lacked commit ancestry/evidence checks and mutated packet `canonicalSha256`, and `audit` awarded `PASS` without checking publication, open handovers, or human acceptance separation.
- **Decision:** Harden `eos_continuity.py`, `eos_handover.py`, and `schemas/` so: (1) `is_continuity_metadata_path()` strictly isolates whitelisted continuity/handover/acknowledgement files while excluding arbitrary `.eos/` files from metadata exemption; (2) `cmd_ingest` accepts ancestor packets whose descendant commits up to `HEAD` touch only whitelisted continuity metadata (`metadataOnlyDescendant: true`); (3) `--verify-remote` executes direct `git ls-remote --heads origin refs/heads/<branch>` verification while caller-supplied `--live-remote-sha` classifies strictly as `caller_asserted_unverified` (`synchronized: false`); (4) `_verify_handover_structure` enforces recursive Draft 2020-12 schema + symmetric repository identity validation; (5) handover packets stay byte-for-byte immutable while `cmd_acknowledge` records signed records under `.eos/acknowledgements/` and signed `v1.1.0` ledger history after verifying commit ancestry and fresh passing evidence; and (6) `cmd_audit` separates `sourceVerification`, `publicationReadiness`, `ledgerAndMetadataIntegrity`, and `independentAcceptance`, reserving `PASS` (`automated_pre_acceptance_checks_only`) for live-verified clean states with zero open handovers or unexecuted checks.
- **Alternatives Considered:** Weakening source-freshness checks across all descendant commits; mutating packet integrity hashes in place; trusting caller-asserted remote SHAs. Rejected due to stale-audit laundering, broken ledger identity, and unverified publication claims.
- **Consequences:** All seven audit findings are covered by offline regression tests (`test_regression_e5_01`–`07`) and documented in [e5-audit-reconciliation.md](e5-audit-reconciliation.md); live remote verification uses `--verify-remote` outside Windows Standard Sandbox when `origin` is queried over HTTPS.
- **Round 2 Reconciliation Note (`2026-12-09`, `v0.6.2`):** Following ChatGPT's independent `CONDITIONAL` audit of `15bb9bbd500f6bc5c9f2a7294ec18a6965e7695f`, hardened `cmd_export` for immutable identity + idempotent retry semantics (`status: "already_exported"`), bound `cmd_acknowledge` `resolved`/`reconciled` evidence to `compute_commit_source_tree_sha256(repo, res_commit)`, added bidirectional acknowledgement-vs-ledger reconciliation (`missing`/`conflicting`/`orphaned`) in `cmd_audit`, and added [eos_install_helper.py](../scripts/eos_install_helper.py) verifying `workflows/` inclusion and full prior-install restoration on rollback.

---

## ADR-020: Controlled Global Installation (`v0.6.2`), Backup-Verified Swap & Live Runtime Findings

- **Status:** Accepted
- **Date:** `2026-12-09`
- **Context:** Owner authorized installation of the official Antigravity CLI (`agy`), reversible global installation of `engineering-os` `v0.6.2`, and live `E6.1` runtime readiness verification, subject to pre-install SHA-256 backup validation, preserve-on-failure install/rollback semantics, strict sibling plugin preservation, and zero modification to `Sonkhe-Shongwe/AcademIQ-`.
- **Decision:** Harden [eos_install_helper.py](../scripts/eos_install_helper.py) with `_verify_backup_integrity`, `stage`, `verify-backup`, preserve-on-failure directory swaps in `cmd_install`, and pre-swap backup hash validation in `cmd_rollback`. Install official `agy` CLI (`1.5.27`), pass `agy plugin validate --strict` on the clean 36-file staged payload, create verified backups under `~/.gemini/config/backups/`, attempt `agy plugin install <staged>` first and fall back deterministically to `eos_install_helper.py install` after `agy plugin install` hit Windows `os.Rename` `Access is denied`, then re-run `agy plugin validate --strict` and live Language Server / hook / cross-workspace isolation probes directly against the installed `%USERPROFILE%\.gemini\config\plugins\engineering-os\` directory.
- **Alternatives Considered:** Installing without verified SHA-256 backup/swap guards; skipping `agy plugin install` check; claiming full `E6.1` verification despite `run_workflow` rejecting custom `type_name="acceptance-auditor"` inside the pre-install session. Rejected due to safety, evidence, and honesty requirements.
- **Consequences:** `LIM-001` is resolved (`agy 1.5.27` strict validation passes with `0` findings); global discovery (`GetAllPlugins`, `agy plugin list --json`), protojson hooks, cross-workspace continuity/handover isolation, and 6/6 sibling plugin SHA-256 integrity are verified; `E6.1` stays `in_progress` with `LIM-008` narrowing the remaining check to fresh post-install session testing of `run_workflow` custom `type_name`.
