"""Offline execution, adaptive intelligence, and regression tests for Phase E3 workflows."""

from __future__ import annotations

import ast
import json
import sys
import tempfile
import time
import types
import unittest
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
WORKFLOW_DIR = ROOT / "workflows"
EXPECTED_WORKFLOWS = (
    "e3_compat_probe.py",
    "discover_and_architect.py",
    "parallel_build_verify.py",
    "acceptance_audit.py",
)


def _run_coro(coro: Any, *, max_steps: int = 10_000, timeout_sec: float = 5.0) -> Any:
    """Drive a socket-free coroutine to completion with bounded step and wall-clock limits."""
    deadline = time.monotonic() + timeout_sec
    steps = 0
    while True:
        if time.monotonic() > deadline:
            raise TimeoutError(f"Offline coroutine exceeded {timeout_sec}s wall-clock limit")
        steps += 1
        if steps > max_steps:
            raise TimeoutError(f"Offline coroutine exceeded {max_steps} yield steps")
        try:
            coro.send(None)
        except StopIteration as stop:
            return stop.value


def _load_workflow_module(filename: str, stub_handlers: dict[str, Any] | None = None):
    """Load a workflows/*.py module with top-level await support and stubbed run_workflow primitives."""
    path = WORKFLOW_DIR / filename
    src = path.read_text(encoding="utf-8")
    code = compile(src, str(path), "exec", flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)
    module = types.ModuleType(f"eos_wf_{path.stem}")
    module.__file__ = str(path)
    # First evaluate definitions while keeping 'phase' absent so top-level workflow execution is skipped.
    coro = eval(code, module.__dict__)
    if coro is not None:
        _run_coro(coro)

    logs: list[str] = []
    phases: list[str] = []
    calls: list[dict[str, Any]] = []

    def stub_phase(name: str) -> None:
        phases.append(name)

    def stub_log(*parts: Any) -> None:
        logs.append(" ".join(str(p) for p in parts))

    async def stub_trajectory(**_kwargs: Any) -> list[dict[str, Any]]:
        return [{"index": 0, "type": "GENERIC", "status": "DONE"}]

    async def stub_parallel(items: list[Any], fn: Any) -> list[Any]:
        return [await fn(it) for it in items]

    async def stub_pipeline(items: list[Any], fn: Any) -> list[Any]:
        out = []
        for it in items:
            out.append(await fn(it))
        return out

    def stub_agent(
        prompt: str | None = None,
        schema: dict[str, Any] | None = None,
        role: str | None = None,
        type_name: str = "self",
        workspace: str = "inherit",
        model: str | None = None,
    ):
        async def _run() -> Any:
            calls.append(
                {
                    "prompt": prompt or "",
                    "schema": schema,
                    "role": role,
                    "type_name": type_name,
                    "workspace": workspace,
                    "model": model,
                }
            )
            handler = (stub_handlers or {}).get("agent")
            if handler is not None:
                return handler(
                    prompt=prompt or "",
                    schema=schema,
                    role=role or "",
                    type_name=type_name,
                    workspace=workspace,
                    model=model,
                )
            return {}

        return _run()

    module.__dict__.update(
        {
            "phase": stub_phase,
            "log": stub_log,
            "agent": stub_agent,
            "parallel": stub_parallel,
            "pipeline": stub_pipeline,
            "trajectory": stub_trajectory,
            "WORKSPACES": (str(ROOT),),
            "CONVERSATION_ID": "test-conv",
            "STEP_INDEX": 1,
        }
    )
    module._test_logs = logs  # type: ignore[attr-defined]
    module._test_phases = phases  # type: ignore[attr-defined]
    module._test_calls = calls  # type: ignore[attr-defined]
    return module


class PhaseE3WorkflowTests(unittest.TestCase):
    """Verifies E3 workflow self-containment, adaptive planning, guards, and regression capture."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.output_schema = json.loads(
            (ROOT / "schemas" / "workflow-output.schema.json").read_text(encoding="utf-8")
        )

    def _assert_matches_output_schema(self, payload: dict[str, Any]) -> None:
        req = set(self.output_schema["required"])
        props = self.output_schema["properties"]
        self.assertEqual(set(payload.keys()), req)
        self.assertEqual(payload["schemaVersion"], "1.0.0")
        self.assertIn(payload["workflowId"], props["workflowId"]["enum"])
        self.assertRegex(payload["frameworkVersion"], props["frameworkVersion"]["pattern"])
        self.assertIn(payload["complexity"], props["complexity"]["enum"])
        self.assertIn(payload["status"], props["status"]["enum"])
        self.assertIsInstance(payload["retriesUsed"], int)
        self.assertGreaterEqual(payload["retriesUsed"], 0)

    def test_all_workflows_compile_with_top_level_await_and_zero_local_imports(self) -> None:
        stdlib = set(sys.stdlib_module_names)
        for fname in EXPECTED_WORKFLOWS:
            path = WORKFLOW_DIR / fname
            self.assertTrue(path.is_file(), f"Missing workflow file: {fname}")
            src = path.read_text(encoding="utf-8")
            tree = compile(src, str(path), "exec", flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)
            self.assertIsNotNone(tree)
            parsed = ast.parse(src, mode="exec")
            for node in ast.walk(parsed):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        self.assertIn(alias.name.split(".")[0], stdlib)
                elif isinstance(node, ast.ImportFrom):
                    mod = (node.module or "").split(".")[0]
                    self.assertEqual(node.level, 0, f"Relative import forbidden in {fname}")
                    self.assertIn(mod, stdlib)

    def test_discover_and_architect_adapts_by_complexity(self) -> None:
        def mock_agent(**kwargs: Any) -> dict[str, Any]:
            role = kwargs["role"]
            if role == "Product Research":
                return {"verifiedFacts": ["Fact A"], "versionConstraints": [], "openUnknowns": []}
            if role == "Requirements Decomposition":
                return {"requirements": ["Req 1"], "failureModes": ["Timeout"], "acceptanceCriteria": ["AC-1"]}
            return {
                "components": ["CompA"],
                "adrTradeoffs": ["Keep simple"],
                "workItems": [
                    {
                        "id": "w1",
                        "title": "Implement CompA",
                        "ownedPaths": ["src/comp_a.py"],
                        "dependencies": [],
                        "verificationCommand": "python -m unittest",
                    }
                ],
            }

        mod = _load_workflow_module("discover_and_architect.py", {"agent": mock_agent})

        # Trivial task skips research & requirements.
        trivial = _run_coro(mod.execute_workflow({"prompt": "Fix typo in README"}))
        self._assert_matches_output_schema(trivial)
        self.assertEqual(trivial["complexity"], "trivial")
        self.assertEqual(trivial["stagesExecuted"], ["architecture"])
        self.assertEqual({s["stage"] for s in trivial["stagesSkipped"]}, {"product-research", "requirements"})

        # Focused task with pre-approved requirements skips research & requirements too.
        mod._test_calls.clear()
        approved = _run_coro(
            mod.execute_workflow(
                {
                    "prompt": "Add metrics exporter module",
                    "approved_requirements": ["Emit JSON metrics"],
                }
            )
        )
        self._assert_matches_output_schema(approved)
        self.assertEqual(approved["stagesExecuted"], ["architecture"])
        self.assertEqual(len(mod._test_calls), 1)

        # Complex task runs all 3 stages sequentially.
        mod._test_calls.clear()
        complex_out = _run_coro(
            mod.execute_workflow(
                {
                    "prompt": "Architect a multi-tenant PostgreSQL API with Next.js frontend and mobile auth workflow"
                }
            )
        )
        self._assert_matches_output_schema(complex_out)
        self.assertEqual(complex_out["complexity"], "complex")
        self.assertEqual(
            complex_out["stagesExecuted"],
            ["product-research", "requirements", "architecture"],
        )

    def test_parallel_build_verify_rejects_cycles_and_overlapping_paths(self) -> None:
        mod = _load_workflow_module("parallel_build_verify.py")

        overlap = _run_coro(
            mod.execute_workflow(
                {
                    "work_items": [
                        {"id": "a", "title": "A", "ownedPaths": ["src/api"], "dependencies": []},
                        {"id": "b", "title": "B", "ownedPaths": ["src/api/routes.py"], "dependencies": []},
                    ]
                }
            )
        )
        self._assert_matches_output_schema(overlap)
        self.assertEqual(overlap["status"], "blocked")
        self.assertIn("Overlapping ownedPaths", overlap["result"]["error"])

        cycle = _run_coro(
            mod.execute_workflow(
                {
                    "work_items": [
                        {"id": "a", "title": "A", "ownedPaths": ["a.py"], "dependencies": ["b"]},
                        {"id": "b", "title": "B", "ownedPaths": ["b.py"], "dependencies": ["a"]},
                    ]
                }
            )
        )
        self._assert_matches_output_schema(cycle)
        self.assertEqual(cycle["status"], "blocked")
        self.assertIn("Circular dependency", cycle["result"]["error"])

    def test_parallel_build_verify_waves_branch_ownership_and_anti_loop_guard(self) -> None:
        attempt_counter = {"b1": 0, "dup": 0}

        def retrying_agent(**kwargs: Any) -> dict[str, Any]:
            prompt = kwargs["prompt"]
            if "Work Item `b1`" in prompt:
                attempt_counter["b1"] += 1
                ok = attempt_counter["b1"] >= 2
                return {
                    "id": "b1",
                    "verified": ok,
                    "modifiedFiles": ["mod_a.py"],
                    "commandRun": "python -m unittest",
                    "observedSummary": "Passed on retry" if ok else "Missing edge case",
                    "rootCauseSignature": "none" if ok else "missing_null_guard",
                }
            if "Work Item `dup`" in prompt:
                attempt_counter["dup"] += 1
                # Repeating the exact same rootCauseSignature must halt retries early!
                return {
                    "id": "dup",
                    "verified": False,
                    "modifiedFiles": [],
                    "commandRun": "python -m unittest",
                    "observedSummary": "Same failure repeated",
                    "rootCauseSignature": "persistent_same_root_cause",
                }
            return {
                "id": "b2",
                "verified": True,
                "modifiedFiles": ["mod_b.py"],
                "commandRun": "python -m unittest",
                "observedSummary": "OK",
                "rootCauseSignature": "none",
            }

        mod = _load_workflow_module("parallel_build_verify.py", {"agent": retrying_agent})
        res = _run_coro(
            mod.execute_workflow(
                {
                    "max_retries": 3,
                    "work_items": [
                        {"id": "b1", "title": "Core", "ownedPaths": ["mod_a.py"], "dependencies": []},
                        {"id": "b2", "title": "UI", "ownedPaths": ["mod_b.py"], "dependencies": ["b1"]},
                    ],
                }
            )
        )
        self._assert_matches_output_schema(res)
        self.assertEqual(res["status"], "verified")
        self.assertEqual(res["retriesUsed"], 1)
        self.assertEqual(res["result"]["branchOwners"], ["eos/w1/b1", "eos/w2/b2"])
        self.assertTrue(all(c["workspace"] == "branch" for c in mod._test_calls))

        # Anti-speculative-fix duplicate root-cause halt check (stops after attempt 2 even with max_retries=3).
        mod._test_calls.clear()
        halted = _run_coro(
            mod.execute_workflow(
                {
                    "max_retries": 3,
                    "work_items": [
                        {"id": "dup", "title": "Broken", "ownedPaths": ["x.py"], "dependencies": []}
                    ],
                }
            )
        )
        self._assert_matches_output_schema(halted)
        self.assertEqual(halted["status"], "blocked")
        self.assertEqual(attempt_counter["dup"], 2)
        self.assertEqual(
            halted["result"]["waves"][0]["items"][0]["haltedReason"],
            "duplicate_root_cause:persistent_same_root_cause",
        )

    def test_acceptance_audit_passes_clean_and_fails_planted_regression(self) -> None:
        def blind_optimistic_auditor(**_kwargs: Any) -> dict[str, Any]:
            # Even if LLM agent returns PASS, deterministic regression scanner must force FAIL.
            return {
                "verdict": "PASS",
                "checkedItems": ["AC-1"],
                "findings": [],
                "limitations": [],
            }

        mod = _load_workflow_module("acceptance_audit.py", {"agent": blind_optimistic_auditor})
        clean = _run_coro(
            mod.execute_workflow(
                {
                    "target_paths": ["plugin.json"],
                    "acceptance_criteria": [{"id": "AC-1", "description": "Valid manifest"}],
                }
            )
        )
        self._assert_matches_output_schema(clean)
        self.assertEqual(clean["status"], "passed")
        self.assertEqual(clean["result"]["verdict"], "PASS")
        self.assertTrue(all(c["type_name"] == "research" and c["workspace"] == "inherit" for c in mod._test_calls))

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            (tmp_dir / "leaked.py").write_text(
                'PATH = "' + 'C:/Users' + '/example/secret"\nTOKEN = "' + 'sk-' + 'testfixture000000000000000000"\n',
                encoding="utf-8",
            )
            (tmp_dir / "test_weak.py").write_text(
                "import unittest\nclass T(unittest.TestCase):\n    def test_x(self):\n        self.assertTrue(True)\n",
                encoding="utf-8",
            )
            failed = _run_coro(
                mod.execute_workflow(
                    {
                        "workspace_root": tmp,
                        "target_paths": ["leaked.py", "test_weak.py"],
                        "acceptance_criteria": [{"id": "AC-SEC", "description": "Zero leaks or weak assertions"}],
                    }
                )
            )
        self._assert_matches_output_schema(failed)
        self.assertEqual(failed["status"], "failed")
        self.assertEqual(failed["result"]["verdict"], "FAIL")
        rules = {f["rule"] for f in failed["result"]["deterministicFindings"]}
        self.assertEqual(
            rules,
            {"local_path_or_recovery_leak", "credential_secret_leak", "weakened_test_assertion"},
        )

    def test_offline_harness_is_socket_free_and_enforces_bounds(self) -> None:
        self.assertNotIn("asyncio", sys.modules, "Offline E3 tests must not import socket-based asyncio")

        @types.coroutine
        def _yield_forever():
            while True:
                yield None

        async def _infinite():
            await _yield_forever()

        coro = _infinite()
        try:
            with self.assertRaisesRegex(TimeoutError, "yield steps"):
                _run_coro(coro, max_steps=10, timeout_sec=1.0)
        finally:
            coro.close()


if __name__ == "__main__":
    unittest.main()
