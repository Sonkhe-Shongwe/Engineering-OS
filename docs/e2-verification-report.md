# Phase E2 Verification Report (`Specialist Engineering Agents`)

- **Date:** `2026-12-09`
- **Phase Status:** `verified` (awaiting human acceptance)
- **Scope:** Packages `E2.1`, `E2.2`, `E2.3`, `E2.4`

## 1. Static Configuration & Schema Verification

- **Automated Validator (`python scripts/validate_plugin.py`):** Verifies [agent-frontmatter.schema.json](../schemas/agent-frontmatter.schema.json), one-level `agents/` scan depth, exact `name == file stem`, verified Antigravity built-in `tools` allowlists, valid `skills/engineering-router` paths, read-only role isolation, strict `acceptance-auditor` independence (`tools: [read_file, send_message]`, `commandExecutionPolicy: off`, `inheritMcp: false`), DAG prerequisite checks, and zero leaked local paths/recovery references.
- **Automated Unit Tests (`python -m unittest discover -s tests -v`):**
  - `tests/test_e2_agents.py` (`5` tests): exact 7-agent roster, schema & tool allowlist validation, strict separation of write-capable implementers (`software-implementer`, `ui-design-engineer`) vs read-only roles, `acceptance-auditor` hard isolation, and zero dangling capability/provider references.
  - `tests/test_e1_routing.py` (`24` tests): `100%` 99-capability ecosystem coverage, CLI output, `16` routing scenarios, and `5` regression tests from [e1-audit-reconciliation.md](e1-audit-reconciliation.md).

## 2. Demonstrated Bounded Live Subagent Execution (`E2.4`)

Two bounded read-only subagent runs were executed live using `define_subagent` (`EnableWriteTools: false`, `EnableMCPTools: false`, `EnableSubagentTools: false`) and `invoke_subagent` (`Model: "flash"`):

1. **`eos-acceptance-auditor` (using `agents/acceptance-auditor.md` system prompt):**
   - Audited `docs/e1-audit-reconciliation.md`, `agents/acceptance-auditor.md`, `agents/software-implementer.md`, and `tests/test_e2_agents.py`.
   - Returned structured **`PASS`** verdict with exact file/line evidence confirming strict read-only separation and zero local path/secret leaks.
   - Surfaced minor non-blocking finding `AUD-E2-OBS-01` (underscore-delimited MCP IDs like `context7_context7` skipped by hyphen prefix filter in `test_e2_agents.py`). **Fixed** in `tests/test_e2_agents.py`.
2. **`eos-system-architect` (using `agents/system-architect.md` system prompt):**
   - Reviewed `docs/agent-architecture.md`, `schemas/agent-frontmatter.schema.json`, and `agents/*.md` against `ADR-001`–`ADR-012` and `E3`/`E4`/`E5` continuity contracts.
   - Confirmed clean one-level `agents/` structure and role separation, and surfaced concrete parity/portability gaps:
     - Added Windows `python`/PowerShell 5.1, `workspace="branch"` ownership, and `ADR-009` boundaries to `agents/ui-design-engineer.md` and `agents/security-integration-reviewer.md`.
     - Added untrusted-external-input hygiene to `agents/product-researcher.md` and zero-command `routing-matrix.json` `read_file` notes across all `commandExecutionPolicy: off` agents.
     - Synchronized `docs/agent-architecture.md` roster table and documented `inheritCustomizations: true` tradeoff and `E3.1` `run_workflow` compatibility gate (`mainAgent: false` + `finish` tool injection).
     - Upgraded `parse_agent_frontmatter` in `scripts/validate_plugin.py` to support folded scalars and inline YAML lists.

## 3. Per-Agent Verification Matrix & Runtime Distinction (`AUD-E2-03`)

Not all `7` plugin agents have been operationally verified at runtime. The table below preserves the strict distinction between static schema validation, bounded `define_subagent` prompt tests (`2` personas only), and installed plugin `agents/*.md` loader execution (`0/7` executed so far; deferred per `LIM-008` / `ADR-008`):

| Agent (`agents/<name>.md`) | Permission Tier | Static Schema & Tool Allowlist Verified | Bounded `define_subagent` Prompt Test | Installed Plugin Loader Execution (`agents/*.md`) |
| :--- | :--- | :--- | :--- | :--- |
| `product-researcher` | Tier 2 (No-Edit/No-Shell + MCP) | Yes (`validate_plugin.py`, `test_e2_agents.py`) | Not Executed | Not Executed (`LIM-008`) |
| `requirements-engineer` | Tier 1 (Technically Read-Only) | Yes (`validate_plugin.py`, `test_e2_agents.py`) | Not Executed | Not Executed (`LIM-008`) |
| `system-architect` | Tier 2 (No-Edit/No-Shell + MCP) | Yes (`validate_plugin.py`, `test_e2_agents.py`) | Executed (`eos-system-architect` via `define_subagent`, `Model: flash`) | Not Executed (`LIM-008`) |
| `software-implementer` | Tier 4 (Sandboxed Implementer) | Yes (`validate_plugin.py`, `test_e2_agents.py`) | Not Executed | Not Executed (`LIM-008`) |
| `ui-design-engineer` | Tier 4 (Sandboxed Implementer) | Yes (`validate_plugin.py`, `test_e2_agents.py`) | Not Executed | Not Executed (`LIM-008`) |
| `security-integration-reviewer` | Tier 3 (Behaviourally Non-Editing Sandboxed Reviewer) | Yes (`validate_plugin.py`, `test_e2_agents.py`) | Not Executed | Not Executed (`LIM-008`) |
| `acceptance-auditor` | Tier 1 (Technically Read-Only) | Yes (`validate_plugin.py`, `test_e2_agents.py`) | Executed (`eos-acceptance-auditor` via `define_subagent`, `Model: flash`) | Not Executed (`LIM-008`) |

- **Demonstrated Live Execution Scope:** Prompt execution, coarse read-only flag isolation (`EnableWriteTools: false`), structured output, and zero-hang termination were demonstrated for **`2`** `define_subagent` runs (`eos-acceptance-auditor`, `eos-system-architect`). `define_subagent` enforces coarse booleans rather than `agents/*.md` per-tool allowlists or plugin `skills:` path mounting, which remain Antigravity plugin-loader responsibilities once installed.
- **Not Yet Executed (Deferred):** Live global plugin auto-discovery of all `7` `agents/*.md` definitions from `~/.gemini/config/plugins/` (`LIM-008`, deferred per `ADR-008`) and `agy plugin validate --strict .` (`LIM-001`). See [e2-audit-reconciliation.md](e2-audit-reconciliation.md) for full reconciliation of `AUD-E2-01`–`AUD-E2-04`.
