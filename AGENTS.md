# Engineering-OS Workspace Rules

This file is an Antigravity workspace rule (`AGENTS.md`, plain Markdown, no YAML frontmatter) governing all engineering work inside the `Engineering-OS` repository.

## 1. Authority & Precedence

- The global **Universal Software Engineering Constitution** (`RULE[user_global]`) remains supreme and authoritative.
- These repository rules add project-specific constraints for `Engineering-OS` without contradicting, weakening, or duplicating global rules.

## 2. Session Startup & Continuity Protocol

1. Read [START_HERE.md](START_HERE.md) and [CONTINUATION_STATE.json](CONTINUATION_STATE.json) before planning or editing any file.
2. Check the active phase, `nextAuthorizedPackage`, and `knownLimitations` before proposing work.
3. Do not begin a new roadmap phase (`E1`–`E7`) unless explicitly authorized by the user.

## 3. Non-Duplication & Ecosystem Boundaries

- **Never** modify, overwrite, or duplicate files in `~/.gemini/config/`, global skills, installed plugins, or unrelated repositories.
- **Never** re-implement capabilities already provided by installed ecosystems (Superpowers, Context7, Parallel, Modern Web Guidance, Chrome DevTools, Impeccable, Emil Kowalski, Vercel, Supabase, Trail of Bits, Wshobson, Figma, Find Skills). Design orchestration, routing, and composition rules instead.
- **Never** invent unsupported Antigravity configuration keys or directories. Validate all schemas against official Antigravity specifications.

## 4. Antigravity Plugin Compliance

- Keep `plugin.json` strictly compliant with `https://antigravity.google/schemas/v1/plugin.json` (`additionalProperties: false`).
- Keep `AGENTS.md` plain Markdown (no YAML frontmatter) and strictly below Antigravity's `24,000`-byte per-file limit.
- When modular `rules/*.md`, `skills/*/SKILL.md`, `agents/*.md`, or `hooks.json` are added in future phases (`E1`–`E4`), obey Antigravity's one-level scan depth and exact frontmatter contracts.
- Never create empty placeholder component directories (`skills/`, `agents/`, `rules/`).

## 5. Windows-Native Discipline

- Author all repository automation for **Windows (`PowerShell 5.1` + `Python 3.12` stdlib)** first.
- Always invoke `python`, **never** `python3` (on this host `python3.exe` is a broken Windows Store alias), `bash`, or `jq` in repository scripts.
- Respect sandbox boundaries: keep repository validation runnable offline inside the standard sandbox with zero paid services or external network dependencies.

## 6. Evidence-Before-Status Rule

- Distinguish strictly between `proposed`, `implemented`, `tested`, `verified`, and `accepted`.
- Never mark any phase or package `verified` or `accepted` without running `python scripts/validate_plugin.py` after the final edit and observing `0` failures.
- Update [CONTINUATION_STATE.json](CONTINUATION_STATE.json) and [docs/capability-registry.md](docs/capability-registry.md) whenever environment assumptions, limitations, or verification evidence change.

## 7. Release & Deployment Guardrails

- Do **not** install `engineering-os` globally into `~/.gemini/config/plugins/` unless explicitly instructed.
- Do **not** add GitHub remotes or push commits/tags to remote repositories unless explicitly instructed.
