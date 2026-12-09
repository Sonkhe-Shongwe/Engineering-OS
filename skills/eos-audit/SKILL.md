---
name: eos-audit
description: >-
  Run an independent read-only acceptance, verification-freshness, secret-hygiene,
  and handover-compliance audit against repository artifacts without modifying source files.
---

# `/eos-audit` — Independent Read-Only Audit

Provide objective acceptance and release-readiness verification separate from implementation roles (`acceptance-auditor` isolation).

## Procedure

1. Execute the strictly non-mutating repository auditor from `<skill-base-dir>`:

```powershell
python <skill-base-dir>/../../scripts/eos_handover.py audit --repo . --format markdown
```

2. When reviewing a PR or ChatGPT review packet, also inspect changes via `receiving-code-review`, `differential-review`, and `--packet <handover.json>`.
3. Reject `PASS` verdicts whenever `verificationFreshness` is `stale`/`unverified`, disclosure/secret checks fail, or required acceptance criteria lack empirical evidence. Only human sign-off or `acceptance-auditor` grants `accepted`.
