"""Windows-native Universal Continuation Protocol (v2.0.0) CLI and API for Engineering-OS.

Supports non-destructive existing-repository adoption, v1.0.0 -> v2.0.0 schema
migration, multi-project isolation, stale-evidence invalidation tied to sourceTreeSha256,
optimistic concurrency checks, atomic writes, and interruption recovery.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Iterator

FRAMEWORK_VERSION = "0.6.2"
MIN_COMPATIBLE_FRAMEWORK_VERSION = "0.5.0"
SCHEMA_VERSION = "2.0.0"
PLUGIN_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_STATE_FILE = "CONTINUATION_STATE.json"
HANDOVER_LEDGER_FILE = ".eos/handover-ledger.json"
HANDOVER_FILE_RE = re.compile(r"^\.eos/handovers/[A-Za-z0-9._-]+\.json$")
ACK_FILE_RE = re.compile(r"^\.eos/acknowledgements/[A-Za-z0-9._-]+\.json$")
SHA40_RE = re.compile(r"^[0-9a-f]{40}$")
LOCAL_LEAK_RE = re.compile(
    r"(?:[A-Za-z]:[/\\]+Users[/\\]+|file:///+[A-Za-z]:/|\.gemini[/\\]+antigravity[/\\]+brain[/\\]+|transcript(?:_full)?\.jsonl)",
    re.IGNORECASE,
)
GOVERNANCE_FILES = ("AGENTS.md", "GEMINI.md", "START_HERE.md", "CLAUDE.md")
TRIVIAL_NOOP_CMD_RE = re.compile(
    r"(?:^\s*(?:cmd\s+/c\s+)?echo\b|python(?:\.exe)?\s+-c\s+['\"]?(?:pass|True|None|exit\(0\)|sys\.exit\(0\))['\"]?\s*$)",
    re.IGNORECASE,
)


def _now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _parse_semver(ver: str) -> tuple[int, int, int]:
    parts = ver.strip().split(".")
    if len(parts) != 3 or not all(p.isdigit() for p in parts):
        raise ValueError(f"Invalid semver string: {ver!r}")
    return int(parts[0]), int(parts[1]), int(parts[2])


def canonical_sha256(state: dict[str, Any]) -> str:
    """Compute deterministic SHA-256 over state excluding the 'integrity' block."""
    payload = {k: v for k, v in state.items() if k != "integrity"}
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def sanitize_remote_url(raw_url: str | None) -> tuple[str | None, str | None]:
    """Strip embedded credentials and return (clean_url, canonical_identity_key)."""
    if not raw_url or not raw_url.strip():
        return None, None
    val = raw_url.strip()
    scp = re.match(r"^(?:[A-Za-z0-9_.-]+@)?([A-Za-z0-9.-]+):(.+)$", val)
    if scp and "://" not in val:
        host = scp.group(1).lower()
        path = scp.group(2).strip("/").removesuffix(".git")
        clean = f"https://{host}/{path}" if host == "github.com" else f"ssh://{host}/{path}"
        return clean, f"{host}/{path}".lower()

    no_cred = re.sub(r"^(https?|ssh)://[^/@]+@", r"\1://", val, flags=re.IGNORECASE)
    clean_no_git = no_cred.rstrip("/")
    if clean_no_git.lower().endswith(".git"):
        clean_no_git = clean_no_git[:-4]
    if clean_no_git.lower().startswith("ssh://github.com/"):
        clean_no_git = "https://github.com/" + clean_no_git[len("ssh://github.com/") :]
    key = re.sub(r"^(?:https?|ssh)://", "", clean_no_git, flags=re.IGNORECASE).strip("/").lower()
    return clean_no_git, key


def _normalize_remote_url(url: str | None) -> str | None:
    _, key = sanitize_remote_url(url)
    return key


def _infer_repo_id(repo: Path, remote_url: str | None, fallback_name: str) -> str:
    clean_url, key = sanitize_remote_url(remote_url)
    if key and key.startswith("github.com/"):
        slug = key[len("github.com/") :]
        if slug:
            return slug
    if clean_url and "github.com/" in clean_url:
        slug = clean_url.split("github.com/", 1)[1].strip("/")
        if slug:
            return slug
    return f"repo:{fallback_name or repo.name}"


@contextmanager
def _repo_state_lock(repo: Path, timeout_sec: float = 10.0) -> Iterator[None]:
    """Exclusive cross-process temp lock guarding read-compare-mutate-replace CAS updates."""
    repo_key = hashlib.sha256(os.path.normcase(os.path.realpath(str(repo))).encode("utf-8")).hexdigest()[:16]
    lock_path = Path(tempfile.gettempdir()) / f"eos_state_lock_{repo_key}.lock"
    deadline = time.monotonic() + timeout_sec
    acquired = False
    while True:
        try:
            fd = os.open(str(lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            try:
                os.write(fd, f"{os.getpid()}@{_now_iso()}\n".encode("utf-8"))
            finally:
                os.close(fd)
            acquired = True
            break
        except FileExistsError:
            if time.monotonic() >= deadline:
                raise TimeoutError(f"Timed out waiting for continuity state lock: {lock_path}")
            time.sleep(0.03)
    try:
        yield
    finally:
        if acquired and lock_path.exists():
            try:
                lock_path.unlink()
            except OSError:
                pass


def _run_git(repo: Path, args: list[str], timeout_sec: int = 15) -> subprocess.CompletedProcess[str]:
    safe_dir = repo.resolve().as_posix()
    cmd = ["git", "-c", f"safe.directory={safe_dir}", *args]
    return subprocess.run(
        cmd,
        cwd=str(repo),
        capture_output=True,
        text=True,
        check=False,
        timeout=timeout_sec,
    )


def is_continuity_metadata_path(rel_posix: str) -> bool:
    """Return True strictly for continuity/handover ledger metadata files (AUD-E5-02)."""
    norm = rel_posix.replace("\\", "/").strip("/")
    return bool(
        norm == DEFAULT_STATE_FILE
        or norm == HANDOVER_LEDGER_FILE
        or HANDOVER_FILE_RE.fullmatch(norm)
        or ACK_FILE_RE.fullmatch(norm)
    )


def _probe_live_remote_head(repo: Path, branch: str, timeout_sec: int = 15) -> tuple[str | None, str | None]:
    """Verify remote branch HEAD directly via `git ls-remote` (AUD-E5-03)."""
    ref = f"refs/heads/{branch}"
    try:
        proc = _run_git(repo, ["ls-remote", "--heads", "origin", ref], timeout_sec=timeout_sec)
    except subprocess.TimeoutExpired:
        return None, f"git ls-remote timed out after {timeout_sec}s"
    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout or f"exit={proc.returncode}").strip().splitlines()
        return None, err[-1][:200] if err else f"git ls-remote failed (exit={proc.returncode})"
    for line in proc.stdout.splitlines():
        parts = line.strip().split()
        if len(parts) >= 2 and SHA40_RE.fullmatch(parts[0]) and parts[1] == ref:
            return parts[0], None
    return None, f"Remote ref {ref!r} not returned by git ls-remote"


def _parse_porcelain_paths(porcelain_output: str) -> list[str]:
    """Extract repo-relative POSIX paths from `git status --porcelain` output."""
    paths: list[str] = []
    for line in porcelain_output.splitlines():
        if len(line) < 4:
            continue
        raw_path = line[3:].strip()
        if " -> " in raw_path:
            raw_path = raw_path.split(" -> ", 1)[1].strip()
        if raw_path.startswith('"') and raw_path.endswith('"') and len(raw_path) >= 2:
            raw_path = raw_path[1:-1]
        norm = raw_path.replace("\\", "/").strip("/")
        if norm:
            paths.append(norm)
    return paths


def inspect_git_state(
    repo: Path,
    live_remote_sha: str | None = None,
    *,
    verify_remote: bool = False,
) -> dict[str, Any]:
    """Read local, cached tracking-ref, and optionally live-probed Git metadata."""
    if not (repo / ".git").exists():
        return {
            "initialized": False,
            "branch": "main",
            "headSha": None,
            "treeHash": None,
            "dirty": False,
            "sourceDirty": False,
            "metadataDirty": False,
            "unpushedCommits": 0,
            "behindCommits": 0,
            "remoteName": None,
            "remoteUrl": None,
            "remoteHeadSha": None,
            "remoteSyncSource": "none",
            "remoteSyncState": "no_remote",
            "remoteProbeError": None,
            "synchronized": False,
        }

    head_proc = _run_git(repo, ["rev-parse", "HEAD"])
    head_sha = head_proc.stdout.strip() if head_proc.returncode == 0 else None
    tree_proc = _run_git(repo, ["rev-parse", "HEAD^{tree}"])
    tree_hash = tree_proc.stdout.strip() if tree_proc.returncode == 0 else None
    branch_proc = _run_git(repo, ["rev-parse", "--abbrev-ref", "HEAD"])
    branch = branch_proc.stdout.strip() if branch_proc.returncode == 0 and branch_proc.stdout.strip() else "main"
    status_proc = _run_git(repo, ["status", "--porcelain", "-uall"])
    if status_proc.returncode == 0:
        dirty_paths = _parse_porcelain_paths(status_proc.stdout)
        dirty = bool(dirty_paths or status_proc.stdout.strip())
        metadata_dirty = any(is_continuity_metadata_path(p) for p in dirty_paths)
        source_dirty = any(not is_continuity_metadata_path(p) for p in dirty_paths)
    else:
        dirty = True
        metadata_dirty = False
        source_dirty = True

    remote_proc = _run_git(repo, ["remote", "get-url", "origin"])
    raw_remote = remote_proc.stdout.strip() if remote_proc.returncode == 0 and remote_proc.stdout.strip() else None
    remote_url, _ = sanitize_remote_url(raw_remote)
    remote_name = "origin" if remote_url else None

    remote_head_sha: str | None = None
    unpushed = 0
    behind = 0
    sync_source = "none"
    sync_state = "no_remote"
    probe_error: str | None = None

    if verify_remote and remote_name:
        probed_sha, probe_error = _probe_live_remote_head(repo, branch)
        if probed_sha:
            sync_source = "live_remote_verified"
            remote_head_sha = probed_sha
            if head_sha == remote_head_sha:
                sync_state = "in_sync_live"
            else:
                lr_proc = _run_git(repo, ["rev-list", "--left-right", "--count", f"{remote_head_sha}...HEAD"])
                if lr_proc.returncode == 0 and lr_proc.stdout.strip():
                    parts = lr_proc.stdout.strip().split()
                    if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
                        behind, unpushed = int(parts[0]), int(parts[1])
                        if behind > 0 and unpushed > 0:
                            sync_state = "diverged"
                        elif unpushed > 0:
                            sync_state = "ahead"
                        elif behind > 0:
                            sync_state = "behind"
                        else:
                            sync_state = "in_sync_live"
                    else:
                        sync_state = "unknown"
                else:
                    sync_state = "unknown"
        else:
            sync_source = "remote_probe_failed"
            sync_state = "unknown"
    elif live_remote_sha:
        if not remote_name:
            raise ValueError("Cannot apply --live-remote-sha when repository has no origin remote")
        candidate_sha = live_remote_sha.strip()
        if not SHA40_RE.fullmatch(candidate_sha):
            raise ValueError(f"Malformed --live-remote-sha value {live_remote_sha!r}; expected 40-char lowercase hex SHA")
        # AUD-E5-03: caller-supplied SHA is an unverified hint and NEVER sets synchronized=True.
        sync_source = "caller_asserted_unverified"
        remote_head_sha = candidate_sha
        if head_sha == remote_head_sha:
            sync_state = "in_sync_caller_asserted"
        else:
            lr_proc = _run_git(repo, ["rev-list", "--left-right", "--count", f"{remote_head_sha}...HEAD"])
            if lr_proc.returncode == 0 and lr_proc.stdout.strip():
                parts = lr_proc.stdout.strip().split()
                if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
                    behind, unpushed = int(parts[0]), int(parts[1])
                    if behind > 0 and unpushed > 0:
                        sync_state = "diverged"
                    elif unpushed > 0:
                        sync_state = "ahead"
                    elif behind > 0:
                        sync_state = "behind"
                    else:
                        sync_state = "in_sync_caller_asserted"
                else:
                    sync_state = "unknown"
            else:
                sync_state = "unknown"
    elif remote_name:
        r_ref = f"refs/remotes/origin/{branch}"
        ref_proc = _run_git(repo, ["rev-parse", "--verify", r_ref])
        if ref_proc.returncode == 0:
            sync_source = "cached_tracking_ref"
            remote_head_sha = ref_proc.stdout.strip()
            lr_proc = _run_git(repo, ["rev-list", "--left-right", "--count", f"{r_ref}...HEAD"])
            if lr_proc.returncode == 0 and lr_proc.stdout.strip():
                parts = lr_proc.stdout.strip().split()
                if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
                    behind, unpushed = int(parts[0]), int(parts[1])
            if behind > 0 and unpushed > 0:
                sync_state = "diverged"
            elif unpushed > 0:
                sync_state = "ahead"
            elif behind > 0:
                sync_state = "behind"
            else:
                sync_state = "in_sync_cached"
        else:
            sync_source = "none"
            sync_state = "missing_tracking_ref"

    synchronized = bool(sync_source == "live_remote_verified" and sync_state == "in_sync_live" and not dirty)
    return {
        "initialized": True,
        "branch": branch,
        "headSha": head_sha,
        "treeHash": tree_hash,
        "dirty": dirty,
        "sourceDirty": source_dirty,
        "metadataDirty": metadata_dirty,
        "unpushedCommits": unpushed,
        "behindCommits": behind,
        "remoteName": remote_name,
        "remoteUrl": remote_url,
        "remoteHeadSha": remote_head_sha,
        "remoteSyncSource": sync_source,
        "remoteSyncState": sync_state,
        "remoteProbeError": probe_error,
        "synchronized": synchronized,
    }


def compute_source_tree_sha256(repo: Path) -> str:
    """Hash all workspace source files excluding CONTINUATION_STATE.json and whitelisted .eos continuity metadata."""
    skip_dirs = {".git", "__pycache__", ".venv", "node_modules"}
    rel_paths: list[str] = []
    if (repo / ".git").exists():
        ls_proc = _run_git(repo, ["ls-files", "-z", "--cached", "--others", "--exclude-standard"])
        if ls_proc.returncode == 0:
            for item in ls_proc.stdout.split("\x00"):
                norm = item.replace("\\", "/").strip("/")
                if not norm or is_continuity_metadata_path(norm):
                    continue
                parts = norm.split("/")
                if any(part in skip_dirs for part in parts) or norm.endswith((".pyc", ".pyo")):
                    continue
                if (repo / norm).is_file():
                    rel_paths.append(norm)
    if not rel_paths:
        for root_str, dirs, files in os.walk(repo):
            dirs[:] = sorted(d for d in dirs if d not in skip_dirs)
            root_path = Path(root_str)
            for fname in sorted(files):
                if fname.endswith((".pyc", ".pyo")):
                    continue
                fpath = root_path / fname
                rel = fpath.relative_to(repo).as_posix()
                if not is_continuity_metadata_path(rel):
                    rel_paths.append(rel)

    digest = hashlib.sha256()
    for rel in sorted(set(rel_paths)):
        fpath = repo / rel
        if not fpath.is_file():
            continue
        raw = fpath.read_bytes()
        normalized = raw.replace(b"\r\n", b"\n") if b"\x00" not in raw else raw
        file_hash = hashlib.sha256(normalized).hexdigest()
        digest.update(f"{rel}:{file_hash}\n".encode("utf-8"))
    return digest.hexdigest()


def get_commit_tree_hash(repo: Path, commit_sha: str) -> str | None:
    """Return the 40-char tree hash for a specific Git commit SHA."""
    if not SHA40_RE.fullmatch(commit_sha) or not (repo / ".git").exists():
        return None
    proc = _run_git(repo, ["rev-parse", f"{commit_sha}^{{tree}}"])
    val = proc.stdout.strip()
    return val if proc.returncode == 0 and SHA40_RE.fullmatch(val) else None


def compute_commit_source_tree_sha256(repo: Path, commit_sha: str) -> str:
    """Hash committed source files at commit_sha excluding CONTINUATION_STATE.json and whitelisted .eos metadata."""
    if not SHA40_RE.fullmatch(commit_sha):
        raise ValueError(f"Invalid commit SHA {commit_sha!r}; expected 40-char lowercase hex")
    if not (repo / ".git").exists():
        raise ValueError("Cannot hash commit tree without a .git repository")

    safe_dir = repo.resolve().as_posix()
    ls_proc = subprocess.run(
        ["git", "-c", f"safe.directory={safe_dir}", "ls-tree", "-r", "-z", commit_sha],
        cwd=str(repo),
        capture_output=True,
        check=False,
        timeout=15,
    )
    if ls_proc.returncode != 0:
        err = ls_proc.stderr.decode("utf-8", errors="ignore").strip()
        raise ValueError(f"git ls-tree failed for {commit_sha}: {err}")

    skip_dirs = {".git", "__pycache__", ".venv", "node_modules"}
    entries: list[tuple[str, str]] = []
    for raw_item in ls_proc.stdout.split(b"\x00"):
        if not raw_item:
            continue
        meta_part, sep, path_part = raw_item.partition(b"\t")
        if not sep:
            continue
        meta_tokens = meta_part.decode("utf-8", errors="replace").split()
        if len(meta_tokens) < 3 or meta_tokens[1] != "blob":
            continue
        blob_sha = meta_tokens[2]
        rel = path_part.decode("utf-8", errors="replace").replace("\\", "/").strip("/")
        if not rel or is_continuity_metadata_path(rel):
            continue
        parts = rel.split("/")
        if any(part in skip_dirs for part in parts) or rel.endswith((".pyc", ".pyo")):
            continue
        entries.append((rel, blob_sha))

    entries.sort(key=lambda item: item[0])
    digest = hashlib.sha256()
    if not entries:
        return digest.hexdigest()

    batch_input = ("\n".join(blob_sha for _, blob_sha in entries) + "\n").encode("utf-8")
    cat_proc = subprocess.run(
        ["git", "-c", f"safe.directory={safe_dir}", "cat-file", "--batch"],
        cwd=str(repo),
        input=batch_input,
        capture_output=True,
        check=False,
        timeout=30,
    )
    if cat_proc.returncode != 0:
        err = cat_proc.stderr.decode("utf-8", errors="ignore").strip()
        raise ValueError(f"git cat-file --batch failed for {commit_sha}: {err}")

    out_bytes = cat_proc.stdout
    pos = 0
    for rel, expected_blob_sha in entries:
        nl = out_bytes.find(b"\n", pos)
        if nl == -1:
            raise ValueError(f"Truncated git cat-file header while hashing {rel} at {commit_sha}")
        hdr = out_bytes[pos:nl].decode("utf-8", errors="replace")
        hdr_parts = hdr.split()
        if len(hdr_parts) != 3 or hdr_parts[0] != expected_blob_sha or hdr_parts[1] != "blob":
            raise ValueError(f"Unexpected git cat-file header {hdr!r} for {rel} at {commit_sha}")
        size = int(hdr_parts[2])
        start = nl + 1
        end = start + size
        if end > len(out_bytes):
            raise ValueError(f"Truncated git cat-file blob payload for {rel} at {commit_sha}")
        raw = out_bytes[start:end]
        pos = end + 1 if end < len(out_bytes) and out_bytes[end : end + 1] == b"\n" else end
        normalized = raw.replace(b"\r\n", b"\n") if b"\x00" not in raw else raw
        file_hash = hashlib.sha256(normalized).hexdigest()
        digest.update(f"{rel}:{file_hash}\n".encode("utf-8"))
    return digest.hexdigest()


def compute_metadata_tree_sha256(repo: Path) -> str:
    """Hash whitelisted .eos continuity/handover/acknowledgement metadata files independently (AUD-E5-02)."""
    candidates: list[str] = []
    eos_dir = repo / ".eos"
    if eos_dir.is_dir():
        for root_str, dirs, files in os.walk(eos_dir):
            dirs[:] = sorted(dirs)
            root_path = Path(root_str)
            for fname in sorted(files):
                rel = (root_path / fname).relative_to(repo).as_posix()
                if rel != DEFAULT_STATE_FILE and is_continuity_metadata_path(rel):
                    candidates.append(rel)
    digest = hashlib.sha256()
    for rel in sorted(set(candidates)):
        fpath = repo / rel
        if not fpath.is_file():
            continue
        raw = fpath.read_bytes()
        normalized = raw.replace(b"\r\n", b"\n") if b"\x00" not in raw else raw
        file_hash = hashlib.sha256(normalized).hexdigest()
        digest.update(f"{rel}:{file_hash}\n".encode("utf-8"))
    return digest.hexdigest()


def detect_existing_governance(repo: Path) -> dict[str, Any]:
    """Scan existing governance files and CI pipelines without modifying them."""
    preserved = [name for name in GOVERNANCE_FILES if (repo / name).is_file()]
    if (repo / "docs" / "engineering-decision-register.md").is_file():
        preserved.append("docs/engineering-decision-register.md")
    if (repo / "docs" / "architecture.md").is_file():
        preserved.append("docs/architecture.md")
    ci_files: list[str] = []
    wf_dir = repo / ".github" / "workflows"
    if wf_dir.is_dir():
        for ext in ("*.yml", "*.yaml"):
            ci_files.extend(p.relative_to(repo).as_posix() for p in sorted(wf_dir.glob(ext)))
    return {
        "overlayMode": len(preserved) > 0 or len(ci_files) > 0,
        "preservedFiles": sorted(set(preserved)),
        "ciPipelines": sorted(set(ci_files)),
        "branchProtectionsDetected": bool(ci_files),
        "migratedFromSchemaVersion": None,
    }


def _atomic_write_text(target: Path, content: str) -> None:
    """Persist text atomically using sibling temp file, fsync, and os.replace."""
    resolved_target = Path(os.path.realpath(str(target)))
    resolved_parent = Path(os.path.realpath(str(target.parent)))
    if resolved_target.parent != resolved_parent:
        raise ValueError(f"Refusing write across symlinked parent boundary: {target}")
    if LOCAL_LEAK_RE.search(content):
        raise ValueError("Refusing to write CONTINUATION_STATE.json containing local path or recovery artifact reference")

    fd, tmp_name = tempfile.mkstemp(prefix=".eos_state_", suffix=".tmp", dir=str(resolved_parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, str(resolved_target))
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


def _check_plugin_root_isolation(repo: Path) -> None:
    """Prevent external repository operations from writing state into Engineering-OS plugin root."""
    repo_real = os.path.normcase(os.path.realpath(str(repo)))
    plugin_real = os.path.normcase(os.path.realpath(str(PLUGIN_ROOT)))
    if repo_real != plugin_real and repo_real.startswith(plugin_real + os.sep):
        raise ValueError("Target repository cannot reside inside Engineering-OS plugin subdirectories")


def _default_environment_snapshot() -> dict[str, Any]:
    return {
        "capturedAt": _now_iso(),
        "os": "Windows" if os.name == "nt" else os.name,
        "shell": "PowerShell 5.1" if os.name == "nt" else "posix",
        "tools": {
            "python": f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        },
        "ecosystemCounts": {},
    }


def build_v2_from_v1(
    repo: Path,
    v1_data: dict[str, Any],
    repo_id: str | None = None,
    display_name: str | None = None,
) -> dict[str, Any]:
    """Migrate a v1.0.0 CONTINUATION_STATE.json cleanly into v2.0.0 without losing history."""
    git_live = inspect_git_state(repo)
    v1_git = v1_data.get("git", {})
    v1_proj = v1_data.get("project", {})
    v1_next = v1_data.get("nextAuthorizedPackage", {})
    v1_phases = v1_data.get("phases", [])
    v1_ver = v1_data.get("verification", {})
    cur_phase = v1_data.get("currentPhase", {"id": "E0", "name": "Foundation", "status": "in_progress"})
    active_pkg_obj = {"id": f"{cur_phase.get('id', 'E0')}.1", "title": cur_phase.get("name", "Active"), "status": cur_phase.get("status", "in_progress")}
    for ph in v1_phases:
        if ph.get("id") == cur_phase.get("id") and ph.get("packages"):
            pkgs = ph["packages"]
            chosen = next((p for p in reversed(pkgs) if p.get("status") != "not_started"), pkgs[0])
            active_pkg_obj = dict(chosen)
            break

    raw_remote = v1_git.get("remoteUrl") or git_live.get("remoteUrl")
    remote_url, _ = sanitize_remote_url(raw_remote)
    resolved_id = repo_id or _infer_repo_id(repo, remote_url, str(v1_proj.get("name", repo.name)))
    inferred_visibility = v1_git.get("visibility") or ("unknown" if remote_url else "local")
    gov = detect_existing_governance(repo)
    gov["migratedFromSchemaVersion"] = str(v1_data.get("schemaVersion", "1.0.0"))
    src_hash = compute_source_tree_sha256(repo)

    # Preserve repo-relative historical references present on disk.
    hist_refs: list[dict[str, str]] = []
    for rel, role in (
        ("START_HERE.md", "Human and agent onboarding entrypoint"),
        ("AGENTS.md", "Repository-scoped governance rules"),
        ("docs/architecture.md", "System architecture"),
        ("docs/engineering-decision-register.md", "Architectural Decision Records"),
        ("docs/acceptance-criteria.md", "Measurable acceptance criteria"),
        ("docs/roadmap.md", "Phased roadmap and deliverables"),
    ):
        if (repo / rel).is_file():
            hist_refs.append({"path": rel, "role": role})

    authorized_phases = [
        str(p["id"]) for p in v1_phases if p.get("status") != "not_started"
    ] or [str(cur_phase.get("id", "E0"))]

    state: dict[str, Any] = {
        "schemaVersion": SCHEMA_VERSION,
        "frameworkVersion": FRAMEWORK_VERSION,
        "minCompatibleFrameworkVersion": MIN_COMPATIBLE_FRAMEWORK_VERSION,
        "repositoryIdentity": {
            "id": resolved_id,
            "displayName": display_name or str(v1_proj.get("displayName", repo.name)),
            "remoteUrl": remote_url,
            "defaultBranch": str(v1_git.get("branch", git_live["branch"])),
            "visibility": inferred_visibility,
        },
        "project": dict(v1_proj),
        "currentPhase": dict(cur_phase),
        "activePackage": active_pkg_obj,
        "authorization": {
            "authorizedPhases": authorized_phases,
            "nextAuthorizedPackage": dict(v1_next),
            "approvalRequiredFor": [
                "public_disclosure",
                "destructive_git_operations",
                "force_push_and_history_rewrite",
                "global_plugin_installation",
                "starting_unauthorized_phase",
            ],
        },
        "requirementsAndAcceptance": {
            "specRefs": ["README.md"] + (["docs/roadmap.md"] if (repo / "docs/roadmap.md").is_file() else []),
            "acceptanceCriteriaRef": "docs/acceptance-criteria.md" if (repo / "docs/acceptance-criteria.md").is_file() else None,
            "summary": str(v1_proj.get("repositoryScope", "")),
        },
        "architectureAndDecisions": {
            "architectureRef": "docs/architecture.md" if (repo / "docs/architecture.md").is_file() else None,
            "decisionRegisterRef": "docs/engineering-decision-register.md" if (repo / "docs/engineering-decision-register.md").is_file() else None,
            "latestAdr": "ADR-017" if (repo / "docs/engineering-decision-register.md").is_file() else None,
        },
        "phases": list(v1_phases),
        "artifacts": list(v1_data.get("artifacts", [])),
        "verification": {
            "lastRunAt": str(v1_ver.get("lastRunAt", _now_iso())),
            "validatorCommand": str(v1_ver.get("validatorCommand", "python scripts/validate_plugin.py")),
            "status": str(v1_ver.get("status", "pending")),
            "checksPassed": int(v1_ver.get("checksPassed", 0)),
            "checksFailed": int(v1_ver.get("checksFailed", 0)),
            "evidenceSummary": str(v1_ver.get("evidenceSummary", "")),
            "unexecutedChecks": list(v1_ver.get("unexecutedChecks", [])),
            "sourceRevision": {
                "headSha": git_live["headSha"],
                "treeHash": git_live["treeHash"],
                "sourceTreeSha256": src_hash,
                "workingTreeClean": not git_live["dirty"],
            },
        },
        "knownLimitations": list(v1_data.get("knownLimitations", [])),
        "blockers": [],
        "interruptedOperation": None,
        "branchOwnership": {
            "activeBranch": git_live["branch"],
            "ownerAgent": "unassigned",
            "leaseAcquiredAt": _now_iso(),
            "ownedPaths": [],
            "concurrentModificationGuard": True,
        },
        "checkpoints": {
            "local": {
                "initialized": bool(v1_git.get("initialized", git_live["initialized"])),
                "branch": git_live["branch"],
                "headSha": git_live["headSha"],
                "treeHash": git_live["treeHash"],
                "dirty": git_live["dirty"],
                "unpushedCommits": git_live["unpushedCommits"],
                "behindCommits": git_live["behindCommits"],
                "remoteSyncState": git_live["remoteSyncState"],
                "checkpointTag": v1_git.get("checkpointTag"),
            },
            "published": {
                "remoteName": v1_git.get("remoteName") or git_live["remoteName"],
                "remoteUrl": remote_url,
                "visibility": inferred_visibility,
                "remoteHeadSha": git_live["remoteHeadSha"],
                "publishedTag": v1_git.get("checkpointTag") if v1_git.get("remotePublished") else None,
                "remotePublished": bool(v1_git.get("remotePublished", False)),
                "remoteSyncSource": git_live["remoteSyncSource"],
                "remoteSyncState": git_live["remoteSyncState"],
                "synchronized": git_live["synchronized"],
            },
            "globallyInstalled": bool(v1_git.get("globallyInstalled", False)),
        },
        "nextAuthorizedAction": f"Continue from {cur_phase.get('id', 'E0')} or authorize {v1_next.get('id', 'next package')}",
        "historicalContextRefs": hist_refs,
        "existingGovernance": gov,
        "environmentSnapshot": dict(v1_data.get("environmentSnapshot", _default_environment_snapshot())),
    }
    state["integrity"] = {"algorithm": "sha256", "canonicalSha256": canonical_sha256(state)}
    return state


def build_fresh_v2_state(
    repo: Path,
    repo_id: str | None = None,
    display_name: str | None = None,
    visibility: str | None = None,
) -> dict[str, Any]:
    """Build a fresh provider-neutral v2.0.0 continuation state preserving existing governance."""
    git_live = inspect_git_state(repo)
    gov = detect_existing_governance(repo)
    src_hash = compute_source_tree_sha256(repo)
    resolved_id = repo_id or _infer_repo_id(repo, git_live["remoteUrl"], repo.name)
    dname = display_name or repo.name
    hist_refs = [{"path": p, "role": "Preserved repository governance/spec"} for p in gov["preservedFiles"]]
    # AUD-E4-04: never assume private/public for unverified remotes; classify as "unknown".
    resolved_vis = visibility or ("unknown" if git_live["remoteUrl"] else "local")

    state: dict[str, Any] = {
        "schemaVersion": SCHEMA_VERSION,
        "frameworkVersion": FRAMEWORK_VERSION,
        "minCompatibleFrameworkVersion": MIN_COMPATIBLE_FRAMEWORK_VERSION,
        "repositoryIdentity": {
            "id": resolved_id,
            "displayName": dname,
            "remoteUrl": git_live["remoteUrl"],
            "defaultBranch": git_live["branch"],
            "visibility": resolved_vis,
        },
        "project": {
            "name": re.sub(r"[^a-z0-9-]+", "-", repo.name.lower()).strip("-") or "project",
            "displayName": dname,
            "pluginVersion": "0.1.0",
            "repositoryScope": "Initialized via Engineering-OS Universal Continuation Protocol (v2.0.0)",
        },
        "currentPhase": {"id": "P0", "name": "Initialization", "status": "in_progress"},
        "activePackage": {"id": "P0.1", "title": "Repository Onboarding & Governance Audit", "status": "in_progress"},
        "authorization": {
            "authorizedPhases": ["P0"],
            "nextAuthorizedPackage": {
                "id": "P0.1",
                "phase": "P0",
                "title": "Repository Onboarding & Governance Audit",
                "prerequisites": ["Existing governance reconciled"],
                "authorizationRequired": False,
            },
            "approvalRequiredFor": [
                "public_disclosure",
                "destructive_git_operations",
                "force_push_and_history_rewrite",
            ],
        },
        "requirementsAndAcceptance": {
            "specRefs": gov["preservedFiles"][:],
            "acceptanceCriteriaRef": None,
            "summary": "Initial repository state.",
        },
        "architectureAndDecisions": {
            "architectureRef": "docs/architecture.md" if (repo / "docs/architecture.md").is_file() else None,
            "decisionRegisterRef": "docs/engineering-decision-register.md" if (repo / "docs/engineering-decision-register.md").is_file() else None,
            "latestAdr": None,
        },
        "phases": [
            {
                "id": "P0",
                "name": "Initialization",
                "status": "in_progress",
                "packages": [
                    {"id": "P0.1", "title": "Repository Onboarding & Governance Audit", "status": "in_progress"}
                ],
            }
        ],
        "artifacts": [
            {"path": DEFAULT_STATE_FILE, "purpose": "Universal v2.0.0 continuation state", "status": "implemented"}
        ],
        "verification": {
            "lastRunAt": _now_iso(),
            "validatorCommand": "python scripts/eos_continuity.py verify-integrity --repo .",
            "status": "pending",
            "checksPassed": 0,
            "checksFailed": 0,
            "evidenceSummary": "Initialized; verification tests not yet executed on target codebase.",
            "unexecutedChecks": ["Target repository test suite not yet executed"],
            "sourceRevision": {
                "headSha": git_live["headSha"],
                "treeHash": git_live["treeHash"],
                "sourceTreeSha256": src_hash,
                "workingTreeClean": not git_live["dirty"],
            },
        },
        "knownLimitations": [],
        "blockers": [],
        "interruptedOperation": None,
        "branchOwnership": {
            "activeBranch": git_live["branch"],
            "ownerAgent": "unassigned",
            "leaseAcquiredAt": _now_iso(),
            "ownedPaths": [],
            "concurrentModificationGuard": True,
        },
        "checkpoints": {
            "local": {
                "initialized": git_live["initialized"],
                "branch": git_live["branch"],
                "headSha": git_live["headSha"],
                "treeHash": git_live["treeHash"],
                "dirty": git_live["dirty"],
                "unpushedCommits": git_live["unpushedCommits"],
                "behindCommits": git_live["behindCommits"],
                "remoteSyncState": git_live["remoteSyncState"],
                "checkpointTag": None,
            },
            "published": {
                "remoteName": git_live["remoteName"],
                "remoteUrl": git_live["remoteUrl"],
                "visibility": resolved_vis,
                "remoteHeadSha": git_live["remoteHeadSha"],
                "publishedTag": None,
                "remotePublished": False,
                "remoteSyncSource": git_live["remoteSyncSource"],
                "remoteSyncState": git_live["remoteSyncState"],
                "synchronized": False,
            },
            "globallyInstalled": False,
        },
        "nextAuthorizedAction": "Review preserved repository governance and run project test baseline.",
        "historicalContextRefs": hist_refs,
        "existingGovernance": gov,
        "environmentSnapshot": _default_environment_snapshot(),
    }
    state["integrity"] = {"algorithm": "sha256", "canonicalSha256": canonical_sha256(state)}
    return state


def reconcile_state(
    repo: Path,
    expected_repo_id: str | None = None,
    live_remote_sha: str | None = None,
    *,
    verify_remote: bool = False,
) -> dict[str, Any]:
    """Load, verify integrity/identity/compatibility/git-reconciliation, and evaluate freshness."""
    _check_plugin_root_isolation(repo)
    state_path = repo / DEFAULT_STATE_FILE
    if not state_path.is_file():
        raise FileNotFoundError(f"Missing {DEFAULT_STATE_FILE} in repository")

    raw_text = state_path.read_text(encoding="utf-8")
    if LOCAL_LEAK_RE.search(raw_text):
        raise ValueError("Disclosure leak detected inside CONTINUATION_STATE.json")
    data = json.loads(raw_text)
    if str(data.get("schemaVersion")) != SCHEMA_VERSION:
        raise ValueError(f"Unsupported schemaVersion {data.get('schemaVersion')!r}; run init --migrate")

    recorded_sha = data.get("integrity", {}).get("canonicalSha256")
    computed_sha = canonical_sha256(data)
    integrity_ok = bool(recorded_sha and recorded_sha == computed_sha)
    if not integrity_ok:
        raise ValueError(
            f"Integrity mismatch in CONTINUATION_STATE.json (expected {recorded_sha}, computed {computed_sha})"
        )

    min_compat = str(data.get("minCompatibleFrameworkVersion", "0.0.0"))
    if _parse_semver(FRAMEWORK_VERSION) < _parse_semver(min_compat):
        raise ValueError(
            f"Framework version {FRAMEWORK_VERSION} is older than minCompatibleFrameworkVersion {min_compat}"
        )

    actual_repo_id = str(data.get("repositoryIdentity", {}).get("id", ""))
    if expected_repo_id and expected_repo_id != actual_repo_id:
        raise ValueError(
            f"Cross-repository isolation violation: expected {expected_repo_id!r}, found {actual_repo_id!r}"
        )

    git_live = inspect_git_state(repo, live_remote_sha=live_remote_sha, verify_remote=verify_remote)
    declared_remote = _normalize_remote_url(data.get("repositoryIdentity", {}).get("remoteUrl"))
    live_remote = _normalize_remote_url(git_live.get("remoteUrl"))
    if declared_remote and live_remote and declared_remote != live_remote:
        raise ValueError(
            f"Remote URL mismatch: state declares {declared_remote!r} but git origin is {live_remote!r}"
        )

    current_src_hash = compute_source_tree_sha256(repo)
    current_meta_hash = compute_metadata_tree_sha256(repo)
    recorded_rev = data.get("verification", {}).get("sourceRevision", {})
    recorded_src_hash = recorded_rev.get("sourceTreeSha256")
    ver_status = data.get("verification", {}).get("status")
    if ver_status != "passed":
        freshness = "unverified"
    elif recorded_src_hash == current_src_hash:
        freshness = "fresh"
    else:
        freshness = "stale"

    issues: list[str] = []
    if freshness == "stale":
        issues.append("Source files changed since recorded verification; prior test evidence is STALE")
    if git_live["dirty"]:
        issues.append("Uncommitted local working-tree modifications exist (not published externally)")
    if git_live["remoteSyncState"] in {"ahead", "behind", "diverged", "missing_tracking_ref", "unknown"}:
        issues.append(
            f"Remote sync state ({git_live['remoteSyncSource']}): {git_live['remoteSyncState']} "
            f"(ahead={git_live['unpushedCommits']}, behind={git_live['behindCommits']})"
        )
    if git_live["remoteSyncSource"] == "caller_asserted_unverified":
        issues.append("Remote SHA was supplied by caller without direct git ls-remote proof")
    if git_live.get("remoteProbeError"):
        issues.append(f"Remote verification probe failed: {git_live['remoteProbeError']}")
    if data.get("interruptedOperation"):
        issues.append(f"Interrupted operation pending: {data['interruptedOperation'].get('operationId')}")

    return {
        "repositoryIdentity": data["repositoryIdentity"],
        "schemaVersion": data["schemaVersion"],
        "frameworkVersion": data["frameworkVersion"],
        "currentPhase": data["currentPhase"],
        "activePackage": data["activePackage"],
        "integrityValid": integrity_ok,
        "canonicalSha256": computed_sha,
        "verificationFreshness": freshness,
        "sourceTreeSha256Live": current_src_hash,
        "metadataTreeSha256Live": current_meta_hash,
        "sourceTreeSha256Recorded": recorded_src_hash,
        "gitLive": {
            "branch": git_live["branch"],
            "dirty": git_live["dirty"],
            "sourceDirty": git_live["sourceDirty"],
            "metadataDirty": git_live["metadataDirty"],
            "unpushedCommits": git_live["unpushedCommits"],
            "behindCommits": git_live["behindCommits"],
            "headSha": git_live["headSha"],
            "remoteSyncSource": git_live["remoteSyncSource"],
            "remoteSyncState": git_live["remoteSyncState"],
            "remoteProbeError": git_live["remoteProbeError"],
            "synchronized": git_live["synchronized"],
        },
        "branchOwnership": data["branchOwnership"],
        "interruptedOperation": data["interruptedOperation"],
        "localVsPublished": {
            "localHeadSha": git_live["headSha"],
            "publishedRemoteHeadSha": git_live["remoteHeadSha"] or data["checkpoints"]["published"].get("remoteHeadSha"),
            "remoteSyncSource": git_live["remoteSyncSource"],
            "remoteSyncState": git_live["remoteSyncState"],
            "synchronized": git_live["synchronized"],
            "uncommittedLocalWorkPresent": git_live["dirty"],
        },
        "nextAuthorizedAction": data["nextAuthorizedAction"],
        "historicalContextRefs": data["historicalContextRefs"],
        "issues": issues,
        "state": data,
    }


def _run_verification_command(repo: Path, cmd_text: str) -> tuple[bool, int, str]:
    tokens = shlex.split(cmd_text, posix=False)
    if not tokens:
        return False, 2, "Empty verification command"
    head = tokens[0].lower()
    if head in {"python3", "bash", "sh", "jq"}:  # LIM-003/ADR-004 Windows-only guard
        return False, 2, f"Disallowed non-Windows command prefix {head!r}"
    if head == "python":
        tokens[0] = sys.executable
    proc = subprocess.run(
        tokens,
        cwd=str(repo),
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )
    tail = ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip().splitlines()
    summary = tail[-1][:200] if tail else f"exit={proc.returncode}"
    return proc.returncode == 0, int(proc.returncode), summary


def cmd_init(args: argparse.Namespace) -> tuple[int, dict[str, Any]]:
    repo = Path(args.repo).resolve()
    _check_plugin_root_isolation(repo)
    state_path = repo / DEFAULT_STATE_FILE
    with _repo_state_lock(repo):
        if state_path.is_file():
            existing = json.loads(state_path.read_text(encoding="utf-8"))
            if not args.migrate:
                raise FileExistsError(
                    f"{DEFAULT_STATE_FILE} already exists (schemaVersion={existing.get('schemaVersion')}); pass --migrate for non-destructive upgrade"
                )
            if str(existing.get("schemaVersion")) == "1.0.0":
                state = build_v2_from_v1(repo, existing, repo_id=args.repo_id, display_name=args.display_name)
            elif str(existing.get("schemaVersion")) == SCHEMA_VERSION:
                state = dict(existing)
                state["existingGovernance"] = detect_existing_governance(repo)
                state["existingGovernance"]["migratedFromSchemaVersion"] = existing["existingGovernance"].get("migratedFromSchemaVersion")
                state["integrity"] = {"algorithm": "sha256", "canonicalSha256": canonical_sha256(state)}
            else:
                raise ValueError(f"Unsupported existing schemaVersion {existing.get('schemaVersion')!r}")
        else:
            state = build_fresh_v2_state(
                repo,
                repo_id=args.repo_id,
                display_name=args.display_name,
                visibility=getattr(args, "visibility", None),
            )

        _atomic_write_text(state_path, json.dumps(state, indent=2) + "\n")
        start_here = repo / "START_HERE.md"
        created_start_here = False
        if not start_here.is_file():
            _atomic_write_text(
                start_here,
                (
                    f"# START HERE — {state['repositoryIdentity']['displayName']}\n\n"
                    f"- **Repository ID:** `{state['repositoryIdentity']['id']}`\n"
                    "- **Authoritative State:** [CONTINUATION_STATE.json](CONTINUATION_STATE.json) (Universal Continuation Protocol `v2.0.0`)\n"
                    "- **Recovery Command:** `python <engineering-os>/scripts/eos_continuity.py continue --repo .`\n"
                ),
            )
            created_start_here = True

    return 0, {
        "action": "init",
        "migratedFrom": state["existingGovernance"]["migratedFromSchemaVersion"],
        "createdStartHere": created_start_here,
        "preservedFiles": state["existingGovernance"]["preservedFiles"],
        "repositoryIdentity": state["repositoryIdentity"],
        "canonicalSha256": state["integrity"]["canonicalSha256"],
    }


def _is_approved_verification_command(cmd_text: str, state: dict[str, Any]) -> bool:
    """Enforce AUD-E4-07: disallow trivial no-op commands and require approved/test verification commands."""
    if TRIVIAL_NOOP_CMD_RE.search(cmd_text):
        return False
    ver = state.get("verification", {})
    approved = [str(c).strip() for c in ver.get("approvedVerificationCommands", []) if str(c).strip()]
    vcmd = str(ver.get("validatorCommand", "")).strip()
    if approved:
        return cmd_text.strip() in approved or cmd_text.strip() == vcmd
    # If no explicit allowlist exists yet, require a real test/validator runner script, never trivial one-liners.
    return bool(
        re.search(r"(?:unittest|pytest|validate_[\w]+\.py|test_[\w]+\.py|npm\s+test|cargo\s+test)", cmd_text, re.IGNORECASE)
        or cmd_text.strip() == vcmd
    )


def cmd_checkpoint(args: argparse.Namespace) -> tuple[int, dict[str, Any]]:
    repo = Path(args.repo).resolve()
    with _repo_state_lock(repo):
        rec = reconcile_state(
            repo,
            expected_repo_id=args.expected_repo_id,
            live_remote_sha=getattr(args, "live_remote_sha", None),
            verify_remote=bool(getattr(args, "verify_remote", False)),
        )
        state = rec["state"]

        if args.expected_integrity and args.expected_integrity != rec["canonicalSha256"]:
            raise ValueError(
                f"Concurrent checkpoint conflict: expected integrity {args.expected_integrity}, live is {rec['canonicalSha256']}"
            )

        promote = args.promote_status
        if promote == "accepted":
            raise ValueError("Cannot self-promote to 'accepted' in checkpoint; requires human or independent acceptance auditor")
        if promote:
            auth_phases = set(state.get("authorization", {}).get("authorizedPhases", []))
            cur_phase_id = str(state.get("currentPhase", {}).get("id", ""))
            if cur_phase_id not in auth_phases:
                raise ValueError(
                    f"Authorization boundary error: phase {cur_phase_id!r} is not in authorizedPhases {sorted(auth_phases)}"
                )

        # Branch/path ownership guard when updating an active lease.
        ownership = state["branchOwnership"]
        live_branch = rec["gitLive"]["branch"]
        if ownership.get("concurrentModificationGuard") and args.owner:
            existing_owner = str(ownership.get("ownerAgent", "unassigned"))
            if existing_owner not in {"", "unassigned", args.owner}:
                existing_paths = {p.replace("\\", "/").lower() for p in ownership.get("ownedPaths", [])}
                requested_paths = {p.replace("\\", "/").lower() for p in (args.owned_path or [])}
                if not existing_paths or (requested_paths & existing_paths) or existing_owner != args.owner:
                    raise ValueError(
                        f"Branch ownership conflict: locked by {existing_owner!r} on branch {ownership.get('activeBranch')!r}"
                    )
            ownership["ownerAgent"] = args.owner
            ownership["activeBranch"] = live_branch
            ownership["leaseAcquiredAt"] = _now_iso()
            if args.owned_path is not None:
                ownership["ownedPaths"] = list(args.owned_path)

        ver = state["verification"]
        criteria_checked = list(getattr(args, "criteria_checked", None) or [])
        has_criteria_link = bool(
            criteria_checked
            or ver.get("checkedCriteria")
            or state.get("requirementsAndAcceptance", {}).get("acceptanceCriteriaRef")
        )

        # AUD-E4-01 & AUD-E4-07: Never update sourceRevision or verified status without running a real verification command.
        if args.verify_cmd:
            if promote == "verified":
                if not _is_approved_verification_command(args.verify_cmd, state):
                    raise ValueError(
                        f"Verification command {args.verify_cmd!r} is trivial or not an approved test/validator command"
                    )
                if not has_criteria_link:
                    raise ValueError(
                        "Cannot promote to 'verified' without acceptance criteria linkage (--criteria-checked or acceptanceCriteriaRef)"
                    )
            pre_hash = compute_source_tree_sha256(repo)
            ver["lastRunAt"] = _now_iso()
            ver["validatorCommand"] = args.verify_cmd
            ok, rc, tail = _run_verification_command(repo, args.verify_cmd)
            post_hash = compute_source_tree_sha256(repo)
            if pre_hash != post_hash:
                ver["status"] = "failed"
                ver["checksPassed"] = 0
                ver["checksFailed"] = 1
                ver["evidenceSummary"] = f"{args.summary} | REJECTED: source bytes changed during verification"
                if promote == "verified":
                    raise ValueError("Source files mutated during verification run; refusing 'verified' promotion")
            elif ok:
                ver["status"] = "passed"
                ver["checksPassed"] = 1
                ver["checksFailed"] = 0
                ver["evidenceSummary"] = f"{args.summary} | verify_cmd rc={rc}: {tail}"
                ver["sourceRevision"] = {
                    "headSha": rec["gitLive"]["headSha"],
                    "treeHash": inspect_git_state(repo)["treeHash"],
                    "sourceTreeSha256": post_hash,
                    "workingTreeClean": not inspect_git_state(repo)["dirty"],
                }
                if criteria_checked:
                    ver["checkedCriteria"] = sorted(set(ver.get("checkedCriteria", [])) | set(criteria_checked))
            else:
                ver["status"] = "failed"
                ver["checksPassed"] = 0
                ver["checksFailed"] = 1
                ver["evidenceSummary"] = f"{args.summary} | verify_cmd rc={rc}: {tail}"
                if promote == "verified":
                    raise ValueError(f"Refusing --promote-status verified because verification command exited {rc}")
        elif promote == "verified":
            raise ValueError("Refusing --promote-status verified without executing --verify-cmd cleanly on current revision")

        git_live = inspect_git_state(
            repo,
            live_remote_sha=getattr(args, "live_remote_sha", None),
            verify_remote=bool(getattr(args, "verify_remote", False)),
        )

        if promote:
            state["activePackage"]["status"] = promote
            for ph in state["phases"]:
                for pkg in ph["packages"]:
                    if pkg["id"] == state["activePackage"]["id"]:
                        pkg["status"] = promote

        if args.clear_interruption:
            state["interruptedOperation"] = None
        elif args.interrupted_step:
            state["interruptedOperation"] = {
                "operationId": f"op-{datetime.now().strftime('%Y%m%d-%H%M%S')}",
                "phase": state["currentPhase"]["id"],
                "package": state["activePackage"]["id"],
                "startedAt": _now_iso(),
                "lastSafeStep": args.interrupted_step,
                "pendingSteps": list(args.pending_step or []),
                "resumeHint": args.resume_hint or args.summary,
            }

        if args.next_action:
            state["nextAuthorizedAction"] = args.next_action

        state["checkpoints"]["local"] = {
            "initialized": git_live["initialized"],
            "branch": git_live["branch"],
            "headSha": git_live["headSha"],
            "treeHash": git_live["treeHash"],
            "dirty": git_live["dirty"],
            "unpushedCommits": git_live["unpushedCommits"],
            "behindCommits": git_live["behindCommits"],
            "remoteSyncState": git_live["remoteSyncState"],
            "checkpointTag": args.tag if args.tag is not None else state["checkpoints"]["local"].get("checkpointTag"),
        }
        state["checkpoints"]["published"]["remoteSyncSource"] = git_live["remoteSyncSource"]
        state["checkpoints"]["published"]["remoteSyncState"] = git_live["remoteSyncState"]
        state["checkpoints"]["published"]["synchronized"] = git_live["synchronized"]
        state["checkpoints"]["published"]["remoteHeadSha"] = (
            git_live["remoteHeadSha"] or state["checkpoints"]["published"].get("remoteHeadSha")
        )
        state["integrity"] = {"algorithm": "sha256", "canonicalSha256": canonical_sha256(state)}

        _atomic_write_text(repo / DEFAULT_STATE_FILE, json.dumps(state, indent=2) + "\n")
    return 0, {
        "action": "checkpoint",
        "repositoryIdentity": state["repositoryIdentity"]["id"],
        "verificationStatus": ver["status"],
        "sourceTreeSha256": ver["sourceRevision"]["sourceTreeSha256"],
        "canonicalSha256": state["integrity"]["canonicalSha256"],
        "interruptedOperation": state["interruptedOperation"],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Engineering-OS Universal Continuation Protocol CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Initialize or migrate CONTINUATION_STATE.json non-destructively")
    p_init.add_argument("--repo", default=".")
    p_init.add_argument("--repo-id", default=None)
    p_init.add_argument("--display-name", default=None)
    p_init.add_argument("--visibility", choices=["local", "private", "public", "unknown"], default=None)
    p_init.add_argument("--migrate", action="store_true")
    p_init.add_argument("--format", choices=["json", "markdown"], default="json")

    for name in ("status", "continue", "verify-integrity"):
        p = sub.add_parser(name, help=f"Execute {name} check against target repository")
        p.add_argument("--repo", default=".")
        p.add_argument("--expected-repo-id", default=None)
        p.add_argument("--live-remote-sha", default=None)
        p.add_argument("--verify-remote", action="store_true")
        p.add_argument("--format", choices=["json", "markdown"], default="json")

    p_ckpt = sub.add_parser("checkpoint", help="Record an atomic, concurrency-checked checkpoint")
    p_ckpt.add_argument("--repo", default=".")
    p_ckpt.add_argument("--expected-repo-id", default=None)
    p_ckpt.add_argument("--expected-integrity", default=None)
    p_ckpt.add_argument("--live-remote-sha", default=None)
    p_ckpt.add_argument("--verify-remote", action="store_true")
    p_ckpt.add_argument("--summary", required=True)
    p_ckpt.add_argument("--verify-cmd", default=None)
    p_ckpt.add_argument("--criteria-checked", action="append", default=None)
    p_ckpt.add_argument("--promote-status", choices=["implemented", "tested", "verified", "accepted"], default=None)
    p_ckpt.add_argument("--owner", default=None)
    p_ckpt.add_argument("--owned-path", action="append", default=None)
    p_ckpt.add_argument("--interrupted-step", default=None)
    p_ckpt.add_argument("--pending-step", action="append", default=None)
    p_ckpt.add_argument("--resume-hint", default=None)
    p_ckpt.add_argument("--clear-interruption", action="store_true")
    p_ckpt.add_argument("--next-action", default=None)
    p_ckpt.add_argument("--tag", default=None)
    p_ckpt.add_argument("--format", choices=["json", "markdown"], default="json")

    parsed = parser.parse_args(argv)
    try:
        if parsed.command == "init":
            rc, payload = cmd_init(parsed)
        elif parsed.command in {"status", "continue", "verify-integrity"}:
            rec = reconcile_state(
                Path(parsed.repo).resolve(),
                expected_repo_id=parsed.expected_repo_id,
                live_remote_sha=parsed.live_remote_sha,
                verify_remote=bool(parsed.verify_remote),
            )
            rec_out = {k: v for k, v in rec.items() if k != "state"}
            rec_out["command"] = parsed.command
            if parsed.command == "verify-integrity" and rec["verificationFreshness"] == "stale":
                rc = 3
            else:
                rc = 0
            payload = rec_out
        else:
            rc, payload = cmd_checkpoint(parsed)
    except Exception as exc:  # noqa: BLE001
        err_payload = {"ok": False, "error": f"{type(exc).__name__}: {exc}"}
        print(json.dumps(err_payload, indent=2), file=sys.stderr)
        return 2

    if parsed.format == "markdown":
        print(f"## Engineering-OS `{parsed.command}`\n")
        print("```json")
        print(json.dumps(payload, indent=2))
        print("```")
    else:
        print(json.dumps(payload, indent=2))
    return rc


if __name__ == "__main__":
    sys.exit(main())
