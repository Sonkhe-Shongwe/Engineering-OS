---
name: eos-continue
description: >-
  Reconcile local Git state, integrity hashes, stale verification status, branch ownership,
  and interrupted operations to resume work deterministically without chat history.
---

# `/eos-continue` — Cross-Environment Session Continuation

Reconstruct authoritative project state from repository artifacts across fresh conversations, models, or workstations.

## Procedure

1. Run repository reconciliation from `<skill-base-dir>` (pass `--expected-repo-id <id>` when guarding multi-project boundaries):

```powershell
python <skill-base-dir>/../../scripts/eos_continuity.py continue --repo . --format markdown
```

2. Read the referenced `historicalContextRefs` (`START_HERE.md`, `AGENTS.md`, ADRs, acceptance criteria) only after `integrityValid` passes.
3. If `verificationFreshness` is `stale`, treat prior test claims as expired and schedule fresh verification before promoting status.
4. If `interruptedOperation` is non-null, resume from `lastSafeStep` and work through `pendingSteps`; never assume uncommitted local edits are published to GitHub (`ADR-009`).
