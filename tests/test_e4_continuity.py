"""Offline tests for Phase E4 Universal Continuation Protocol, Multi-Repo Isolation, Recovery, and Hooks."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import eos_continuity  # noqa: E402


def _git(repo: Path, *args: str) -> str:
    safe_dir = repo.resolve().as_posix()
    proc = subprocess.run(
        ["git", "-c", f"safe.directory={safe_dir}", *args],
        cwd=str(repo),
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed: {proc.stderr}")
    return proc.stdout.strip()


def _init_temp_git_repo(repo: Path, name: str, remote_url: str | None = None) -> None:
    repo.mkdir(parents=True, exist_ok=True)
    _git(repo, "init", "-b", "main")
    _git(repo, "config", "user.email", "test@example.invalid")
    _git(repo, "config", "user.name", "Test Runner")
    (repo / "app.py").write_text(f'APP = "{name}"\n', encoding="utf-8")
    (repo / "test_app.py").write_text(
        f'import app\nassert app.APP == "{name}"\n',
        encoding="utf-8",
    )
    if remote_url:
        _git(repo, "remote", "add", "origin", remote_url)
    _git(repo, "add", "-A")
    _git(repo, "commit", "-m", f"init {name}")


def _run_hook_cmd(command: str, stdin_payload: dict[str, Any], extra_env: dict[str, str] | None = None) -> dict[str, Any]:
    """Execute a hooks.json command via Windows cmd /c from plugin root with protojson stdin."""
    env = dict(os.environ)
    env["PLUGIN_ROOT"] = str(ROOT)
    if extra_env:
        env.update(extra_env)
    proc = subprocess.run(
        ["cmd", "/c", command],
        cwd=str(ROOT),
        input=json.dumps(stdin_payload),
        capture_output=True,
        text=True,
        env=env,
        check=False,
        timeout=15,
    )
    if proc.returncode != 0:
        raise AssertionError(f"Hook failed rc={proc.returncode}: {proc.stderr}")
    return json.loads(proc.stdout)


class PhaseE4ContinuityTests(unittest.TestCase):
    """Verifies E4.1-E4.4 contracts without live global installation or network calls."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.schema_v2 = json.loads(
            (ROOT / "schemas" / "continuation-state.schema.json").read_text(encoding="utf-8")
        )
        cls.hooks_cfg = json.loads((ROOT / "hooks.json").read_text(encoding="utf-8"))

    def _assert_v2_shape(self, state: dict[str, Any]) -> None:
        req = set(self.schema_v2["required"])
        props = set(self.schema_v2["properties"].keys())
        self.assertEqual(set(state.keys()), req)
        self.assertEqual(set(state.keys()), props)
        self.assertEqual(state["schemaVersion"], "2.0.0")
        self.assertEqual(state["integrity"]["canonicalSha256"], eos_continuity.canonical_sha256(state))

    def test_v2_schema_and_atomic_integrity_verification(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "greenfield"
            _init_temp_git_repo(repo, "greenfield")
            rc = eos_continuity.main(["init", "--repo", str(repo)])
            self.assertEqual(rc, 0)
            state_path = repo / "CONTINUATION_STATE.json"
            state = json.loads(state_path.read_text(encoding="utf-8"))
            self._assert_v2_shape(state)
            self.assertTrue((repo / "START_HERE.md").is_file())

            # Tampering with any field must fail integrity verification cleanly.
            tampered = dict(state)
            tampered["nextAuthorizedAction"] = "TAMPERED"
            state_path.write_text(json.dumps(tampered, indent=2), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Integrity mismatch"):
                eos_continuity.reconcile_state(repo)

    def test_non_destructive_existing_repo_adoption_and_v1_migration(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "mature-repo"
            _init_temp_git_repo(repo, "mature-repo", "https://github.com/example/mature-repo")
            agents_orig = "# Existing Governance\nDo not overwrite me.\n"
            gemini_orig = "# Existing GEMINI rules\nKeep intact.\n"
            start_orig = "# Custom Existing Start\nPreserved.\n"
            ci_orig = "name: CI\non: [push]\n"
            (repo / "AGENTS.md").write_text(agents_orig, encoding="utf-8")
            (repo / "GEMINI.md").write_text(gemini_orig, encoding="utf-8")
            (repo / "START_HERE.md").write_text(start_orig, encoding="utf-8")
            (repo / ".github" / "workflows").mkdir(parents=True)
            (repo / ".github" / "workflows" / "ci.yml").write_text(ci_orig, encoding="utf-8")

            # Place a v1.0.0 CONTINUATION_STATE.json matching existing repo state.
            v1_sample = {
                "schemaVersion": "1.0.0",
                "project": {"name": "mature-repo", "displayName": "Mature Repo", "pluginVersion": "0.1.0", "repositoryScope": "v1 scope"},
                "currentPhase": {"id": "E1", "name": "Routing", "status": "verified"},
                "nextAuthorizedPackage": {"id": "E2.1", "phase": "E2", "title": "Agents", "prerequisites": ["E1 ok"], "authorizationRequired": True},
                "git": {"initialized": True, "branch": "main", "checkpointTag": "v1-ckpt", "remoteName": "origin", "remoteUrl": "https://github.com/example/mature-repo", "visibility": "private", "remotePublished": True, "globallyInstalled": False},
                "environmentSnapshot": {"capturedAt": "2026-12-09T10:00:00+02:00", "os": "Windows", "shell": "PowerShell", "tools": {"python": "3.12.3"}, "ecosystemCounts": {}},
                "phases": [{"id": "E1", "name": "Routing", "status": "verified", "packages": [{"id": "E1.1", "title": "Taxonomy", "status": "verified"}]}],
                "artifacts": [{"path": "app.py", "purpose": "Core", "status": "verified"}],
                "verification": {"lastRunAt": "2026-12-09T10:00:00+02:00", "validatorCommand": "python test_app.py", "status": "passed", "checksPassed": 1, "checksFailed": 0, "evidenceSummary": "Passed v1", "unexecutedChecks": []},
                "knownLimitations": [],
            }
            (repo / "CONTINUATION_STATE.json").write_text(json.dumps(v1_sample, indent=2), encoding="utf-8")

            # Without --migrate, init refuses to overwrite.
            self.assertEqual(eos_continuity.main(["init", "--repo", str(repo)]), 2)

            # With --migrate, upgrades to v2.0.0 while leaving governance & CI untouched.
            self.assertEqual(eos_continuity.main(["init", "--repo", str(repo), "--migrate"]), 0)
            migrated = json.loads((repo / "CONTINUATION_STATE.json").read_text(encoding="utf-8"))
            self._assert_v2_shape(migrated)
            self.assertEqual(migrated["existingGovernance"]["migratedFromSchemaVersion"], "1.0.0")
            self.assertEqual(migrated["existingGovernance"]["ciPipelines"], [".github/workflows/ci.yml"])
            self.assertTrue(migrated["existingGovernance"]["overlayMode"])
            self.assertEqual((repo / "AGENTS.md").read_text(encoding="utf-8"), agents_orig)
            self.assertEqual((repo / "GEMINI.md").read_text(encoding="utf-8"), gemini_orig)
            self.assertEqual((repo / "START_HERE.md").read_text(encoding="utf-8"), start_orig)
            self.assertEqual((repo / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8"), ci_orig)

    def test_stale_evidence_invalidation_on_source_modification(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "stale-check"
            _init_temp_git_repo(repo, "stale-check")
            eos_continuity.main(["init", "--repo", str(repo)])

            # Cannot promote to 'accepted' or unverified 'verified'.
            self.assertEqual(
                eos_continuity.main(["checkpoint", "--repo", str(repo), "--summary", "bad", "--promote-status", "accepted"]),
                2,
            )
            self.assertEqual(
                eos_continuity.main(["checkpoint", "--repo", str(repo), "--summary", "no cmd", "--promote-status", "verified"]),
                2,
            )

            # Valid verified checkpoint ties evidence to current sourceTreeSha256.
            self.assertEqual(
                eos_continuity.main(
                    [
                        "checkpoint",
                        "--repo",
                        str(repo),
                        "--summary",
                        "Tests passed",
                        "--verify-cmd",
                        "python test_app.py",
                        "--promote-status",
                        "verified",
                    ]
                ),
                0,
            )
            rec_fresh = eos_continuity.reconcile_state(repo)
            self.assertEqual(rec_fresh["verificationFreshness"], "fresh")
            self.assertEqual(eos_continuity.main(["verify-integrity", "--repo", str(repo)]), 0)

            # Modifying a source file invalidates prior verification immediately.
            (repo / "app.py").write_text('APP = "modified"\n', encoding="utf-8")
            rec_stale = eos_continuity.reconcile_state(repo)
            self.assertEqual(rec_stale["verificationFreshness"], "stale")
            self.assertEqual(eos_continuity.main(["verify-integrity", "--repo", str(repo)]), 3)

    def test_two_repository_multi_project_isolation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            weather = Path(tmp) / "weather-app"
            device = Path(tmp) / "device-monitor-app"
            _init_temp_git_repo(weather, "weather-app", "https://github.com/example/weather-app")
            _init_temp_git_repo(device, "device-monitor-app", "https://github.com/example/device-monitor-app")

            plugin_state_before = (ROOT / "CONTINUATION_STATE.json").read_bytes()
            self.assertEqual(eos_continuity.main(["init", "--repo", str(weather)]), 0)
            self.assertEqual(eos_continuity.main(["init", "--repo", str(device)]), 0)
            self.assertEqual((ROOT / "CONTINUATION_STATE.json").read_bytes(), plugin_state_before)

            w_rec = eos_continuity.reconcile_state(weather)
            d_rec = eos_continuity.reconcile_state(device)
            self.assertNotEqual(w_rec["repositoryIdentity"]["id"], d_rec["repositoryIdentity"]["id"])
            self.assertNotEqual(w_rec["canonicalSha256"], d_rec["canonicalSha256"])

            # Cross-repository identity mismatch must fail loudly.
            with self.assertRaisesRegex(ValueError, "Cross-repository isolation violation"):
                eos_continuity.reconcile_state(weather, expected_repo_id=d_rec["repositoryIdentity"]["id"])

            # Remote URL drift mismatch must fail loudly.
            _git(weather, "remote", "set-url", "origin", "https://github.com/example/device-monitor-app")
            with self.assertRaisesRegex(ValueError, "Remote URL mismatch"):
                eos_continuity.reconcile_state(weather)

            # Optimistic concurrency (--expected-integrity) prevents stale overwrite.
            old_sha = d_rec["canonicalSha256"]
            self.assertEqual(
                eos_continuity.main(
                    [
                        "checkpoint",
                        "--repo",
                        str(device),
                        "--expected-repo-id",
                        d_rec["repositoryIdentity"]["id"],
                        "--expected-integrity",
                        old_sha,
                        "--summary",
                        "First writer wins",
                        "--verify-cmd",
                        "python test_app.py",
                        "--promote-status",
                        "verified",
                    ]
                ),
                0,
            )
            self.assertEqual(
                eos_continuity.main(
                    [
                        "checkpoint",
                        "--repo",
                        str(device),
                        "--expected-integrity",
                        old_sha,
                        "--summary",
                        "Stale second writer",
                    ]
                ),
                2,
            )

    def test_windows_cmd_hooks_protojson_contracts_and_guards(self) -> None:
        write_cmd = self.hooks_cfg["eos-branch-and-safety-guard"]["PreToolUse"][0]["hooks"][0]["command"]
        shell_cmd = self.hooks_cfg["eos-branch-and-safety-guard"]["PreToolUse"][1]["hooks"][0]["command"]
        session_cmd = self.hooks_cfg["eos-continuity-session-hook"]["SessionStart"][0]["command"]
        preinv_cmd = self.hooks_cfg["eos-continuity-session-hook"]["PreInvocation"][0]["command"]

        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "hook-target"
            scratch = Path(tmp) / "artifacts"
            _init_temp_git_repo(repo, "hook-target")
            eos_continuity.main(["init", "--repo", str(repo)])
            # Acquire branch/ownedPaths lock for agent-a on main -> app.py only.
            eos_continuity.main(
                [
                    "checkpoint",
                    "--repo",
                    str(repo),
                    "--summary",
                    "Locked main",
                    "--owner",
                    "agent-a",
                    "--owned-path",
                    "app.py",
                    "--interrupted-step",
                    "step-1",
                    "--pending-step",
                    "step-2",
                ]
            )

            # 1. Cross-project contamination: external repo trying to write inside PLUGIN_ROOT -> deny.
            res_plugin = _run_hook_cmd(
                write_cmd,
                {
                    "hookEventName": "PreToolUse",
                    "cwd": str(repo),
                    "workspacePaths": [str(repo)],
                    "artifactDirectoryPath": str(scratch),
                    "toolCall": {"id": "t1", "name": "write_file", "args": {"Path": str(ROOT / "README.md")}},
                },
            )
            self.assertEqual(res_plugin["decision"], "deny")

            # 2. Traversal outside workspace -> deny.
            res_trav = _run_hook_cmd(
                write_cmd,
                {
                    "hookEventName": "PreToolUse",
                    "cwd": str(repo),
                    "workspacePaths": [str(repo)],
                    "artifactDirectoryPath": str(scratch),
                    "toolCall": {"id": "t2", "name": "edit_file", "args": {"Path": "../outside.txt"}},
                },
            )
            self.assertEqual(res_trav["decision"], "deny")

            # 3. Write outside locked branchOwnership.ownedPaths -> deny; inside ownedPaths -> allow.
            res_unowned = _run_hook_cmd(
                write_cmd,
                {
                    "hookEventName": "PreToolUse",
                    "cwd": str(repo),
                    "workspacePaths": [str(repo)],
                    "artifactDirectoryPath": str(scratch),
                    "toolCall": {"id": "t3", "name": "edit_file", "args": {"Path": str(repo / "other.py")}},
                },
            )
            self.assertEqual(res_unowned["decision"], "deny")

            res_owned = _run_hook_cmd(
                write_cmd,
                {
                    "hookEventName": "PreToolUse",
                    "cwd": str(repo),
                    "workspacePaths": [str(repo)],
                    "artifactDirectoryPath": str(scratch),
                    "toolCall": {"id": "t4", "name": "edit_file", "args": {"Path": str(repo / "app.py")}},
                },
            )
            self.assertEqual(res_owned["decision"], "allow")

            # 4. Command safety: force-push -> deny; plain push -> force_ask; python test -> allow.
            res_force = _run_hook_cmd(
                shell_cmd,
                {"toolCall": {"id": "c1", "name": "run_command", "args": {"CommandLine": "git push --force origin main"}}},
            )
            self.assertEqual(res_force["decision"], "deny")

            res_push = _run_hook_cmd(
                shell_cmd,
                {"toolCall": {"id": "c2", "name": "run_command", "args": {"CommandLine": "git push origin main"}}},
            )
            self.assertEqual(res_push["decision"], "force_ask")

            res_py = _run_hook_cmd(
                shell_cmd,
                {"toolCall": {"id": "c3", "name": "run_command", "args": {"CommandLine": "python test_app.py"}}},
            )
            self.assertEqual(res_py["decision"], "allow")

            # 5. SessionStart and debounced PreInvocation protojson output.
            sess = _run_hook_cmd(
                session_cmd,
                {"hookEventName": "SessionStart", "workspacePaths": [str(repo)], "cwd": str(repo)},
            )
            self.assertIn("INTERRUPTED=", sess["injectSteps"][0]["systemMessage"]["systemMessage"])

            pre0 = _run_hook_cmd(
                preinv_cmd,
                {
                    "hookEventName": "PreInvocation",
                    "conversationId": "conv-1",
                    "invocationNum": 0,
                    "workspacePaths": [str(repo)],
                    "artifactDirectoryPath": str(scratch),
                },
            )
            self.assertIn("injectSteps", pre0)
            self.assertEqual(set(pre0.keys()), {"injectSteps", "terminationBehavior"})

            # Second call with same conversationId + unchanged state must debounce to {}.
            pre_dup = _run_hook_cmd(
                preinv_cmd,
                {
                    "hookEventName": "PreInvocation",
                    "conversationId": "conv-1",
                    "invocationNum": 0,
                    "workspacePaths": [str(repo)],
                    "artifactDirectoryPath": str(scratch),
                },
            )
            self.assertEqual(pre_dup, {})

    def test_cross_environment_interruption_recovery_drill(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            clone_a = Path(tmp) / "workstation-a"
            _init_temp_git_repo(clone_a, "portable-app", "https://github.com/example/portable-app")

            # Workstation A initializes, runs tests, records an interrupted operation, and commits.
            eos_continuity.main(["init", "--repo", str(clone_a), "--repo-id", "example/portable-app"])
            _git(clone_a, "add", "-A")
            _git(clone_a, "commit", "-m", "add continuity v2")
            eos_continuity.main(
                [
                    "checkpoint",
                    "--repo",
                    str(clone_a),
                    "--expected-repo-id",
                    "example/portable-app",
                    "--summary",
                    "Halfway through payment integration",
                    "--verify-cmd",
                    "python test_app.py",
                    "--promote-status",
                    "verified",
                    "--interrupted-step",
                    "Implemented core module and verified tests",
                    "--pending-step",
                    "Wire CLI entrypoint",
                    "--pending-step",
                    "Run final acceptance audit",
                    "--next-action",
                    "Resume wiring CLI entrypoint in Clone B",
                ]
            )
            _git(clone_a, "add", "CONTINUATION_STATE.json")
            _git(clone_a, "commit", "-m", "checkpoint interrupted state")

            # Simulate a separate clean checkout / Workstation B without spawning MSYS2 sh.exe.
            clone_b = Path(tmp) / "workstation-b"
            shutil.copytree(clone_a, clone_b)
            rec_b = eos_continuity.reconcile_state(clone_b, expected_repo_id="example/portable-app")
            self.assertTrue(rec_b["integrityValid"])
            self.assertEqual(rec_b["verificationFreshness"], "fresh")
            self.assertIsNotNone(rec_b["interruptedOperation"])
            self.assertEqual(rec_b["interruptedOperation"]["lastSafeStep"], "Implemented core module and verified tests")
            self.assertEqual(rec_b["interruptedOperation"]["pendingSteps"], ["Wire CLI entrypoint", "Run final acceptance audit"])

            # Clear interruption on Workstation B after completing recovery verification.
            self.assertEqual(
                eos_continuity.main(
                    [
                        "checkpoint",
                        "--repo",
                        str(clone_b),
                        "--expected-repo-id",
                        "example/portable-app",
                        "--expected-integrity",
                        rec_b["canonicalSha256"],
                        "--summary",
                        "Resumed and finished CLI wiring",
                        "--verify-cmd",
                        "python test_app.py",
                        "--promote-status",
                        "verified",
                        "--clear-interruption",
                    ]
                ),
                0,
            )
            final_b = eos_continuity.reconcile_state(clone_b)
            self.assertIsNone(final_b["interruptedOperation"])
            self.assertEqual(final_b["verificationFreshness"], "fresh")

    def test_context_budget_audit_within_limits(self) -> None:
        agents_bytes = (ROOT / "AGENTS.md").read_bytes()
        rules_bytes = (ROOT / "rules" / "AGENTS.md").read_bytes()
        self.assertLessEqual(len(agents_bytes), 24_000)
        self.assertLessEqual(len(rules_bytes), 8_000)
        self.assertLessEqual(len(agents_bytes) + len(rules_bytes), 24_000)

        # Measure frontmatter size of all progressive-disclosure skills under skills/*/SKILL.md.
        fm_total = 0
        for skill_md in sorted((ROOT / "skills").glob("*/SKILL.md")):
            text = skill_md.read_text(encoding="utf-8")
            fm_block = text.split("---", 2)[1]
            fm_total += len(fm_block.encode("utf-8"))
        self.assertLessEqual(fm_total, 4_000)


if __name__ == "__main__":
    unittest.main()
