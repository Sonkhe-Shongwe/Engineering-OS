# Skill Integration Strategy

Engineering-OS orchestrates **92 existing skills**, **3 active MCP servers**, and **Antigravity native primitives** without duplicating, copying, or modifying any third-party skill or plugin.

## 1. Non-Duplication Ownership Matrix

Each engineering domain has a canonical primary provider and explicit secondary/fallback paths:

| Engineering Domain | Primary Provider(s) | Supporting / Secondary Providers |
| :--- | :--- | :--- |
| **Meta-Process, Planning & TDD** | `superpowers` (`brainstorming`, `writing-plans`, `test-driven-development`, `systematic-debugging`, `verification-before-completion`) | Antigravity `enter_plan_mode`, `update_steps` |
| **Library & SDK Documentation** | `context7_context7` (`resolve-library-id`, `query-docs`) | `parallel_parallel-search` (`web_fetch` on official docs) |
| **Live Web & Product Research** | `parallel_parallel-search` (`web_search`, `web_fetch`) | Native `search_web` |
| **Web Platform Standards (HTML/CSS/DOM)** | `modern-web-guidance` | `web-design-guidelines`, `chrome-extensions` |
| **Visual Craft & Design Systems** | `impeccable` | `figma` (when design URL/tokens exist), `apple-design` |
| **UI Polish, Motion & Gestures** | Emil Kowalski suite (`emil-design-eng`, `animate`, `choreograph`, `gestures`, `fix-layout-shift`, `animation-performance`) | `break-ui`, `mobile-native`, `interrupt-ui`, `remove-animations` |
| **React / Next.js Architecture & Perf** | `vercel-composition-patterns`, `vercel-react-best-practices` | `ask-sonner` |
| **Database & PostgreSQL** | `supabase-postgres-best-practices` | `architecture-patterns` |
| **Backend, APIs, ML & CI/CD** | Wshobson suite (`architecture-patterns`, `api-design-principles`, `nodejs-backend-patterns`, `ml-pipeline-workflow`, `deployment-pipeline-design`, `github-actions-templates`) | `modern-python`, `modern-cpp`, `write-swift` |
| **Security, Compliance & Testing** | Trail of Bits suite (`differential-review`, `property-based-testing`, `supply-chain-risk-auditor`, `spec-to-code-compliance`, `rust-review`, `code-maturity-assessor`) | `superpowers:requesting-code-review` |
| **Browser Runtime Verification & A11y** | Native `browser` subagent (current default) | `chrome-devtools-plugin` skills (once MCP server configured) |
| **Skill Discovery** | `find-skills` + `search_marketplace` | Manual review before any install |

## 2. Composition & Conflict-Resolution Pipelines

When multiple skills match one request, Engineering-OS composes them in **strict phase order** rather than loading all skills simultaneously:

### A. Frontend / Web UI Feature Pipeline
1. **Plan & Spec:** `superpowers:brainstorming` -> `superpowers:writing-plans` (only for multi-step/creative work).
2. **Web Platform Primitives:** `modern-web-guidance` (or `figma-design-to-code` if starting from a Figma node).
3. **Design Direction & Craft:** `impeccable` (`init` / `shape` / `craft-floor.md` fallback).
4. **Framework Composition & Perf:** `vercel-composition-patterns` + `vercel-react-best-practices`.
5. **Interaction & Motion Polish:** `emil-design-eng` + specific motion skill (`animate`, `choreograph`, `gestures`, `fix-layout-shift`).
6. **Runtime Verification:** `browser` subagent (`Model: "flash"` default) + `impeccable:audit` / `break-ui`.

### B. Backend, API & Database Feature Pipeline
1. **Architecture & API Contract:** `architecture-patterns` + `api-design-principles`.
2. **Data Layer:** `supabase-postgres-best-practices` (mandatory before Postgres schema/migration/RLS edits).
3. **Implementation & Docs:** `context7_context7` for version-accurate SDKs + `nodejs-backend-patterns` / `modern-python` / `modern-cpp`.
4. **Verification & Security:** `superpowers:test-driven-development` + `property-based-testing` + `differential-review` + `superpowers:verification-before-completion`.

### C. Overlap Resolution Rules
- **UI Review (`impeccable:critique` vs `emil-design-eng` vs `web-design-guidelines`):** Use `impeccable` for holistic visual/UX craft, `emil-design-eng` for micro-interaction and polish details, and `web-design-guidelines` for baseline accessibility/interface checklist audits.
- **Animation (`impeccable:animate` vs `animate`/`choreograph`/`review-animations`):** Defer deep motion design, choreography, frame budgets, and interruptibility to the specialized Emil Kowalski skills (`animate`, `choreograph`, `animation-performance`, `interrupt-ui`).
- **Docs Lookup (`context7` vs `parallel`):** Always prefer `context7_context7` first for library/framework APIs; fall back to `parallel_parallel-search` for releases, advisories, or general web specs.

## 3. Context-Budget Discipline

- **Never** inline third-party `SKILL.md` contents into Engineering-OS files.
- **Load only active-phase skills:** Phase E1's router (`skills/engineering-router/SKILL.md`) will emit a concise ordered skill plan (typically `1`–`3` skills per active step) rather than pre-loading an entire domain family.
- **Preserve the `20,000`-token rules budget:** Keep Engineering-OS's own always-on rules compact so built-in and workspace rules never suffer silent truncation or pointer demotion.

## 4. Graceful Degradation & Fallback Rules

| Condition | Primary Path | Verified Fallback |
| :--- | :--- | :--- |
| `chrome-devtools` MCP absent (`LIM-002`) | `chrome-devtools-plugin` MCP tools | Native `browser` subagent (`invoke_subagent`, `Model: "flash"`) |
| Standard sandbox blocks `npx` (`LIM-005`) | `npx -y modern-web-guidance@latest` | `parallel_parallel-search` (`web_fetch` MDN/web.dev) or authorized unsandboxed lookup |
| Impeccable launcher blocked (`LIM-004`) | `impeccable.cmd context` | Documented "Launcher unavailable" mode: read `PRODUCT.md`, `DESIGN.md`, `reference/craft-floor.md` directly |
| `figma_figma` unauthenticated (`LIM-007`) | `figma_figma` MCP tools | Ask user to authenticate or fall back to local specs/screenshots |
| `agy` CLI absent (`LIM-001`) | `agy plugin validate --strict .` | `python scripts/validate_plugin.py` |

## 5. Immutability Boundary

Engineering-OS **must never** edit, patch, or delete files inside `~/.gemini/config/plugins/`, `~/.gemini/config/skills/`, or the global `Universal Software Engineering Constitution`. Workarounds for third-party Windows quirks (such as `superpowers`'s `bash` hook in `LIM-006`) live strictly inside Engineering-OS documentation and adapters.
