# PR & Independent Acceptance Audit Checklist

Use alongside `/eos-audit` and `receiving-code-review` before merging or tagging a release checkpoint.

- [ ] **Branch & Ownership:** PR originates from its declared `branchOwnership.activeBranch` with changes confined to `ownedPaths`.
- [ ] **Fresh Verification (`sourceTreeSha256`):** `python scripts/eos_continuity.py verify-integrity --repo .` returns `verificationFreshness: "fresh"` on the exact PR `headSha`.
- [ ] **Independent Read-Only Audit:** `python scripts/eos_handover.py audit --repo .` returns `verdict: "PASS"` (zero Critical/High findings, zero stale claims).
- [ ] **Disclosure & Trust Boundary:** Zero secrets, credentials, local user paths (`<HOME>`), recovery logs, or unvalidated untrusted inputs committed.
- [ ] **Governance & Handover Linkage:** Established repo `AGENTS.md`/CI checks preserved cleanly; any reconciled `handoverId` links to `linkedResolutionCommitSha`.
