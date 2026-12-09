# Engineering Decision Register

Architectural Decision Records (ADRs) established in **Phase E0 (Foundation)** on `2026-12-09`.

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
