# Engineering-OS GitHub & ChatGPT Collaboration Protocol (`E5`)

Engineering-OS orchestrates asynchronous, repository-reconciled collaboration between **Antigravity**, **GitHub**, and **ChatGPT** (or other compatible engineering agents) at **zero additional expenditure** and without claiming direct synchronous agent-to-agent messaging.

## 1. Authoritative Eight-Step Collaboration Cycle

1. **Authorized Implementation (`Antigravity`):** Implement scoped work inside a branch owning disjoint paths (`branchOwnership` in `CONTINUATION_STATE.json` + [hooks.json](../hooks.json) guards).
2. **Verify & Publish Checkpoint (`Antigravity`):** Run verification gates (`eos-checkpoint`), confirm clean disclosure checks, export an outbound handover packet ([handover-packet.schema.json](../schemas/handover-packet.schema.json)) via [eos_handover.py](../scripts/eos_handover.py) `export`, and push the authorized commit/tag to GitHub (`remoteSyncSource: "live_remote_verified"`).
3. **Retrieve Exact Published Revision (`ChatGPT`):** Inspect the committed/pushed GitHub commit SHA and `.eos/handovers/<id>.json` + [CONTINUATION_STATE.json](../CONTINUATION_STATE.json) — never assuming access to uncommitted local files.
4. **Independent Source-Level Auditing (`ChatGPT`):** Evaluate code, diffs, schemas, tests, and limitations directly against acceptance criteria without self-grading bias.
5. **Record Structured Findings (`ChatGPT`):** Emit a conformant inbound handover packet (`auditFindings`, `requiredRemediation`, `nextAction`, SHA-256 `integrity`) anchored to the audited `headSha`.
6. **Retrieve, Validate & Reconcile (`Antigravity`):** Run `/eos-handover` (`eos_handover.py ingest`) treating external input as **untrusted data**, checking schema, integrity hash, secret/local-path/injection markers, non-escalation, repo identity, commit staleness, and duplicate ledger idempotency.
7. **Implement Authorized Remediation (`Antigravity`):** Apply fixes for confirmed deficiencies, add regression tests, and run fresh verification.
8. **Publish Linked Resolution (`Antigravity`):** Record verified checkpoint, update acknowledgement via `eos_handover.py acknowledge --status resolved --resolution-commit <sha>`, run `/eos-audit` (`eos_handover.py audit`), and publish to GitHub.

## 2. Public & Private Repository Compatibility

- **Per-Repository Governance & Visibility:** Client repositories preserve their own independent `visibility` (`public`, `private`, or `"unknown"` until confirmed), credentials (never persisted inside URLs or plugin directories), CI pipelines (`github-actions-templates`), and established `AGENTS.md`/`GEMINI.md`.
- **Stateless Plugin Root:** Shared `engineering-os` never stores per-client ledgers (`.eos/handover-ledger.json` lives strictly inside each target repository).

## 3. PR Review & Independent Auditing Integration

- Integrate `receiving-code-review` and [pr-audit-checklist.md](templates/pr-audit-checklist.md) for external PR feedback; use [handover-summary.md](templates/handover-summary.md) for concise milestone reviews without manual copy-paste of long transcripts.
- Maintain strict separation between implementation roles (`software-implementer`, `ui-design-engineer`) and read-only auditing (`eos-audit` / `acceptance-auditor`).
