"""Isolated fixture tests for Engineering-OS runtime payload completeness and reversible rollback."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import eos_install_helper  # noqa: E402


def _run_helper(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "eos_install_helper.py"), *args],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )


class PhaseE6InstallRollbackTests(unittest.TestCase):
    """Verifies runtime payload completeness (including workflows/) and prior-install restoration on rollback."""

    def test_runtime_payload_includes_workflows_and_all_runtime_dependencies(self) -> None:
        inv = _run_helper("inventory", "--source", str(ROOT))
        self.assertEqual(inv.returncode, 0, inv.stderr)
        inv_data = json.loads(inv.stdout)
        self.assertIn("workflows/", inv_data["includedEntries"])
        self.assertIn("README.md", inv_data["includedEntries"])
        self.assertEqual(inv_data["requiredPathsVerified"], len(eos_install_helper.REQUIRED_RUNTIME_PATHS))

        with tempfile.TemporaryDirectory() as tmp:
            cfg_root = Path(tmp) / "fake-gemini-config"
            backup_dir = Path(tmp) / "backup-1"
            inst = _run_helper(
                "install",
                "--source", str(ROOT),
                "--config-root", str(cfg_root),
                "--backup-dir", str(backup_dir),
            )
            self.assertEqual(inst.returncode, 0, inst.stderr)
            inst_data = json.loads(inst.stdout)
            installed_dir = Path(inst_data["installedPath"])
            self.assertEqual(
                inst_data["workflowsPresent"],
                [
                    "acceptance_audit.py",
                    "discover_and_architect.py",
                    "e3_compat_probe.py",
                    "parallel_build_verify.py",
                ],
            )
            for rel in eos_install_helper.REQUIRED_RUNTIME_PATHS:
                self.assertTrue((installed_dir / rel).is_file(), f"Missing installed runtime file: {rel}")
            for excluded in eos_install_helper.EXCLUDED_REPO_ENTRIES:
                self.assertFalse((installed_dir / excluded).exists(), f"Excluded repo entry leaked: {excluded}")

            # Verify installed CLI tools execute cleanly from the installed location.
            route_proc = subprocess.run(
                [
                    sys.executable,
                    str(installed_dir / "skills" / "engineering-router" / "scripts" / "resolve_route.py"),
                    "--prompt",
                    "Build a React and Postgres dashboard with tests",
                    "--format",
                    "json",
                ],
                cwd=str(tmp),
                capture_output=True,
                text=True,
                check=False,
                timeout=15,
            )
            self.assertEqual(route_proc.returncode, 0, route_proc.stderr)
            route_json = json.loads(route_proc.stdout)
            self.assertIn("matchedIntents", route_json)

    def test_rollback_restores_previous_engineering_os_installation_and_preserves_siblings(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg_root = Path(tmp) / "fake-gemini-config"
            plugins_dir = cfg_root / "plugins"
            prior_eos = plugins_dir / "engineering-os"
            sibling = plugins_dir / "superpowers"
            backup_dir = Path(tmp) / "backup-prior"

            # Populate fake global config with config.json, a sibling plugin, and prior v0.5.0 engineering-os.
            cfg_root.mkdir(parents=True, exist_ok=True)
            original_cfg = json.dumps({"plugins": {"engineering-os": {"enabled": True}}}, indent=2) + "\n"
            (cfg_root / "config.json").write_text(original_cfg, encoding="utf-8")

            sibling.mkdir(parents=True, exist_ok=True)
            sibling_manifest = '{"name": "superpowers", "version": "7.0.2"}\n'
            (sibling / "plugin.json").write_text(sibling_manifest, encoding="utf-8")

            prior_eos.mkdir(parents=True, exist_ok=True)
            prior_manifest = '{"name": "engineering-os", "version": "0.5.0"}\n'
            (prior_eos / "plugin.json").write_text(prior_manifest, encoding="utf-8")
            (prior_eos / "custom-legacy.txt").write_text("legacy-payload-v0.5.0\n", encoding="utf-8")

            # Install new v0.6.2 payload over prior v0.5.0 installation.
            inst = _run_helper(
                "install",
                "--source", str(ROOT),
                "--config-root", str(cfg_root),
                "--backup-dir", str(backup_dir),
            )
            self.assertEqual(inst.returncode, 0, inst.stderr)
            inst_data = json.loads(inst.stdout)
            self.assertTrue(inst_data["hadPriorInstall"])
            self.assertTrue((prior_eos / "workflows" / "acceptance_audit.py").is_file())
            self.assertFalse((prior_eos / "custom-legacy.txt").exists())

            # Mutate config.json post-install to verify rollback restores config.json too.
            (cfg_root / "config.json").write_text('{"mutated": true}\n', encoding="utf-8")

            # Rollback MUST restore the previous v0.5.0 installation (NOT leave directory deleted!).
            rb = _run_helper(
                "rollback",
                "--config-root", str(cfg_root),
                "--backup-dir", str(backup_dir),
            )
            self.assertEqual(rb.returncode, 0, rb.stderr)
            rb_data = json.loads(rb.stdout)
            self.assertTrue(rb_data["restoredPriorInstall"])
            self.assertTrue(rb_data["restoredConfigJson"])
            self.assertTrue(rb_data["pluginPresentAfterRollback"])
            self.assertEqual((prior_eos / "plugin.json").read_text(encoding="utf-8"), prior_manifest)
            self.assertEqual((prior_eos / "custom-legacy.txt").read_text(encoding="utf-8"), "legacy-payload-v0.5.0\n")
            self.assertFalse((prior_eos / "workflows").exists())
            self.assertEqual((cfg_root / "config.json").read_text(encoding="utf-8"), original_cfg)
            self.assertEqual((sibling / "plugin.json").read_text(encoding="utf-8"), sibling_manifest)

    def test_rollback_clean_uninstall_when_no_prior_install_existed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg_root = Path(tmp) / "fresh-gemini-config"
            sibling = cfg_root / "plugins" / "parallel"
            sibling.mkdir(parents=True, exist_ok=True)
            (sibling / "plugin.json").write_text('{"name": "parallel"}\n', encoding="utf-8")
            (cfg_root / "config.json").write_text('{"plugins": {}}\n', encoding="utf-8")
            backup_dir = Path(tmp) / "backup-fresh"

            inst = _run_helper(
                "install",
                "--source", str(ROOT),
                "--config-root", str(cfg_root),
                "--backup-dir", str(backup_dir),
            )
            self.assertEqual(inst.returncode, 0, inst.stderr)
            self.assertFalse(json.loads(inst.stdout)["hadPriorInstall"])
            self.assertTrue((cfg_root / "plugins" / "engineering-os" / "workflows").is_dir())

            rb = _run_helper(
                "rollback",
                "--config-root", str(cfg_root),
                "--backup-dir", str(backup_dir),
            )
            self.assertEqual(rb.returncode, 0, rb.stderr)
            rb_data = json.loads(rb.stdout)
            self.assertFalse(rb_data["restoredPriorInstall"])
            self.assertFalse(rb_data["pluginPresentAfterRollback"])
            self.assertFalse((cfg_root / "plugins" / "engineering-os").exists())
            self.assertTrue((sibling / "plugin.json").is_file())

    def test_global_config_safety_guard_requires_explicit_confirmation(self) -> None:
        real_global = Path.home() / ".gemini" / "config"
        with tempfile.TemporaryDirectory() as tmp:
            rej = _run_helper(
                "backup",
                "--config-root", str(real_global),
                "--backup-dir", str(Path(tmp) / "b"),
            )
            self.assertEqual(rej.returncode, 2)
            self.assertIn("--confirm-global-install", rej.stderr)

    def test_stage_and_verify_backup_subcommands(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            staged = Path(tmp) / "staged-eos"
            st = _run_helper("stage", "--source", str(ROOT), "--dest", str(staged))
            self.assertEqual(st.returncode, 0, st.stderr)
            st_data = json.loads(st.stdout)
            self.assertEqual(st_data["requiredPathsVerified"], len(eos_install_helper.REQUIRED_RUNTIME_PATHS))
            self.assertEqual(
                st_data["workflowsPresent"],
                ["acceptance_audit.py", "discover_and_architect.py", "e3_compat_probe.py", "parallel_build_verify.py"],
            )
            self.assertTrue((staged / "workflows" / "acceptance_audit.py").is_file())
            self.assertFalse((staged / ".git").exists())

            cfg_root = Path(tmp) / "cfg"
            prior_eos = cfg_root / "plugins" / "engineering-os"
            prior_eos.mkdir(parents=True, exist_ok=True)
            (prior_eos / "plugin.json").write_text('{"name":"engineering-os","version":"0.5.0"}\n', encoding="utf-8")
            (cfg_root / "config.json").write_text('{"plugins":{}}\n', encoding="utf-8")

            backup_dir = Path(tmp) / "bak"
            bk = _run_helper("backup", "--config-root", str(cfg_root), "--backup-dir", str(backup_dir))
            self.assertEqual(bk.returncode, 0, bk.stderr)
            vb = _run_helper("verify-backup", "--backup-dir", str(backup_dir))
            self.assertEqual(vb.returncode, 0, vb.stderr)
            vb_data = json.loads(vb.stdout)
            self.assertTrue(vb_data["ok"])
            self.assertTrue(vb_data["hadPriorInstall"])
            self.assertTrue(vb_data["hadConfigJson"])
            self.assertEqual(vb_data["priorFilesVerified"], 1)

    def test_rollback_aborts_without_destroying_current_install_when_backup_corrupted(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg_root = Path(tmp) / "cfg"
            prior_eos = cfg_root / "plugins" / "engineering-os"
            prior_eos.mkdir(parents=True, exist_ok=True)
            (prior_eos / "plugin.json").write_text('{"name":"engineering-os","version":"0.5.0"}\n', encoding="utf-8")
            (cfg_root / "config.json").write_text('{"plugins":{}}\n', encoding="utf-8")
            backup_dir = Path(tmp) / "bak-corrupt"

            inst = _run_helper("install", "--source", str(ROOT), "--config-root", str(cfg_root), "--backup-dir", str(backup_dir))
            self.assertEqual(inst.returncode, 0, inst.stderr)
            self.assertTrue((prior_eos / "workflows" / "acceptance_audit.py").is_file())

            # Corrupt backed-up prior plugin payload.
            (backup_dir / "engineering-os" / "plugin.json").write_text('{"corrupted":true}\n', encoding="utf-8")
            rb = _run_helper("rollback", "--config-root", str(cfg_root), "--backup-dir", str(backup_dir))
            self.assertEqual(rb.returncode, 2)
            self.assertIn("SHA-256 verification failed", rb.stderr)
            # Current working v0.6.2 installation MUST remain intact!
            self.assertTrue((prior_eos / "workflows" / "acceptance_audit.py").is_file())
            self.assertEqual((cfg_root / "config.json").read_text(encoding="utf-8"), '{"plugins":{}}\n')

    def test_failed_install_swap_preserves_existing_working_installation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg_root = Path(tmp) / "cfg"
            prior_eos = cfg_root / "plugins" / "engineering-os"
            prior_eos.mkdir(parents=True, exist_ok=True)
            prior_manifest = '{"name": "engineering-os", "version": "0.5.0"}\n'
            (prior_eos / "plugin.json").write_text(prior_manifest, encoding="utf-8")
            (prior_eos / "custom-legacy.txt").write_text("legacy-payload-v0.5.0\n", encoding="utf-8")
            backup_dir = Path(tmp) / "bak-swap-fail"

            real_rename = eos_install_helper.os.rename
            calls = 0

            def flaky_rename(src: str, dst: str) -> None:
                nonlocal calls
                calls += 1
                if calls == 2:
                    raise OSError("simulated swap failure")
                real_rename(src, dst)

            ns = Namespace(
                source=str(ROOT),
                config_root=str(cfg_root),
                backup_dir=str(backup_dir),
                confirm_global_install=False,
            )
            with mock.patch("eos_install_helper.os.rename", side_effect=flaky_rename):
                with self.assertRaisesRegex(OSError, "simulated swap failure"):
                    eos_install_helper.cmd_install(ns)

            self.assertEqual((prior_eos / "plugin.json").read_text(encoding="utf-8"), prior_manifest)
            self.assertEqual((prior_eos / "custom-legacy.txt").read_text(encoding="utf-8"), "legacy-payload-v0.5.0\n")
            self.assertFalse((prior_eos / "workflows").exists())


if __name__ == "__main__":
    unittest.main()
