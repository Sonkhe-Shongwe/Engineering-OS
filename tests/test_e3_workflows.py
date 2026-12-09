"""Offline execution, adaptive intelligence, and audit regression tests for Phase E3 workflows."""

from __future__ import annotations

import ast
import json
import os
import sys
import tempfile
import time
import types
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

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


def _load_workflow_module(
    filename: str,
    stub_handlers: dict[str, Any] | None = None,
    workspace_override: Path | None = None,
):
    """Load a workflows/*.py module with top-level await support and stubbed run_workflow primitives."""
    path = WORKFLOW_DIR / filename
    src = path.read_text(encoding="utf-8")
    code = compile(src, str(path), "exec", flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)
    module = types.ModuleType(f"eos_wf_{path.stem}")
    module.__file__ = str(path)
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
            "WORKSPACES": (str(workspace_override or ROOT),),
            "CONVERSATION_ID": "test-conv",
            "STEP_INDEX": 1,
        }
    )
    module._test_logs = logs  # type: ignore[attr-defined]
    module._test_phases = phases  # type: ignore[attr-defined]
    module._test_calls = calls  # type: ignore[attr-defined]
    return module


class PhaseE3WorkflowTests(unittest.TestCase):
    """Verifies E3 workflow self-containment, hardening reconciliations, and regression capture."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.output_schema = json.loads(
            (ROOT / "schemas" / "workflow-output.schema.json").read_text(encoding="utf-8")
        )

    def _assert_matches_output_schema(self, payload: dict[str, Any]) -> None:
        req = set(self.output_schema["required"])
        props = self.output_schema["properties"]
        allowed = set(props.keys())
        self.assertTrue(req.issubset(payload.keys()), f"Missing keys: {req - set(payload.keys())}")
        self.assertTrue(set(payload.keys()).issubset(allowed), f"Unknown keys: {set(payload.keys()) - allowed}")
        self.assertEqual(payload["schemaVersion"], "1.1.0")
        self.assertIn(payload["workflowId"], props["workflowId"]["enum"])
        self.assertRegex(payload["frameworkVersion"], props["frameworkVersion"]["pattern"])
        self.assertIn(payload["complexity"], props["complexity"]["enum"])
        self.assertIn(payload["verificationTier"], props["verificationTier"]["enum"])
        self.assertIn(payload["status"], props["status"]["enum"])
        self.assertIsInstance(payload["retriesUsed"], int)
        self.assertGreaterEqual(payload["retriesUsed"], 0)
        if "localRuntimeMetadata" in payload:
            lrm = payload["localRuntimeMetadata"]
            self.assertIs(lrm["localOnly"], True)
            self.assertIs(lrm["publicationSafe"], False)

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

        trivial = _run_coro(mod.execute_workflow({"prompt": "Fix typo in README"}))
        self._assert_matches_output_schema(trivial)
        self.assertEqual(trivial["complexity"], "trivial")
        self.assertEqual(trivial["stagesExecuted"], ["architecture"])
        self.assertEqual({s["stage"] for s in trivial["stagesSkipped"]}, {"product-research", "requirements"})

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
        self.assertIn("Overlapping canonical ownedPaths", overlap["result"]["error"])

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
                    "exitCode": 0 if ok else 1,
                    "modifiedFiles": ["mod_a.py"],
                    "commandRun": "python -m unittest",
                    "observedSummary": "Passed on retry" if ok else "Missing edge case",
                    "evidenceRefs": ["tests/test_a.py:ok"] if ok else [],
                    "rootCauseSignature": "none" if ok else "missing_null_guard",
                }
            if "Work Item `dup`" in prompt:
                attempt_counter["dup"] += 1
                return {
                    "id": "dup",
                    "verified": False,
                    "exitCode": 1,
                    "modifiedFiles": [],
                    "commandRun": "python -m unittest",
                    "observedSummary": "Same failure repeated",
                    "evidenceRefs": [],
                    "rootCauseSignature": "persistent_same_root_cause",
                }
            return {
                "id": "b2",
                "verified": True,
                "exitCode": 0,
                "modifiedFiles": ["mod_b.py"],
                "commandRun": "python -m unittest",
                "observedSummary": "OK",
                "evidenceRefs": ["tests/test_b.py:ok"],
                "rootCauseSignature": "none",
            }

        mod = _load_workflow_module("parallel_build_verify.py", {"agent": retrying_agent})
        res = _run_coro(
            mod.execute_workflow(
                {
                    "max_retries": 3,
                    "corroborate_locally": False,
                    "work_items": [
                        {"id": "b1", "title": "Core", "ownedPaths": ["mod_a.py"], "dependencies": []},
                        {"id": "b2", "title": "UI", "ownedPaths": ["mod_b.py"], "dependencies": ["b1"]},
                    ],
                }
            )
        )
        self._assert_matches_output_schema(res)
        # Uncorroborated agent-only checks cap strictly at 'tested'.
        self.assertEqual(res["status"], "tested")
        self.assertEqual(res["verificationTier"], "agent_reported_uncorroborated")
        self.assertEqual(res["retriesUsed"], 1)
        self.assertEqual(res["result"]["branchOwners"], ["eos/w1/b1", "eos/w2/b2"])
        self.assertTrue(all(c["workspace"] == "branch" for c in mod._test_calls))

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
                'PATH = "' + "C:/Users" + '/example/secret"\nTOKEN = "' + "sk-" + 'testfixture000000000000000000"\n',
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
        # Verify neither test_e3_workflows.py nor workflows/*.py imports asyncio directly.
        targets = [Path(__file__), *[WORKFLOW_DIR / wf for wf in EXPECTED_WORKFLOWS]]
        for tpath in targets:
            tree = ast.parse(tpath.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    self.assertFalse(any(a.name.split(".")[0] == "asyncio" for a in node.names))
                elif isinstance(node, ast.ImportFrom):
                    self.assertNotEqual((node.module or "").split(".")[0], "asyncio")

        # Verify _run_coro never opens a socketpair and enforces bounded step limits.
        async def _simple() -> int:
            return 7

        with mock.patch("socket.socketpair", side_effect=AssertionError("socketpair forbidden")):
            self.assertEqual(_run_coro(_simple()), 7)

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

    def test_regression_e3_01_failed_prerequisite_blocks_downstream_wave(self) -> None:
        executed_ids: list[str] = []

        def mock_agent(**kwargs: Any) -> dict[str, Any]:
            prompt = kwargs["prompt"]
            if "Work Item `b1`" in prompt:
                executed_ids.append("b1")
                return {
                    "id": "b1",
                    "verified": False,
                    "exitCode": 1,
                    "modifiedFiles": [],
                    "commandRun": "python -m unittest",
                    "observedSummary": "Core failure",
                    "evidenceRefs": [],
                    "rootCauseSignature": "core_broken",
                }
            if "Work Item `b2`" in prompt:
                executed_ids.append("b2")
            if "Work Item `b3`" in prompt:
                executed_ids.append("b3")
            return {
                "id": "b3",
                "verified": True,
                "exitCode": 0,
                "modifiedFiles": ["indep.py"],
                "commandRun": "python -m unittest",
                "observedSummary": "Independent item OK",
                "evidenceRefs": ["indep:ok"],
                "rootCauseSignature": "none",
            }

        mod = _load_workflow_module("parallel_build_verify.py", {"agent": mock_agent})
        res = _run_coro(
            mod.execute_workflow(
                {
                    "max_retries": 0,
                    "work_items": [
                        {"id": "b1", "title": "Core", "ownedPaths": ["core.py"], "dependencies": []},
                        {"id": "b2", "title": "Dependent", "ownedPaths": ["dep.py"], "dependencies": ["b1"]},
                        {"id": "b3", "title": "Independent", "ownedPaths": ["indep.py"], "dependencies": []},
                    ],
                }
            )
        )
        self._assert_matches_output_schema(res)
        self.assertEqual(res["status"], "blocked")
        self.assertNotIn("b2", executed_ids)
        self.assertIn("b3", executed_ids)
        w2_items = {it["id"]: it for it in res["result"]["waves"][1]["items"]}
        self.assertEqual(w2_items["b2"]["status"], "blocked_by_dependency")
        self.assertEqual(w2_items["b2"]["blockedBy"], ["b1"])
        self.assertEqual(w2_items["b2"]["attempts"], 0)

    def test_regression_e3_02_path_traversal_canonicalization_and_junction_isolation(self) -> None:
        mod = _load_workflow_module("parallel_build_verify.py")
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "repo"
            ws.mkdir()
            (ws / "src").mkdir()
            (ws / "src" / "a.py").write_text("x = 1\n", encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "traversal"):
                mod.resolve_contained_path(ws, "../outside.py")
            with self.assertRaisesRegex(ValueError, "Absolute"):
                mod.resolve_contained_path(ws, "C:/Windows/System32/drivers/etc/hosts")
            with self.assertRaisesRegex(ValueError, "Absolute"):
                mod.resolve_contained_path(ws, "\\\\server\\share\\file.py")

            # Canonicalizes ./ and Windows case differences to the same path -> detects overlap.
            self.assertTrue(mod.paths_overlap("./src/a.py", "SRC\\A.PY", workspace=ws))

            # Verify symlink/junction resolution escape rejection and internal alias detection via os.path.realpath.
            outside_target = os.path.abspath(str(Path(tmp) / "outside_secret"))
            ws_real = os.path.abspath(str(ws))
            real_a = os.path.abspath(str(ws / "src" / "a.py"))

            def fake_realpath(path_str: str) -> str:
                norm = path_str.replace("/", "\\").lower()
                if "escape_junction" in norm:
                    return outside_target + "\\leak.py"
                if "alias_junction" in norm:
                    return real_a
                if norm == str(ws).replace("/", "\\").lower():
                    return ws_real
                return os.path.abspath(path_str)

            with mock.patch("os.path.realpath", side_effect=fake_realpath):
                with self.assertRaisesRegex(ValueError, "escapes repository root"):
                    mod.resolve_contained_path(ws, "escape_junction/leak.py")
                self.assertTrue(mod.paths_overlap("alias_junction/a.py", "src/a.py", workspace=ws))

    def test_regression_e3_03_outputs_are_portable_and_free_of_absolute_user_paths(self) -> None:
        def ok_agent(**kwargs: Any) -> dict[str, Any]:
            role = kwargs["role"] or ""
            if "Audit" in role:
                return {"verdict": "PASS", "checkedItems": ["plugin.json"], "findings": [], "limitations": []}
            if "System Architecture" in role:
                return {
                    "components": ["C1"],
                    "adrTradeoffs": ["T1"],
                    "workItems": [
                        {
                            "id": "w1",
                            "title": "W1",
                            "ownedPaths": ["plugin.json"],
                            "dependencies": [],
                            "verificationCommand": "python scripts/validate_plugin.py",
                        }
                    ],
                }
            return {
                "id": "w1",
                "verified": True,
                "exitCode": 0,
                "modifiedFiles": [],
                "commandRun": "python scripts/validate_plugin.py",
                "observedSummary": "OK",
                "evidenceRefs": ["plugin.json"],
                "rootCauseSignature": "none",
            }

        m_da = _load_workflow_module("discover_and_architect.py", {"agent": ok_agent})
        m_pb = _load_workflow_module("parallel_build_verify.py", {"agent": ok_agent})
        m_aa = _load_workflow_module("acceptance_audit.py", {"agent": ok_agent})

        out_da = _run_coro(m_da.execute_workflow({"prompt": "Fix typo", "skip_research": True}))
        out_pb = _run_coro(
            m_pb.execute_workflow(
                {"work_items": [{"id": "w1", "title": "W1", "ownedPaths": ["plugin.json"], "dependencies": []}]}
            )
        )
        out_aa = _run_coro(m_aa.execute_workflow({"target_paths": ["plugin.json"]}))

        for payload in (out_da, out_pb, out_aa):
            self._assert_matches_output_schema(payload)
            serialized = json.dumps(payload)
            self.assertNotIn(":\\\\Users\\\\", serialized)
            self.assertNotIn(":/Users/", serialized)
            self.assertIn("Sonkhe-Shongwe/Engineering-OS", payload["repositoryIdentity"])

    def test_regression_e3_04_uncorroborated_agent_claim_cannot_earn_verified_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            (ws / "mod.py").write_text("VALUE = 1\n", encoding="utf-8")

            # Case 1: Agent claims verified=True without evidenceRefs -> rejected!
            def empty_evidence_agent(**_kwargs: Any) -> dict[str, Any]:
                return {
                    "id": "w1",
                    "verified": True,
                    "exitCode": 0,
                    "modifiedFiles": ["mod.py"],
                    "commandRun": "python -c pass",
                    "observedSummary": "Claimed ok",
                    "evidenceRefs": [],
                    "rootCauseSignature": "none",
                }

            m1 = _load_workflow_module("parallel_build_verify.py", {"agent": empty_evidence_agent}, ws)
            r1 = _run_coro(
                m1.execute_workflow(
                    {
                        "workspace_root": tmp,
                        "max_retries": 0,
                        "work_items": [{"id": "w1", "title": "W1", "ownedPaths": ["mod.py"], "dependencies": []}],
                    }
                )
            )
            self.assertEqual(r1["status"], "blocked")

            # Case 2: Valid evidenceRefs + corroborate_locally=True with passing python check -> verified!
            def full_evidence_agent(**_kwargs: Any) -> dict[str, Any]:
                return {
                    "id": "w1",
                    "verified": True,
                    "exitCode": 0,
                    "modifiedFiles": ["mod.py"],
                    "commandRun": "python -c \"assert 1 == 1\"",
                    "observedSummary": "Passed locally",
                    "evidenceRefs": ["mod.py#L1"],
                    "rootCauseSignature": "none",
                }

            m2 = _load_workflow_module("parallel_build_verify.py", {"agent": full_evidence_agent}, ws)
            r2 = _run_coro(
                m2.execute_workflow(
                    {
                        "workspace_root": tmp,
                        "corroborate_locally": True,
                        "work_items": [
                            {
                                "id": "w1",
                                "title": "W1",
                                "ownedPaths": ["mod.py"],
                                "dependencies": [],
                                "corroborationCommand": ["python", "-c", "import mod; assert mod.VALUE == 1"],
                            }
                        ],
                    }
                )
            )
            self.assertEqual(r2["status"], "verified")
            self.assertEqual(r2["verificationTier"], "locally_corroborated")

            # Case 3: Agent claims verified=True, but local corroboration fails -> overrides to blocked!
            r3 = _run_coro(
                m2.execute_workflow(
                    {
                        "workspace_root": tmp,
                        "max_retries": 0,
                        "corroborate_locally": True,
                        "work_items": [
                            {
                                "id": "w1",
                                "title": "W1",
                                "ownedPaths": ["mod.py"],
                                "dependencies": [],
                                "corroborationCommand": ["python", "-c", "import sys; sys.exit(3)"],
                            }
                        ],
                    }
                )
            )
            self.assertEqual(r3["status"], "blocked")
            self.assertEqual(r3["result"]["waves"][0]["items"][0]["result"]["rootCauseSignature"], "corroboration_failed_rc_3")

    def test_regression_e3_05_cooperative_deadline_halts_remaining_work(self) -> None:
        m_da = _load_workflow_module("discover_and_architect.py")
        m_pb = _load_workflow_module("parallel_build_verify.py")
        m_aa = _load_workflow_module("acceptance_audit.py")

        res_da = _run_coro(m_da.execute_workflow({"prompt": "Design module", "deadline_sec": 0}))
        res_pb = _run_coro(
            m_pb.execute_workflow(
                {
                    "deadline_sec": 0,
                    "work_items": [{"id": "w1", "title": "W1", "ownedPaths": ["plugin.json"], "dependencies": []}],
                }
            )
        )
        res_aa = _run_coro(m_aa.execute_workflow({"target_paths": ["plugin.json"], "deadline_sec": 0}))

        for r in (res_da, res_pb, res_aa):
            self._assert_matches_output_schema(r)
            self.assertEqual(r["status"], "blocked")
            self.assertEqual(len(m_da._test_calls) + len(m_pb._test_calls) + len(m_aa._test_calls), 0)


if __name__ == "__main__":
    unittest.main()
