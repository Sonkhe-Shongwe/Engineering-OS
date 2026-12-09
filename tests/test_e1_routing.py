"""Deterministic scenario and coverage tests for Engineering-OS Phase E1 routing."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ROUTER_SCRIPT_DIR = ROOT / "skills" / "engineering-router" / "scripts"
sys.path.insert(0, str(ROUTER_SCRIPT_DIR))

from resolve_route import load_matrix, resolve_route  # noqa: E402


class EngineeringRouterTests(unittest.TestCase):
    """Validates 100% ecosystem coverage, conflict rules, dependencies, and 16 scenarios."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.matrix = load_matrix()

    def _assert_budget_and_uniqueness(self, route: dict) -> None:
        selected = route["orderedIds"]
        self.assertEqual(len(selected), len(set(selected)), f"Duplicate IDs in {selected}")
        self.assertLessEqual(
            len(selected),
            route["budget"]["maxTotal"],
            f"Exceeded maxTotal budget: {selected}",
        )
        for group in route["phases"]:
            self.assertLessEqual(
                len(group["capabilities"]),
                route["budget"]["maxPerPhase"],
                f"Exceeded maxPerPhase in {group['phaseSlot']}: {group['capabilities']}",
            )

        # Verify requiresBefore ordering holds for every selected capability.
        cap_by_id = {c["id"]: c for c in self.matrix["capabilities"]}
        pos = {cid: idx for idx, cid in enumerate(selected)}
        for cid in selected:
            for pre in cap_by_id[cid].get("requiresBefore", []):
                self.assertIn(pre, pos, f"Missing prerequisite {pre} for {cid}")
                self.assertLess(pos[pre], pos[cid], f"{pre} must precede {cid}")

    def test_100_percent_ecosystem_coverage(self) -> None:
        caps = self.matrix["capabilities"]
        self.assertEqual(len(caps), 99)
        self.assertEqual(len({c["id"] for c in caps}), 99)
        self.assertEqual(sum(1 for c in caps if c["kind"] == "skill"), 92)
        self.assertEqual(sum(1 for c in caps if c["kind"] == "mcp"), 3)
        self.assertEqual(sum(1 for c in caps if c["kind"] == "subagent"), 4)
        for cap in caps:
            self.assertGreaterEqual(len(cap["intents"]), 1, f"Unmapped capability: {cap['id']}")

    def test_cli_json_and_markdown_output(self) -> None:
        proc_json = subprocess.run(
            [
                sys.executable,
                str(ROUTER_SCRIPT_DIR / "resolve_route.py"),
                "--prompt",
                "Build a React dashboard with PostgreSQL RLS migrations",
                "--format",
                "json",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc_json.returncode, 0, proc_json.stderr)
        parsed = json.loads(proc_json.stdout)
        self._assert_budget_and_uniqueness(parsed)

        proc_md = subprocess.run(
            [
                sys.executable,
                str(ROUTER_SCRIPT_DIR / "resolve_route.py"),
                "--prompt",
                "Audit Rust crate unsafe concurrency",
                "--format",
                "markdown",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc_md.returncode, 0, proc_md.stderr)
        self.assertIn("Engineering-OS Route Plan", proc_md.stdout)

    def test_no_duplicate_capabilities_across_all_scenarios(self) -> None:
        prompts = [
            "Build a Next.js and PostgreSQL dashboard with RLS policies",
            "Animate a staggered modal entrance and swipeable drawer",
            "Critique and polish UI micro-interactions in our React app",
            "Inspect localhost LCP and accessibility in Chrome DevTools",
            "Look up latest Prisma SDK docs and compare recent RFC updates online",
            "Build an accessible light-dismiss HTML popover dialog",
            "Redesign our landing page typography and visual system",
            "Implement this Figma design frame as React components",
            "Audit our Rust crate and smart contract dependencies for vulnerabilities",
            "Add Hypothesis property-based tests for Python and C++23 parsers",
            "Build a SwiftUI iOS screen and Expo Reanimated sheet",
            "Design a Node.js Fastify REST API with GitHub Actions CI/CD",
            "Create an end-to-end MLOps training and model serving pipeline",
            "Build a Chrome Extension with a Manifest V3 side panel",
            "Run a dynamic workflow across 12 files to refactor services",
            "Prepare a ChatGPT handover and checkpoint in an existing governed repo",
        ]
        for p in prompts:
            route = resolve_route(p)
            self._assert_budget_and_uniqueness(route)

    def test_scenario_01_fullstack_react_postgres_feature(self) -> None:
        route = resolve_route("Build a Next.js and PostgreSQL dashboard with RLS policies")
        self._assert_budget_and_uniqueness(route)
        self.assertIn("supabase-postgres-best-practices", route["orderedIds"])
        self.assertIn("vercel-react-best-practices", route["orderedIds"])
        self.assertIn("modern-web-guidance", route["orderedIds"])

    def test_scenario_02_motion_choreography_conflict(self) -> None:
        route = resolve_route("Animate a staggered list entrance and swipeable drawer gesture")
        self._assert_budget_and_uniqueness(route)
        self.assertTrue(
            any(cid in route["orderedIds"] for cid in ("animate", "choreograph", "gestures"))
        )
        self.assertNotIn("impeccable", route["orderedIds"])
        self.assertTrue(any(c["ruleId"] == "CONF-002" for c in route["conflictsApplied"]))

    def test_scenario_03_ui_critique_vs_checklist_overlap(self) -> None:
        route = resolve_route(
            "Critique and redesign our React UI component hover micro-interactions and layout"
        )
        self._assert_budget_and_uniqueness(route)
        self.assertIn("impeccable", route["orderedIds"])
        self.assertIn("emil-design-eng", route["orderedIds"])
        self.assertNotIn("web-design-guidelines", route["orderedIds"])

    def test_scenario_04_browser_qa_degraded_fallback(self) -> None:
        route = resolve_route("Debug LCP performance and cookie issues using chrome-devtools")
        self._assert_budget_and_uniqueness(route)
        self.assertIn("subagent:browser", route["orderedIds"])
        self.assertNotIn("chrome-devtools", route["orderedIds"])
        self.assertTrue(any(c["ruleId"] == "CONF-004" for c in route["conflictsApplied"]))
        self.assertTrue(
            any(fb["fallbackCapability"] == "subagent:browser" for fb in route["fallbacks"])
        )

    def test_scenario_05_library_docs_vs_live_web_research(self) -> None:
        route = resolve_route(
            "Look up official SDK documentation and research latest web search benchmarks"
        )
        self._assert_budget_and_uniqueness(route)
        self.assertIn("context7_context7", route["orderedIds"])
        self.assertIn("parallel_parallel-search", route["orderedIds"])
        self.assertTrue(any(c["ruleId"] == "CONF-003" for c in route["conflictsApplied"]))

    def test_scenario_06_html_css_modal_sandbox_fallback(self) -> None:
        route = resolve_route("Build an accessible HTML CSS popover modal dialog", sandbox=True)
        self._assert_budget_and_uniqueness(route)
        self.assertIn("modern-web-guidance", route["orderedIds"])
        self.assertTrue(
            any(fb["forCapability"] == "modern-web-guidance" for fb in route["fallbacks"])
        )

    def test_scenario_07_impeccable_redesign_sandbox_fallback(self) -> None:
        route = resolve_route("Redesign our dashboard landing page typography and colors", sandbox=True)
        self._assert_budget_and_uniqueness(route)
        self.assertIn("impeccable", route["orderedIds"])
        self.assertTrue(any(fb["forCapability"] == "impeccable" for fb in route["fallbacks"]))

    def test_scenario_08_figma_design_to_code_prerequisite(self) -> None:
        route = resolve_route("Implement this Figma frame as React components using figma_figma")
        self._assert_budget_and_uniqueness(route)
        self.assertIn("figma-design-to-code", route["orderedIds"])
        self.assertIn("figma_figma", route["orderedIds"])
        self.assertLess(
            route["orderedIds"].index("figma-design-to-code"),
            route["orderedIds"].index("figma_figma"),
        )
        self.assertTrue(any("LIM-007" in w for w in route["warnings"]))

    def test_scenario_09_rust_and_smart_contract_security_audit(self) -> None:
        route = resolve_route(
            "Perform a security audit on our Rust crate unsafe FFI and Solidity smart contract dependencies"
        )
        self._assert_budget_and_uniqueness(route)
        self.assertIn("rust-review", route["orderedIds"])
        self.assertTrue(
            any(
                cid in route["orderedIds"]
                for cid in ("code-maturity-assessor", "differential-review", "supply-chain-risk-auditor")
            )
        )

    def test_scenario_10_python_cpp_property_based_testing(self) -> None:
        route = resolve_route(
            "Write property-based tests with Hypothesis for Python and modernize C++23 code"
        )
        self._assert_budget_and_uniqueness(route)
        self.assertIn("property-based-testing", route["orderedIds"])
        self.assertIn("modern-python", route["orderedIds"])
        self.assertIn("modern-cpp", route["orderedIds"])

    def test_scenario_11_swift_and_expo_mobile_native(self) -> None:
        route = resolve_route("Build a SwiftUI iOS view and an Expo React Native Reanimated sheet")
        self._assert_budget_and_uniqueness(route)
        self.assertIn("write-swift", route["orderedIds"])
        self.assertIn("animate-expo", route["orderedIds"])

    def test_scenario_12_nodejs_api_architecture_and_cicd(self) -> None:
        route = resolve_route(
            "Design a Node.js Fastify REST API with Clean Architecture and GitHub Actions CI/CD"
        )
        self._assert_budget_and_uniqueness(route)
        self.assertIn("nodejs-backend-patterns", route["orderedIds"])
        self.assertTrue(
            any(cid in route["orderedIds"] for cid in ("architecture-patterns", "api-design-principles"))
        )
        self.assertIn("github-actions-templates", route["orderedIds"])

    def test_scenario_13_ml_pipeline_workflow(self) -> None:
        route = resolve_route("Create an MLOps training and PyTorch model serving pipeline")
        self._assert_budget_and_uniqueness(route)
        self.assertIn("ml-pipeline-workflow", route["orderedIds"])
        self.assertIn("modern-python", route["orderedIds"])

    def test_scenario_14_chrome_extension_mv3(self) -> None:
        route = resolve_route("Build a Chrome Extension with Manifest V3 side panel and popup")
        self._assert_budget_and_uniqueness(route)
        self.assertIn("chrome-extensions", route["orderedIds"])
        self.assertIn("modern-web-guidance", route["orderedIds"])

    def test_scenario_15_workflow_vs_subagent_and_no_unprompted_swarm(self) -> None:
        route = resolve_route(
            "Run a dynamic workflow script with run-workflow across 20 Antigravity plugin files",
            allow_swarm=False,
        )
        self._assert_budget_and_uniqueness(route)
        self.assertIn("run-workflow", route["orderedIds"])
        self.assertNotIn("swarm_pane", route["orderedIds"])
        self.assertNotIn("swarm_monitor", route["orderedIds"])
        self.assertTrue(any("LIM-003" in w for w in route["warnings"]))

    def test_scenario_16_continuity_handover_and_governance_preservation(self) -> None:
        route = resolve_route(
            "Resume continuity checkpoint and prepare a ChatGPT handover while preserving existing repo governance"
        )
        self._assert_budget_and_uniqueness(route)
        gov = route["governanceCheck"]
        self.assertTrue(gov["preserveHostGovernance"])
        self.assertTrue(gov["uncommittedLocalWorkNotShared"])
        self.assertFalse(gov["directRealTimeInterAgentComms"])
        self.assertFalse(gov["futureCommandsImplemented"])
        self.assertIn("START_HERE.md", gov["e0ContinuityArtifacts"])

    def test_regression_f1_dynamic_availability_drift_and_overrides(self) -> None:
        # Remove context7_context7 from live available set and include an unindexed newly installed skill.
        live_set = {c["id"] for c in self.matrix["capabilities"]} - {"context7_context7"}
        live_set.add("custom-newly-installed-skill")
        route = resolve_route(
            "Look up SDK docs and latest web standards",
            available_ids=live_set,
        )
        self._assert_budget_and_uniqueness(route)
        self.assertNotIn("context7_context7", route["orderedIds"])
        self.assertIn("parallel_parallel-search", route["orderedIds"])
        self.assertIn("context7_context7", route["inventoryDrift"]["runtimeUnavailable"])
        self.assertEqual(
            route["inventoryDrift"]["unindexedAvailable"],
            ["custom-newly-installed-skill"],
        )

        # Override chrome-devtools to active-connected and verify it is no longer treated as degraded.
        overridden = resolve_route(
            "Inspect page performance with chrome-devtools",
            status_overrides={"chrome-devtools": "active-connected"},
        )
        self._assert_budget_and_uniqueness(overridden)
        self.assertIn("chrome-devtools", overridden["orderedIds"])

    def test_regression_f2_cwd_independent_cli_invocation(self) -> None:
        proc = subprocess.run(
            [
                sys.executable,
                str(ROUTER_SCRIPT_DIR / "resolve_route.py"),
                "--prompt",
                "Build a React dashboard with PostgreSQL RLS",
                "--format",
                "json",
            ],
            cwd=tempfile.gettempdir(),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        parsed = json.loads(proc.stdout)
        self._assert_budget_and_uniqueness(parsed)

    def test_regression_f3_prereq_expansion_never_resurrects_deferred_capability(self) -> None:
        # Real matrix check: mentioning swarm_monitor without allow_swarm must NOT resurrect swarm_pane.
        route = resolve_route("Inspect swarm_monitor status in platform", allow_swarm=False)
        self.assertNotIn("swarm_monitor", route["orderedIds"])
        self.assertNotIn("swarm_pane", route["orderedIds"])

        # Synthetic matrix check: B requires A, and A is unavailable -> B must be blocked, A never resurrected.
        fixture = json.loads(json.dumps(self.matrix))
        for cap in fixture["capabilities"]:
            if cap["id"] == "api-design-principles":
                cap["status"] = "unavailable"
            if cap["id"] == "nodejs-backend-patterns":
                cap["requiresBefore"] = ["api-design-principles"]
        with tempfile.TemporaryDirectory() as tmp:
            mpath = Path(tmp) / "matrix.json"
            mpath.write_text(json.dumps(fixture), encoding="utf-8")
            syn = resolve_route(
                "Build nodejs-backend-patterns REST server",
                matrix_path=mpath,
            )
        self.assertNotIn("api-design-principles", syn["orderedIds"])
        self.assertNotIn("nodejs-backend-patterns", syn["orderedIds"])
        self.assertTrue(
            any(
                d["id"] == "nodejs-backend-patterns"
                and d["reason"] == "blocked_by_deferred_prerequisite:api-design-principles"
                for d in syn["deferred"]
            )
        )
        self.assertEqual(set(syn["orderedIds"]) & {d["id"] for d in syn["deferred"]}, set())

    def test_regression_f4_circular_prerequisites_explicitly_rejected(self) -> None:
        fixture_2 = json.loads(json.dumps(self.matrix))
        for cap in fixture_2["capabilities"]:
            if cap["id"] == "writing-plans":
                cap["requiresBefore"] = ["executing-plans"]
        with tempfile.TemporaryDirectory() as tmp:
            p2 = Path(tmp) / "cycle2.json"
            p2.write_text(json.dumps(fixture_2), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Circular prerequisite"):
                resolve_route("Plan feature", matrix_path=p2)

        fixture_3 = json.loads(json.dumps(self.matrix))
        for cap in fixture_3["capabilities"]:
            if cap["id"] == "brainstorming":
                cap["requiresBefore"] = ["subagent-driven-development"]
            if cap["id"] == "writing-plans":
                cap["requiresBefore"] = ["brainstorming"]
        with tempfile.TemporaryDirectory() as tmp:
            p3 = Path(tmp) / "cycle3.json"
            p3.write_text(json.dumps(fixture_3), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Circular prerequisite"):
                resolve_route("Plan feature", matrix_path=p3)

    def test_regression_f5_budget_metadata_distinguishes_cardinality_from_tokens(self) -> None:
        route = resolve_route("Build a Next.js React dashboard")
        self.assertEqual(route["budget"]["enforcementKind"], "capability_count_cap")
        self.assertIs(route["budget"]["measuredTokenBudget"], False)

    def test_skill_md_has_no_stale_e1_phase_boundary_copy(self) -> None:
        skill_text = (ROOT / "skills" / "engineering-router" / "SKILL.md").read_text(
            encoding="utf-8"
        )
        self.assertNotIn("not_started in E1", skill_text)
        self.assertNotIn("not_started in `E1`", skill_text)


if __name__ == "__main__":
    unittest.main()
