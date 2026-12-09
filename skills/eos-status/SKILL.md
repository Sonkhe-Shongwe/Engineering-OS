---
name: eos-status
description: >-
  Report verified, machine-readable repository phase, integrity, verification freshness,
  branch ownership, blockers, and local-vs-published checkpoint status.
---

# `/eos-status` — Deterministic Project Status

Report factual project status without inflating unverified or stale evidence.

## Procedure

1. Execute the read-only reconciler from `<skill-base-dir>`:

```powershell
python <skill-base-dir>/../../scripts/eos_continuity.py status --repo . --format markdown
```

2. Summarize cleanly: `repositoryIdentity`, `currentPhase`, `activePackage`, `integrityValid`, `verificationFreshness` (`fresh` vs `stale` vs `unverified`), `localVsPublished` (clearly distinguishing uncommitted dirty state from pushed GitHub state), `branchOwnership`, `interruptedOperation`, and `nextAuthorizedAction`.
