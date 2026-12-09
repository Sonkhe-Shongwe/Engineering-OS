# Engineering-OS Universal Continuation Protocol (`v2.0.0`)

The Universal Continuation Protocol makes any repository self-describing and deterministically recoverable across Antigravity conversations, AI models, workstations, and ChatGPT via GitHub — with zero reliance on private conversation transcripts and zero shared project state inside the `engineering-os` plugin folder.

## 1. Protocol Contract ([continuation-state.schema.json](../schemas/continuation-state.schema.json))

| Field Group | Purpose |
| :--- | :--- |
| `schemaVersion`, `frameworkVersion`, `minCompatibleFrameworkVersion` | Explicit protocol & shared-plugin semver compatibility checks (`ADR-014`). |
| `repositoryIdentity` | Canonical repo `id`, `displayName`, `remoteUrl`, `defaultBranch`, and `visibility`; prevents cross-project state mixups. |
| `currentPhase`, `activePackage`, `authorization` | Exact active phase/package, authorized phases, next gated package, and explicit approval boundaries. |
| `requirementsAndAcceptance`, `architectureAndDecisions` | Direct repo-relative pointers to specs, acceptance criteria, architecture docs, and ADRs (`historicalContextRefs` adds full context map). |
| `phases`, `artifacts` | Complete ordered record of completed, verified, accepted, and pending deliverables. |
| `verification` + `sourceRevision` | Last validator run tied via `sourceTreeSha256` (SHA-256 of canonical workspace source files excluding `CONTINUATION_STATE.json`), `headSha`, `treeHash`, and `workingTreeClean`. |
| `knownLimitations`, `blockers` | Honest, non-inflated record of environment limitations, unexecuted checks, and active blockers. |
| `interruptedOperation` | Explicit recovery checkpoint (`operationId`, `lastSafeStep`, `pendingSteps`, `resumeHint`) when a task is interrupted mid-flight. |
| `branchOwnership` | Active Git branch lease, `ownerAgent`, `ownedPaths`, and `concurrentModificationGuard` enforced by `hooks.json`. |
| `checkpoints` (`local` vs. `published`) | Strictly separates uncommitted/unpushed local Git state from published remote SHAs/tags; never assumes local work is published (`ADR-009`). |
| `existingGovernance` | Records preserved host `AGENTS.md`, `GEMINI.md`, `START_HERE.md`, CI workflows, and any `v1.0.0 -> v2.0.0` migration lineage. |
| `integrity` | Deterministic `sha256` digest (`canonicalSha256`) over sorted compact JSON of the entire state object excluding `integrity`. |

## 2. Stale-Evidence & Self-Referential Checkpoint Invariants

To prevent stale verification claims from sticking to modified code *and* allow clean checkpoint commits without circular SHA-256 invalidation:

1. `scripts/eos_continuity.py` computes `sourceTreeSha256` deterministically over every non-ignored workspace file **excluding** `CONTINUATION_STATE.json` (and `.git/`).
2. Whenever source files, docs, tests, or scripts change after the last verification run, `sourceTreeSha256` changes immediately, flipping `verificationFreshness` to **`stale`** in `status`/`continue` and blocking `verified` status reuse until verification is re-run.
3. Committing or cloning `CONTINUATION_STATE.json` preserves `sourceTreeSha256` bit-for-bit across machines and ChatGPT inspections, while `verify-integrity` confirms `integrity.canonicalSha256` matches the payload exactly.

## 3. Multi-Project Isolation & Existing-Repo Adoption

- **Stale Evidence & Promotion Governance:** Modifying source bytes leaves `verificationFreshness: "stale"`; metadata checkpoints without `--verify-cmd` never overwrite `verification.sourceRevision`, and `verified` promotion requires an authorized phase, approved/non-trivial test command, `pre_hash == post_hash` stability, and acceptance criteria linkage (`AUD-E4-01`, `AUD-E4-07`).
- **Stateless Plugin Directory & Credential Hygiene:** `eos_continuity.py` refuses writes inside `PLUGIN_ROOT`, strips embedded credentials from remote URLs via `sanitize_remote_url()`, normalizes SSH/HTTPS origin comparisons, and classifies unverified remote visibility as `"unknown"` (`AUD-E4-04`).
- **Cached Tracking Ref vs. Live Remote:** `inspect_git_state` distinguishes offline `cached_tracking_ref` (`in_sync_cached`, `ahead`, `behind`, `diverged`, `missing_tracking_ref`) from confirmed `live_remote_verified` (`synchronized: true` only when live-confirmed).
- **Non-Destructive Overlay (`init` / `init --migrate`):** Preserves host `AGENTS.md`, `GEMINI.md`, `START_HERE.md`, and CI workflows intact, creates `START_HERE.md` only when absent, and upgrades `v1.0.0` state only when `--migrate` is explicitly specified.
- **Cross-Process Lock & Atomic Persistence:** State mutations run under an exclusive cross-process temp lock (`_repo_state_lock` via `O_CREAT | O_EXCL`) paired with `fsync` + `os.replace()` and `--expected-integrity` CAS checks (`AUD-E4-02`).
- **Hook Trust & Enforcement Boundary (`AUD-E4-05`, `AUD-E4-06`):** Lifecycle hooks verify SHA-256 integrity and repo identity before injecting sanitized tokens (never interpolating free-form repo text), and serve strictly as defense-in-depth alongside OS sandbox boundaries, `sourceTreeSha256`, and Git status.

## 4. Provider-Neutral GitHub & ChatGPT Consumption (`E5` Readiness)

All fields in `CONTINUATION_STATE.json` (`v2.0.0`) use plain UTF-8 JSON with portable repo-relative paths and zero local workstation usernames or conversation URIs, enabling ChatGPT and other tools inspecting published GitHub commits in `E5` to recover full project context asynchronously. Bidirectional handover packets (`/eos-handover`) and independent audit commands (`/eos-audit`) remain planned (`not_started`) until Phase `E5`.
