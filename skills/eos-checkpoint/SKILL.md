---
name: eos-checkpoint
description: >-
  Record an atomic, concurrency-checked, evidence-tied checkpoint in CONTINUATION_STATE.json
  with branch-ownership and sourceRevision freshness enforcement.
---

# `/eos-checkpoint` — Interruption-Safe Checkpoint

Persist an atomic checkpoint anchored to current source bytes, Git metadata, and real verification results.

## Procedure

1. Pass `--expected-integrity <sha256>` (from prior `status`/`continue` output) to prevent concurrent overwrites, and `--owner` / `--owned-path` when recording an active branch lease.
2. When promoting to `verified`, include `--verify-cmd "<windows-safe python command>"`; never self-award `accepted` status or run `python3`/`bash`/`jq`.

```powershell
python <skill-base-dir>/../../scripts/eos_continuity.py checkpoint --repo . --summary "<concise summary>" --verify-cmd "python scripts/validate_plugin.py" --promote-status verified --format markdown
```

3. For local Git staging/commit or remote GitHub publication (`git push`, `git remote add`), respect explicit approval boundaries and never run force-pushes or history rewrites.
