# Engineering-OS Specialist Agent Architecture (`E2.1`)

Engineering-OS Phase `E2` defines **7 role-scoped custom subagents** under `agents/<name>.md` (obeying Antigravity's one-level scan depth and [agent-frontmatter.schema.json](../schemas/agent-frontmatter.schema.json)).

## 1. Design Principles

1. **Least-Privilege Tool Allowlists:** Every custom agent declares an explicit `tools` list drawn strictly from verified Antigravity built-in tool names (`read_file`, `write_file`, `edit_file`, `run_command`, `search_web`, `call_mcp_tool`, `send_message`, `list_plugin_accounts`, `list_resources`, `read_resource`), preventing Antigravity's documented unmapped-tool hang bug.
2. **Hard Separation of Implementation and Acceptance Auditing:** Only `software-implementer` and `ui-design-engineer` carry file-editing tools (`write_file`, `edit_file`). The `acceptance-auditor` has **zero** file-editing, shell, or MCP mutation tools (`tools: [read_file, send_message]`, `commandExecutionPolicy: off`) and can never grade its own edits.
3. **Router-First Skill Integration:** All specialist agents attach `skills/engineering-router` (`routing-matrix.json`) instead of duplicating third-party skill content. Read-only agents with `commandExecutionPolicy: off` inspect `routing-matrix.json` directly via `read_file` rather than running `resolve_route.py`. All 7 agents currently set `inheritCustomizations: true` so host repository rules and global skill definitions remain visible; future optimization (`E7.1`) may tighten `inheritCustomizations` per role to reduce subagent context overhead.
4. **Native Subagent Non-Duplication:** Built-in `browser`, `research`, `self`, and `image-generator` subagents remain primary for generic browser interaction (`LIM-002` fallback), simple read-only exploration, or image generation.
5. **Cross-Platform Continuity & Future-Phase Readiness:** Agent outputs cite committed/verifiable repository evidence (`E3` workflow `finish` compatibility), preserve host repository governance (`CONF-008`), never assume uncommitted local work is published (`ADR-009`), and never claim real-time inter-agent communication across platforms.

## 2. Specialist Subagent Roster (`7` Agents)

| Agent (`agents/<name>.md`) | Package | Model | Exec Policy | Write/Shell Scope | Primary Routed Capabilities |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `product-researcher` | `E2.2` | `flash` | `off` | Read-only (`read_file`, `search_web`, `call_mcp_tool`, `send_message`) | `context7_context7`, `parallel_parallel-search` |
| `requirements-engineer` | `E2.2` | `pro` | `off` | Read-only (`read_file`, `send_message`) | `brainstorming`, `writing-plans`, `spec-to-code-compliance` |
| `system-architect` | `E2.2` | `pro` | `off` | Read-only (`read_file`, `call_mcp_tool`, `send_message`) | `architecture-patterns`, `api-design-principles`, `supabase-postgres-best-practices`, `figma-generate-diagram` |
| `software-implementer` | `E2.3` | `inherit` | `sandbox` | Read/Write/Sandbox (`read_file`, `write_file`, `edit_file`, `run_command`, `call_mcp_tool`, `send_message`) | `test-driven-development`, `systematic-debugging`, `nodejs-backend-patterns`, `modern-python`, `modern-cpp`, `write-swift`, `ml-pipeline-workflow`, `supabase-postgres-best-practices`, `context7_context7`, `verification-before-completion` |
| `ui-design-engineer` | `E2.3` | `inherit` | `sandbox` | Read/Write/Sandbox (`read_file`, `write_file`, `edit_file`, `run_command`, `call_mcp_tool`, `send_message`) | `modern-web-guidance`, `impeccable`, `emil-design-eng`, `animate`, `choreograph`, `gestures`, `fix-layout-shift`, `mobile-native`, `animate-expo`, `vercel-composition-patterns`, `vercel-react-best-practices`, `figma-design-to-code`, `parallel_parallel-search` |
| `security-integration-reviewer` | `E2.3` | `pro` | `sandbox` | Read + Sandbox Verification (`read_file`, `run_command`, `call_mcp_tool`, `send_message`; **no** `write_file`/`edit_file`) | `differential-review`, `supply-chain-risk-auditor`, `rust-review`, `code-maturity-assessor`, `spec-to-code-compliance`, `property-based-testing`, `verification-before-completion` |
| `acceptance-auditor` | `E2.4` | `pro` | `off` | Strictly Read-Only (`read_file`, `send_message`; `inheritMcp: false`) | `engineering-router` (`routing-matrix.json` direct inspection) |

## 3. Lifecycle Flow & Future Phase Compatibility Gates (`E3`–`E5`, `E7`)

- **Phase `E2` (Current):** Parent orchestrator delegates scoped work via `invoke_subagent` (or bounded `define_subagent` verification in local workspace mode). Note that `define_subagent` enforces coarse boolean flags (`EnableWriteTools`, `EnableMCPTools`, `EnableSubagentTools`) rather than `agents/*.md` per-tool allowlists, which are enforced by Antigravity's plugin loader once installed.
- **Phase `E3` (`run_workflow` Compatibility Gate in `E3.1`):** Dynamic workflow scripts intend to target these agent `name`s as `type_name` (`workspace="branch"` for implementers, `workspace="inherit"` for reviewers/auditors). Because `run_workflow` docs note that workflow agents run as main agents returning a `finish` tool call, `E3.1` **must** verify whether `run_workflow` accepts `mainAgent: false` agents and automatically injects `finish` alongside explicit `tools:` allowlists.
- **Phases `E4`–`E5` & `E7.2` Portability:** Implementers must never promote deliverables to `accepted`; only `acceptance-auditor` or the human owner issues acceptance verdicts based on verifiable repository evidence. Additionally, `E7.2` must verify how global plugin installation resolves `skills: [skills/engineering-router]` across unrelated target workspaces.
