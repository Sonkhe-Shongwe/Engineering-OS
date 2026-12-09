"""Windows-native reversible Engineering-OS plugin installation, backup, and rollback helper.

Enforces complete runtime payload staging (including workflows/ and README.md),
exclusion of repository-only files, sibling plugin preservation, and full restoration
of any prior Engineering-OS installation during rollback.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any

PLUGIN_DIR_NAME = "engineering-os"
RUNTIME_PAYLOAD_FILES = ("plugin.json", "README.md", "hooks.json")
RUNTIME_PAYLOAD_DIRS = (
    "assets",
    "rules",
    "skills",
    "agents",
    "workflows",
    "hooks",
    "scripts",
    "schemas",
)
EXCLUDED_REPO_ENTRIES = (
    ".git",
    ".eos",
    "tests",
    "docs",
    "AGENTS.md",
    "START_HERE.md",
    "CONTINUATION_STATE.json",
    ".gitignore",
)
REQUIRED_RUNTIME_PATHS = (
    "plugin.json",
    "README.md",
    "hooks.json",
    "assets/logo.svg",
    "rules/AGENTS.md",
    "skills/engineering-router/SKILL.md",
    "skills/engineering-router/references/routing-matrix.json",
    "skills/engineering-router/references/fallback-playbooks.md",
    "skills/engineering-router/scripts/resolve_route.py",
    "skills/eos-init/SKILL.md",
    "skills/eos-continue/SKILL.md",
    "skills/eos-checkpoint/SKILL.md",
    "skills/eos-status/SKILL.md",
    "skills/eos-handover/SKILL.md",
    "skills/eos-audit/SKILL.md",
    "agents/product-researcher.md",
    "agents/requirements-engineer.md",
    "agents/system-architect.md",
    "agents/software-implementer.md",
    "agents/ui-design-engineer.md",
    "agents/security-integration-reviewer.md",
    "agents/acceptance-auditor.md",
    "workflows/e3_compat_probe.py",
    "workflows/discover_and_architect.py",
    "workflows/parallel_build_verify.py",
    "workflows/acceptance_audit.py",
    "hooks/eos_hook_handler.py",
    "scripts/eos_continuity.py",
    "scripts/eos_handover.py",
    "scripts/eos_install_helper.py",
    "schemas/continuation-state.schema.json",
    "schemas/handover-packet.schema.json",
    "schemas/routing-matrix.schema.json",
    "schemas/agent-frontmatter.schema.json",
    "schemas/workflow-output.schema.json",
)


def _hash_tree(root: Path) -> dict[str, str]:
    """Return sorted repo-relative POSIX path -> SHA-256 hex digest for all files under root."""
    manifest: dict[str, str] = {}
    if not root.is_dir():
        return manifest
    for cur_str, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d != "__pycache__")
        cur_path = Path(cur_str)
        for fname in sorted(files):
            if fname.endswith((".pyc", ".pyo")):
                continue
            fpath = cur_path / fname
            rel = fpath.relative_to(root).as_posix()
            manifest[rel] = hashlib.sha256(fpath.read_bytes()).hexdigest()
    return manifest


def _is_under_real_global_config(config_root: Path) -> bool:
    real_global = os.path.normcase(os.path.realpath(str(Path.home() / ".gemini" / "config")))
    target = os.path.normcase(os.path.realpath(str(config_root)))
    return target == real_global or target.startswith(real_global + os.sep)


def _enforce_global_guard(config_root: Path, confirm_global_install: bool) -> None:
    if _is_under_real_global_config(config_root) and not confirm_global_install:
        raise PermissionError(
            "Refusing to mutate global ~/.gemini/config without explicit --confirm-global-install approval flag"
        )


def _list_sibling_plugins(plugins_dir: Path) -> dict[str, dict[str, str]]:
    if not plugins_dir.is_dir():
        return {}
    siblings: dict[str, dict[str, str]] = {}
    for entry in sorted(plugins_dir.iterdir()):
        if entry.name == PLUGIN_DIR_NAME or not entry.is_dir():
            continue
        siblings[entry.name] = _hash_tree(entry)
    return siblings


def verify_runtime_source(source: Path) -> dict[str, Any]:
    """Verify source repository contains every required runtime payload entry."""
    missing = [rel for rel in REQUIRED_RUNTIME_PATHS if not (source / rel).is_file()]
    if missing:
        raise FileNotFoundError(f"Source repository missing required runtime payload files: {missing}")

    file_count = 0
    included_entries: list[str] = []
    for fname in RUNTIME_PAYLOAD_FILES:
        if (source / fname).is_file():
            included_entries.append(fname)
            file_count += 1
    for dname in RUNTIME_PAYLOAD_DIRS:
        dpath = source / dname
        if dpath.is_dir():
            included_entries.append(f"{dname}/")
            file_count += len(_hash_tree(dpath))

    return {
        "sourceRoot": str(source),
        "includedEntries": included_entries,
        "excludedRepoEntries": list(EXCLUDED_REPO_ENTRIES),
        "requiredPathsVerified": len(REQUIRED_RUNTIME_PATHS),
        "totalRuntimeFiles": file_count,
    }


def cmd_inventory(args: argparse.Namespace) -> dict[str, Any]:
    source = Path(args.source).resolve()
    info = verify_runtime_source(source)
    return {"action": "inventory", "ok": True, **info}


def _verify_backup_integrity(backup_dir: Path) -> dict[str, Any]:
    """Verify backup-manifest.json and all backed-up artifacts match recorded SHA-256 hashes."""
    manifest_path = backup_dir / "backup-manifest.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Missing backup-manifest.json in {backup_dir}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    if manifest.get("hadPriorInstall"):
        backup_plugin = backup_dir / PLUGIN_DIR_NAME
        if not backup_plugin.is_dir():
            raise FileNotFoundError(f"Backup recorded hadPriorInstall=true but missing {backup_plugin}")
        actual_tree = _hash_tree(backup_plugin)
        expected_tree = manifest.get("priorPluginManifest", {})
        if actual_tree != expected_tree:
            raise RuntimeError(
                f"Backup plugin SHA-256 verification failed: expected {len(expected_tree)} files, got {len(actual_tree)}"
            )

    if manifest.get("hadConfigJson"):
        backup_cfg = backup_dir / "config.json"
        if not backup_cfg.is_file():
            raise FileNotFoundError(f"Backup recorded hadConfigJson=true but missing {backup_cfg}")
        actual_cfg_sha = hashlib.sha256(backup_cfg.read_bytes()).hexdigest()
        if actual_cfg_sha != manifest.get("configJsonSha256"):
            raise RuntimeError("Backup config.json SHA-256 verification failed")

    return manifest


def _perform_backup(config_root: Path, backup_dir: Path) -> dict[str, Any]:
    plugins_dir = config_root / "plugins"
    target_plugin = plugins_dir / PLUGIN_DIR_NAME
    config_json = config_root / "config.json"

    if backup_dir.exists() and any(backup_dir.iterdir()):
        raise FileExistsError(f"Backup directory already exists and is non-empty: {backup_dir}")
    backup_dir.mkdir(parents=True, exist_ok=True)

    had_config = config_json.is_file()
    if had_config:
        shutil.copy2(config_json, backup_dir / "config.json")

    had_prior = target_plugin.exists()
    prior_manifest: dict[str, str] = {}
    if had_prior:
        prior_manifest = _hash_tree(target_plugin)
        shutil.copytree(target_plugin, backup_dir / PLUGIN_DIR_NAME, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo"))

    siblings = _list_sibling_plugins(plugins_dir)
    manifest = {
        "schemaVersion": "1.0.0",
        "pluginDirName": PLUGIN_DIR_NAME,
        "configRoot": str(config_root),
        "hadConfigJson": had_config,
        "configJsonSha256": hashlib.sha256(config_json.read_bytes()).hexdigest() if had_config else None,
        "hadPriorInstall": had_prior,
        "priorPluginManifest": prior_manifest,
        "siblingPlugins": sorted(siblings.keys()),
        "siblingPluginHashes": siblings,
    }
    (backup_dir / "backup-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return _verify_backup_integrity(backup_dir)


def cmd_backup(args: argparse.Namespace) -> dict[str, Any]:
    config_root = Path(args.config_root).resolve()
    backup_dir = Path(args.backup_dir).resolve()
    _enforce_global_guard(config_root, args.confirm_global_install)
    manifest = _perform_backup(config_root, backup_dir)
    return {"action": "backup", "ok": True, "backupDir": str(backup_dir), **manifest}


def cmd_verify_backup(args: argparse.Namespace) -> dict[str, Any]:
    backup_dir = Path(args.backup_dir).resolve()
    manifest = _verify_backup_integrity(backup_dir)
    return {
        "action": "verify-backup",
        "ok": True,
        "backupDir": str(backup_dir),
        "hadPriorInstall": bool(manifest.get("hadPriorInstall")),
        "hadConfigJson": bool(manifest.get("hadConfigJson")),
        "priorFilesVerified": len(manifest.get("priorPluginManifest", {})),
        "siblingPlugins": manifest.get("siblingPlugins", []),
    }


def _copy_runtime_payload(source: Path, dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    for fname in RUNTIME_PAYLOAD_FILES:
        src_file = source / fname
        if src_file.is_file():
            shutil.copy2(src_file, dest / fname)
    for dname in RUNTIME_PAYLOAD_DIRS:
        src_dir = source / dname
        if src_dir.is_dir():
            shutil.copytree(src_dir, dest / dname, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo"))


def cmd_stage(args: argparse.Namespace) -> dict[str, Any]:
    source = Path(args.source).resolve()
    dest = Path(args.dest).resolve()
    inv = verify_runtime_source(source)
    if dest.exists() and any(dest.iterdir()):
        raise FileExistsError(f"Staging destination already exists and is non-empty: {dest}")
    _copy_runtime_payload(source, dest)
    missing_staged = [rel for rel in REQUIRED_RUNTIME_PATHS if not (dest / rel).is_file()]
    if missing_staged:
        raise RuntimeError(f"Staged payload missing required files: {missing_staged}")
    leaked_excluded = [entry for entry in EXCLUDED_REPO_ENTRIES if (dest / entry).exists()]
    if leaked_excluded:
        raise RuntimeError(f"Repository-only entries leaked into staged payload: {leaked_excluded}")
    staged_manifest = _hash_tree(dest)
    manifest_sha = hashlib.sha256(
        json.dumps(staged_manifest, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    return {
        "action": "stage",
        "ok": True,
        "stagedPath": str(dest),
        "filesCount": len(staged_manifest),
        "requiredPathsVerified": inv["requiredPathsVerified"],
        "workflowsPresent": sorted(p.name for p in (dest / "workflows").glob("*.py")),
        "manifestSha256": manifest_sha,
    }


def cmd_install(args: argparse.Namespace) -> dict[str, Any]:
    source = Path(args.source).resolve()
    config_root = Path(args.config_root).resolve()
    backup_dir = Path(args.backup_dir).resolve()
    _enforce_global_guard(config_root, args.confirm_global_install)

    inv = verify_runtime_source(source)
    backup_manifest = _perform_backup(config_root, backup_dir)

    plugins_dir = config_root / "plugins"
    plugins_dir.mkdir(parents=True, exist_ok=True)
    siblings_before = _list_sibling_plugins(plugins_dir)
    target_plugin = plugins_dir / PLUGIN_DIR_NAME

    stage_parent = Path(tempfile.mkdtemp(prefix="eos_stage_", dir=str(plugins_dir)))
    stage_dir = stage_parent / PLUGIN_DIR_NAME
    old_swap = stage_parent / f"{PLUGIN_DIR_NAME}.previous"
    moved_old = False
    try:
        _copy_runtime_payload(source, stage_dir)
        missing_staged = [rel for rel in REQUIRED_RUNTIME_PATHS if not (stage_dir / rel).is_file()]
        if missing_staged:
            raise RuntimeError(f"Staged payload missing required files: {missing_staged}")
        leaked_staged = [entry for entry in EXCLUDED_REPO_ENTRIES if (stage_dir / entry).exists()]
        if leaked_staged:
            raise RuntimeError(f"Repository-only entries leaked into staged payload: {leaked_staged}")
        staged_manifest = _hash_tree(stage_dir)

        if target_plugin.exists():
            os.rename(str(target_plugin), str(old_swap))
            moved_old = True
        os.rename(str(stage_dir), str(target_plugin))

        installed_manifest = _hash_tree(target_plugin)
        if installed_manifest != staged_manifest:
            raise RuntimeError("Installed payload SHA-256 mismatch after swap")
        siblings_after = {
            k: v for k, v in _list_sibling_plugins(plugins_dir).items() if k != stage_parent.name
        }
        if siblings_before != siblings_after:
            raise RuntimeError("Sibling plugin integrity mismatch detected after install")
        leaked_excluded = [entry for entry in EXCLUDED_REPO_ENTRIES if (target_plugin / entry).exists()]
        if leaked_excluded:
            raise RuntimeError(f"Repository-only entries leaked into installed payload: {leaked_excluded}")
    except Exception:
        if moved_old:
            if target_plugin.exists():
                shutil.rmtree(target_plugin, ignore_errors=True)
            if old_swap.exists():
                os.rename(str(old_swap), str(target_plugin))
        raise
    finally:
        if stage_parent.exists():
            shutil.rmtree(stage_parent, ignore_errors=True)

    return {
        "action": "install",
        "ok": True,
        "installedPath": str(target_plugin),
        "backupDir": str(backup_dir),
        "hadPriorInstall": backup_manifest["hadPriorInstall"],
        "installedFilesCount": len(installed_manifest),
        "workflowsPresent": sorted(p.name for p in (target_plugin / "workflows").glob("*.py")),
        "siblingPluginsPreserved": sorted(siblings_after.keys()),
        "totalRuntimeFilesExpected": inv["totalRuntimeFiles"],
    }


def cmd_rollback(args: argparse.Namespace) -> dict[str, Any]:
    config_root = Path(args.config_root).resolve()
    backup_dir = Path(args.backup_dir).resolve()
    _enforce_global_guard(config_root, args.confirm_global_install)

    # Validate backup completeness and hashes BEFORE mutating any live state.
    manifest = _verify_backup_integrity(backup_dir)

    plugins_dir = config_root / "plugins"
    plugins_dir.mkdir(parents=True, exist_ok=True)
    siblings_before = _list_sibling_plugins(plugins_dir)
    target_plugin = plugins_dir / PLUGIN_DIR_NAME

    stage_parent = Path(tempfile.mkdtemp(prefix="eos_rollback_", dir=str(plugins_dir)))
    restore_stage = stage_parent / PLUGIN_DIR_NAME
    old_swap = stage_parent / f"{PLUGIN_DIR_NAME}.current"
    moved_current = False
    restored_prior = False
    restored_config = False
    try:
        if manifest.get("hadPriorInstall"):
            shutil.copytree(
                backup_dir / PLUGIN_DIR_NAME,
                restore_stage,
                ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo"),
            )
            if _hash_tree(restore_stage) != manifest.get("priorPluginManifest", {}):
                raise RuntimeError("Staged prior plugin manifest SHA-256 mismatch before swap")

        if target_plugin.exists():
            os.rename(str(target_plugin), str(old_swap))
            moved_current = True

        if manifest.get("hadPriorInstall"):
            os.rename(str(restore_stage), str(target_plugin))
            if _hash_tree(target_plugin) != manifest.get("priorPluginManifest", {}):
                raise RuntimeError("Restored prior plugin manifest SHA-256 mismatch")
            restored_prior = True

        config_json = config_root / "config.json"
        if manifest.get("hadConfigJson"):
            backup_cfg = backup_dir / "config.json"
            expected_cfg_sha = manifest.get("configJsonSha256")
            current_cfg_sha = hashlib.sha256(config_json.read_bytes()).hexdigest() if config_json.is_file() else None
            if current_cfg_sha != expected_cfg_sha:
                tmp_cfg = config_root / f".config.json.eos_restore_{os.getpid()}"
                shutil.copy2(backup_cfg, tmp_cfg)
                os.replace(str(tmp_cfg), str(config_json))
                if hashlib.sha256(config_json.read_bytes()).hexdigest() != expected_cfg_sha:
                    raise RuntimeError("Restored config.json SHA-256 mismatch")
            restored_config = True

        siblings_after = {
            k: v for k, v in _list_sibling_plugins(plugins_dir).items() if k != stage_parent.name
        }
        if siblings_before != siblings_after:
            raise RuntimeError("Sibling plugin integrity mismatch detected after rollback")
    except Exception:
        if moved_current:
            if target_plugin.exists():
                shutil.rmtree(target_plugin, ignore_errors=True)
            if old_swap.exists():
                os.rename(str(old_swap), str(target_plugin))
        raise
    finally:
        if stage_parent.exists():
            shutil.rmtree(stage_parent, ignore_errors=True)

    return {
        "action": "rollback",
        "ok": True,
        "configRoot": str(config_root),
        "backupDir": str(backup_dir),
        "restoredPriorInstall": restored_prior,
        "restoredConfigJson": restored_config,
        "pluginPresentAfterRollback": target_plugin.exists(),
        "siblingPluginsPreserved": sorted(siblings_after.keys()),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Engineering-OS Reversible Plugin Install & Rollback Helper")
    sub = parser.add_subparsers(dest="command", required=True)

    p_inv = sub.add_parser("inventory", help="Verify runtime payload inventory from source repo")
    p_inv.add_argument("--source", default=".")

    p_stage = sub.add_parser("stage", help="Stage clean runtime payload to an isolated directory")
    p_stage.add_argument("--source", default=".")
    p_stage.add_argument("--dest", required=True)

    p_vb = sub.add_parser("verify-backup", help="Verify backup manifest and SHA-256 hashes")
    p_vb.add_argument("--backup-dir", required=True)

    for name in ("backup", "rollback"):
        p = sub.add_parser(name, help=f"{name.capitalize()} plugin config state")
        p.add_argument("--config-root", required=True)
        p.add_argument("--backup-dir", required=True)
        p.add_argument("--confirm-global-install", action="store_true")

    p_inst = sub.add_parser("install", help="Backup and stage complete runtime plugin payload")
    p_inst.add_argument("--source", default=".")
    p_inst.add_argument("--config-root", required=True)
    p_inst.add_argument("--backup-dir", required=True)
    p_inst.add_argument("--confirm-global-install", action="store_true")

    parsed = parser.parse_args(argv)
    try:
        if parsed.command == "inventory":
            payload = cmd_inventory(parsed)
        elif parsed.command == "stage":
            payload = cmd_stage(parsed)
        elif parsed.command == "verify-backup":
            payload = cmd_verify_backup(parsed)
        elif parsed.command == "backup":
            payload = cmd_backup(parsed)
        elif parsed.command == "install":
            payload = cmd_install(parsed)
        else:
            payload = cmd_rollback(parsed)
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"ok": False, "error": f"{type(exc).__name__}: {exc}"}, indent=2), file=sys.stderr)
        return 2

    print(json.dumps(payload, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
