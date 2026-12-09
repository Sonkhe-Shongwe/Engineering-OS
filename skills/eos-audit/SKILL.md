---
name: eos-audit
description: >-
  Run an independent read-only acceptance, verification-freshness, secret-hygiene,
  and handover-compliance audit against repository artifacts without modifying source files.
---

# `/eos-audit` — Independent Read-Only Audit

Provide objective multi-dimensional audit verification (`sourceVerification`, `publicationReadiness`, `ledgerAndMetadataIntegrity`, `independentAcceptance`) separate from implementation roles (`acceptance-auditor` isolation).

## Procedure

1. Execute the strictly non-mutating repository auditor from `<skill-base-dir>` (add `--verify-remote` outside sandbox to probe live `origin` sync):

```powershell
python <skill-base-dir>/../../scripts/eos_handover.py audit --repo . --verify-remote --format markdown
```

2. When reviewing a PR or ChatGPT handover packet, also inspect changes via `receiving-code-review`, `differential-review`, and `--packet <handover.json>`.
3. `PASS` requires fresh passing verification, live-verified remote sync, signed ledger integrity, zero open handovers, zero unexecuted checks, and zero disclosure findings (`verdictScope: automated_pre_acceptance_checks_only`). Only human sign-off grants `accepted`.
