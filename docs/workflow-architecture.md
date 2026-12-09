# Engineering-OS Dynamic Workflow Architecture (`E3`)

Phase `E3` packages adaptive, schema-validated Antigravity `run_workflow` Python orchestration scripts under `workflows/*.py`, designed using empirical Windows runtime findings (`E3.1`) and strictly separating deterministic pre-flight guardrails from bounded agent execution.

## 1. Windows `run_workflow` Runtime Compatibility (`E3.1` Empirical Findings)

A live `run_workflow` execution (`e3_compat_probe.py`) verified the following runtime behavior on this Windows host:

1. **Bundled Python Runtime (`LIM-003` Resolved for `run_workflow`):** Antigravity's `run_workflow` executes scripts with its own bundled Python **3.13.18** binary (`<HOME>\AppData\Local\antigravity\python\...\python.exe`), bypassing the broken Windows Store `python3.exe` alias completely. Standalone terminal/repo scripts still enforce plain `python` (`3.12.3`) per `ADR-004`.
2. **Core Primitives Verified:** `phase()`, `log()`, `agent(..., schema=..., type_name="research", model="flash")`, `parallel()`, `pipeline()`, `trajectory()`, `WORKSPACES`, and JSON-schema `finish` tool serialization all work natively on Windows.
3. **Custom Plugin Agent Resolution:** When `engineering-os` is not globally installed (`globallyInstalled: false`), passing `type_name="acceptance-auditor"` fails with `WorkflowError: failed to resolve agent "acceptance-auditor": subagent "acceptance-auditor" not found or not allowed to be invoked`. Workflows therefore default to verified built-in `type_name="research"` (read-only) and `"self"` (build/verify) runtime agents with role-scoped instructions, while keeping global custom-agent resolution as a `LIM-008` check in `E7.2`.
4. **Git Worktree Isolation (`workspace="branch"`):** Verified operational on Windows (`workflow-research-*` worktree creation succeeds cleanly).
5. **Windows Sandbox Coroutine Constraint (`LIM-009`):** Offline unit tests running inside Standard Sandbox must **not** call Python's `asyncio.run()`, because `ProactorEventLoop._make_self_pipe()` calls `socket.socketpair()` and blocks on loopback `accept()`. Offline `test_e3_workflows.py` drives coroutines through a deterministic, socket-free `_run_coro()` stepper (`coro.send(None)` with step and wall-clock bounds).

## 2. Workflow Portfolio (`workflows/*.py`)

| Script | Package | Purpose & Adaptive Behaviour |
| :--- | :--- | :--- |
| [e3_compat_probe.py](../workflows/e3_compat_probe.py) | `E3.1` | Empirical probe verifying Windows `run_workflow` Python executable, structured `finish`, `parallel()`, `pipeline()`, `trajectory()`, custom `type_name` resolution, `workspace="branch"`, and error recovery. |
| [discover_and_architect.py](../workflows/discover_and_architect.py) | `E3.2` | Scans host governance (`AGENTS.md`, `GEMINI.md`, `START_HERE.md`, `CONTINUATION_STATE.json`), classifies complexity (`trivial`/`focused`/`standard`/`complex`), runs `resolve_route.py` (`timeout=15`), skips redundant research/requirements stages when `trivial` or `approved_requirements` / `skip_research` apply, and emits non-overlapping `workItems`. |
| [parallel_build_verify.py](../workflows/parallel_build_verify.py) | `E3.3` | Validates acyclic DAG dependencies and disjoint `ownedPaths` before spawning workers, partitions items into topological waves (`eos/w<wave>/<id>` branch ownership on `workspace="branch"`), caps `max_parallel <= 6` and `max_retries <= 3`, and aborts retries early if a duplicate `rootCauseSignature` repeats. |
| [acceptance_audit.py](../workflows/acceptance_audit.py) | `E3.4` | Runs deterministic offline scanning (local-path leaks, credential/secret tokens, weakened test assertions, missing targets) before independent read-only audit agents (`type_name="research"`, `workspace="inherit"`), and programmatically forces `verdict="FAIL"` whenever `Critical`/`High` deterministic findings exist. |

## 3. Shared Output Contract, Hardening & Timeout Boundaries

- **Portable Output Separation (`1.1.0`):** All delivery workflows (`E3.2`–`E3.4`) conform to [workflow-output.schema.json](../schemas/workflow-output.schema.json) (`schemaVersion: "1.1.0"`), emitting portable `repositoryIdentity` and repo-relative POSIX evidence while isolating host-local hints inside `localRuntimeMetadata` (`localOnly: true`, `publicationSafe: false`).
- **Dependency-Success & Containment Gates (`E3.3`):** Failed prerequisite items deterministically block downstream dependent work (`blocked_by_dependency`). Every `ownedPaths` entry is canonicalized via `resolve_contained_path()` (`os.path.realpath`), rejecting `..` traversal, absolute/UNC paths, and symlink/junction escapes outside the target workspace.
- **Corroborated Status Boundary:** Agent-reported passes without local command corroboration cap at `status: "tested"` (`verificationTier: "agent_reported_uncorroborated"`); `status: "verified"` requires passing local `subprocess.run(..., timeout=...)` corroboration (`corroborate_locally: true`).
- **Cooperative Deadlines vs. Hard OS Timeouts (`LIM-010`):** Local `subprocess.run()` calls (and `E4` `hooks.json` commands) enforce hard OS wall-clock timeouts. Because Antigravity's `run_workflow` `agent()` primitive does not expose a native per-call timeout parameter, workflows enforce **cooperative** `deadline_sec` checks before each stage/wave/retry (halting remaining work cleanly if exceeded), while offline tests enforce step/wall-clock bounds via `_run_coro`. Per `ADR-014`, workflows are strictly self-contained (zero local module imports; stdlib only) and never persist target-repository state into the shared `engineering-os` plugin folder.
