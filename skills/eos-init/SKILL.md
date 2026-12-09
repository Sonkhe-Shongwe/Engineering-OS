---
name: eos-init
description: >-
  Non-destructively initialize or migrate a repository's Engineering-OS v2.0.0
  universal continuation state while preserving existing governance, specs, and CI.
---

# `/eos-init` — Non-Destructive Continuity Initialization

Initialize or upgrade a repository's portable continuation manifest without overwriting pre-existing governance (`AGENTS.md`, `GEMINI.md`, `START_HERE.md`, CI workflows, or branch protections).

## Procedure

1. Run the Windows-native helper from `<skill-base-dir>` against the active target workspace (`--repo .`):

```powershell
python <skill-base-dir>/../../scripts/eos_continuity.py init --repo . --format markdown
```

2. If `CONTINUATION_STATE.json` already exists at `v1.0.0`, inspect it first and add `--migrate` to upgrade in place atomically without losing phases, artifacts, limitations, or verification records.
3. Verify zero shared state was written inside `<skill-base-dir>` or `~/.gemini/config/plugins/`.
4. Report preserved governance files, assigned `repositoryIdentity.id`, and `canonicalSha256`.
