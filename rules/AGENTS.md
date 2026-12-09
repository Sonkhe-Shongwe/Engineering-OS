# Engineering-OS Runtime Routing Rules

These plugin-scoped rules (`rules/AGENTS.md`, plain Markdown, no YAML frontmatter) govern runtime skill selection, sequencing, fallbacks, and cross-platform continuity safeguards whenever `engineering-os` is active.

## 1. Governance Precedence & Host Compatibility

- The global **Universal Software Engineering Constitution** (`RULE[user_global]`) and any target repository's `AGENTS.md`, `GEMINI.md`, CI checks, and branch protections remain supreme.
- Never overwrite or discard a target repository's established governance; operate strictly as a non-destructive orchestration layer.

## 2. Native-First Skill Routing Policy

- **Single-skill tasks:** Allow Antigravity's native skill discovery to load the matching installed skill directly without extra routing overhead.
- **Multi-domain, stacked, overlapping, or degraded tasks:** Activate `engineering-router` (running `<skill-base-dir>/scripts/resolve_route.py` or consulting its `routing-matrix.json` directly from any workspace) and cross-check against live session availability.
- **Progressive disclosure:** Enforce capability-count caps of at most `3` skills per active phase and `6` total skills across a plan (cardinality heuristic); never preload entire skill families or duplicate third-party `SKILL.md` text.

## 3. Mandatory Sequencing Guardrails

- **Web Platform UI:** Consult `modern-web-guidance` first for HTML/CSS/client-side web UI work (using `parallel_parallel-search` fallback when `npx` is sandbox-blocked).
- **PostgreSQL / Supabase:** Consult `supabase-postgres-best-practices` before creating or altering Postgres schemas, migrations, indexes, RLS policies, or SQL queries.
- **Unfamiliar / Version-Sensitive Libraries:** Query `context7_context7` before writing code against unfamiliar or version-sensitive SDKs; fall back to `parallel_parallel-search` for live specs or advisories.
- **Figma MCP:** Load `figma-design-to-code` before `get_design_context`, `figma-use` before `use_figma`, and `figma-generate-diagram` before `generate_diagram`.
- **Completion Evidence:** Run `verification-before-completion` and real verification commands after the final edit before claiming any task passes.

## 4. Known Degradation & Cross-Platform Continuity Rules

- **Browser QA Fallback (`LIM-002`):** Route runtime browser inspection to Antigravity's built-in `browser` subagent while `chrome-devtools-plugin` lacks an active MCP server.
- **Motion Precedence (`CONF-002`):** Prefer specialized Emil Kowalski motion skills (`animate`, `choreograph`, `gestures`, `animation-performance`, `fix-layout-shift`) over generic motion guidance.
- **Windows Safety (`LIM-003`):** Invoke `python` (never `python3`, `bash`, or `jq`) in local scripts, and never trigger `/swarm` unless the user explicitly invoked `/swarm`.
- **Asynchronous Collaboration Boundary (`ADR-009`):** Never assume external agents can inspect uncommitted local work, and never claim direct real-time inter-agent communication; distinguish local uncommitted state from published repository state.
