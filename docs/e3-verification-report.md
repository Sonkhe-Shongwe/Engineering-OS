# Phase E3 Verification Report (`Dynamic Engineering Workflows`)

- **Date:** `2026-12-09`
- **Phase Status:** `verified` locally (awaiting human acceptance)
- **Scope:** Packages `E3.1`, `E3.2`, `E3.3`, `E3.4`, plus independent `E2` audit reconciliation ([e2-audit-reconciliation.md](e2-audit-reconciliation.md)) and `ADR-014`–`ADR-015`.

## 1. Live `run_workflow` Runtime Execution Evidence (`E3.1`–`E3.4`)

All four workflow packages were executed live through Antigravity's `run_workflow` tool on Windows (local workstation paths redacted as `<HOME>` for public-disclosure safety):

| Run / Package | Workflow Script | Observed Duration & Outcome | Empirically Verified Behaviour |
| :--- | :--- | :--- | :--- |
| **`E3.1` Probe** (`task-541`) | [e3_compat_probe.py](../workflows/e3_compat_probe.py) | `58s` — **Completed (`OK`)** | Executed via Antigravity bundled Python `3.13.18` (`<HOME>\AppData\Local\antigravity\python\...\python.exe`), bypassing the broken Windows Store `python3` alias (`LIM-003`). Verified structured `finish` JSON schema return, `parallel()`, `pipeline()`, `trajectory(last=3)`, `workspace="branch"` worktree isolation (`pluginReadable: true`), error recovery (`errorRecoveryOk: true`), and recorded `WorkflowError: failed to resolve agent "acceptance-auditor": subagent "acceptance-auditor" not found or not allowed to be invoked` when referencing un-installed workspace plugin agents. |
| **`E3.2` Pipeline** (`task-590`) | [discover_and_architect.py](../workflows/discover_and_architect.py) | `2m17s` — **`verified`** | Detected governance (`AGENTS.md`, `START_HERE.md`, `CONTINUATION_STATE.json`), routed capabilities dynamically via `resolve_route.py`, skipped `product-research` (`skip_research: true`), executed `requirements` and `architecture`, and returned non-overlapping `workItems` (`WI-01`–`WI-04`) conforming to `schemas/workflow-output.schema.json`. |
| **`E3.3` Parallel + Guard** (`task-591`) | [parallel_build_verify.py](../workflows/parallel_build_verify.py) | `2m17s` — **Parallel `workspace="branch"` + Loop Guard Verified (`blocked`)** | Executed `check-manifest` (`eos/w1/check-manifest`) and `check-rules` (`eos/w1/check-rules`) concurrently in isolated `workspace="branch"` worktrees. `check-manifest` verified `plugin.json` (`9/9`); `check-rules` detected the then-pre-update `validate_plugin.py` E2 phase-boundary exit (`validate_plugin_premature_workflows_in_e2`), retried once, observed the identical `rootCauseSignature`, and triggered deterministic anti-speculative-fix loop halting (`haltedReason: "duplicate_root_cause:..."`, `attempts: 2`, `retriesUsed: 1`). |
| **`E3.4` Clean Audit** (`task-592`) | [acceptance_audit.py](../workflows/acceptance_audit.py) | `59s` — **`PASS`** | Scanned `plugin.json` and `AGENTS.md` deterministically (`0` findings), executed parallel read-only `security-hygiene` and `acceptance-evidence` agents (`type_name="research"`), verified zero secrets/leaks and manifest/rule compliance (`verdict: "PASS"`), and honestly noted `LIM-001` (`agy` absent) and pre-E3 validator state. |
| **`E3.4` Planted Regression** (`task-593`) | [acceptance_audit.py](../workflows/acceptance_audit.py) | `16s` — **`FAIL` (Caught All 3 Regressions)** | Scanned isolated external scratch fixture (`<SCRATCH>\e34_regression_fixture`) containing a machine-local path, an `sk-` secret token fixture, and `self.assertTrue(True)`. Deterministic pre-scan caught all `3` findings (`local_path_or_recovery_leak`, `credential_secret_leak`, `weakened_test_assertion`) and both read-only audit agents returned `verdict: "FAIL"`. |

## 2. Windows Sandbox Offline Test Root-Cause Diagnostic (`LIM-009`)

- **Incident:** Initial execution of `tests/test_e3_workflows.py` stalled inside Windows Standard Sandbox (`task-558` cancelled after capturing `faulthandler.dump_traceback_later(3, exit=True)` stack trace).
- **Root Cause:** Python `3.12` on Windows implements `asyncio.run()` using `ProactorEventLoop.__init__()` -> `_make_self_pipe()` -> `socket.socketpair()`, which binds and `accept()`s a loopback TCP socket (`127.0.0.1`) blocked inside network-isolated Standard Sandbox.
- **Corrective Fix:** Removed `asyncio` completely from `tests/test_e3_workflows.py`, implemented a socket-free bounded pure-Python coroutine stepper (`_run_coro`, enforcing `max_steps` and wall-clock bounds), added `timeout=15` to `resolve_route.py` subprocess calls in `workflows/discover_and_architect.py`, and added regression test `test_offline_harness_is_socket_free_and_enforces_bounds`.

## 3. Automated Validation & Regression Results

- **`python scripts/validate_plugin.py`:** Enforces manifest v1, routing matrix `99`-capability DAG, all `4` agent permission tiers + portable bodies, `workflow-output.schema.json`, top-level `await` compilation + stdlib-only self-containment across all `4` `workflows/*.py` scripts, zero local-path/secret leaks, and Windows hygiene.
- **`python -m unittest discover -s tests -v`:** Executes `38` tests total (`25` E1 routing + audit regression tests, `7` E2 agent schema/tier/portability tests, `6` E3 workflow compile/adaptive/branch-ownership/anti-loop/regression/socket-free tests).

## 4. Demonstrated vs. Deferred Boundaries

- **Verified Live:** `run_workflow` on Windows (`3.13.18`), `parallel()`, `pipeline()`, `trajectory()`, `workspace="branch"` worktree isolation, JSON `finish` outputs, adaptive stage skipping, duplicate-root-cause loop termination, and live regression detection.
- **Not Executed Live / Deferred:**
  - Resolving `agents/*.md` custom `type_name` inside `run_workflow` when globally installed (`LIM-008`, deferred to `E7.2`).
  - Live `run_workflow` write-mode editing + merge-back across multi-wave branches on a target client codebase (`E6` practical validation).
  - `agy plugin validate --strict .` (`LIM-001`, `agy` not on `PATH`).
