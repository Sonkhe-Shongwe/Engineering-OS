"""Windows-native Antigravity lifecycle hook handler (camelCase protojson stdin/stdout).

Implements fail-safe PreToolUse guards (cross-project plugin isolation, path traversal,
branch/ownedPaths locks, force-push/history-rewrite blocks, publication force_ask)
and debounced SessionStart / PreInvocation continuity reminders.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

PLUGIN_ROOT = Path(__file__).resolve().parent.parent

FORCE_PUSH_OR_DESTRUCTIVE_RE = re.compile(
    r"(?:"
    r"\bgit\b[^\r\n]*\bpush\b[^\r\n]*(?:--force(?:-with-lease)?|\s-f\b)"
    r"|\bgit\b[^\r\n]*\bfilter-(?:repo|branch)\b"
    r"|\bgit\b[^\r\n]*\brebase\b[^\r\n]*(?:-i|--interactive)\b"
    r"|\bgit\b[^\r\n]*\breset\b[^\r\n]*--hard\b"
    r"|\.gemini[/\\]config[/\\]plugins\b"
    r")",
    re.IGNORECASE,
)
PUBLIC_DISCLOSURE_OR_REMOTE_RE = re.compile(
    r"(?:\bgit\b[^\r\n]*\bpush\b|\bgit\b[^\r\n]*\bremote\s+add\b|\bgh\s+repo\s+(?:create|edit)\b)",
    re.IGNORECASE,
)


def _is_contained(target_real: str, root_real: str) -> bool:
    t_norm = os.path.normcase(os.path.abspath(target_real))
    r_norm = os.path.normcase(os.path.abspath(root_real))
    try:
        rel = os.path.relpath(t_norm, r_norm)
    except ValueError:
        return False
    return rel != ".." and not rel.startswith(".." + os.sep) and not os.path.isabs(rel)


def _current_git_branch(repo: Path) -> str | None:
    if not (repo / ".git").exists():
        return None
    safe_dir = repo.resolve().as_posix()
    proc = subprocess.run(
        ["git", "-c", f"safe.directory={safe_dir}", "rev-parse", "--abbrev-ref", "HEAD"],
        cwd=str(repo),
        capture_output=True,
        text=True,
        check=False,
        timeout=5,
    )
    if proc.returncode == 0 and proc.stdout.strip():
        return proc.stdout.strip()
    return None


def _read_state_summary(ws_root: Path) -> tuple[dict[str, Any] | None, str]:
    state_path = ws_root / "CONTINUATION_STATE.json"
    if not state_path.is_file():
        return None, ""
    try:
        data = json.loads(state_path.read_text(encoding="utf-8"))
        digest = data.get("integrity", {}).get("canonicalSha256", "")
        if not digest:
            digest = hashlib.sha256(state_path.read_bytes()).hexdigest()
        return data, str(digest)
    except (OSError, json.JSONDecodeError):
        return None, ""


def handle_pre_tool_write(payload: dict[str, Any]) -> dict[str, Any]:
    """Enforce plugin isolation, path containment, and branch-ownership write guards."""
    tool_call = payload.get("toolCall", {})
    args = tool_call.get("args", {}) if isinstance(tool_call, dict) else {}
    target_raw = args.get("Path") or args.get("TargetFile") or args.get("path") or ""
    if not isinstance(target_raw, str) or not target_raw.strip():
        return {"decision": "allow"}

    cwd = str(payload.get("cwd") or os.getcwd())
    raw_ws = payload.get("workspacePaths") or [cwd]
    allowed_roots = [os.path.realpath(str(p)) for p in raw_ws if p]
    artifact_dir = payload.get("artifactDirectoryPath")
    if isinstance(artifact_dir, str) and artifact_dir.strip():
        allowed_roots.append(os.path.realpath(artifact_dir))

    cand = target_raw.strip()
    target_abs = cand if os.path.isabs(cand) else os.path.join(cwd, cand)
    target_real = os.path.realpath(target_abs)
    plugin_env = os.environ.get("PLUGIN_ROOT", "").strip()
    plugin_real = os.path.realpath(plugin_env) if plugin_env else os.path.realpath(str(PLUGIN_ROOT))

    # 1. Prevent external repository sessions from contaminating shared Engineering-OS plugin root.
    primary_ws_real = os.path.realpath(str(raw_ws[0])) if raw_ws else os.path.realpath(cwd)
    if _is_contained(target_real, plugin_real) and not _is_contained(primary_ws_real, plugin_real):
        return {
            "decision": "deny",
            "reason": "Cross-project isolation guard: refusing write inside shared Engineering-OS plugin root from an external repository.",
        }

    # 2. Enforce strict workspace / artifact root containment (catches '..' traversal and symlink escapes).
    if not any(_is_contained(target_real, root) for root in allowed_roots):
        return {
            "decision": "deny",
            "reason": "Path containment guard: target path resolves outside authorized workspacePaths and artifactDirectoryPath.",
        }

    # 3. Check active repository CONTINUATION_STATE.json branch/ownedPaths guardrails.
    ws_path = Path(primary_ws_real)
    state, _ = _read_state_summary(ws_path)
    if state and _is_contained(target_real, primary_ws_real):
        ownership = state.get("branchOwnership", {})
        if ownership.get("concurrentModificationGuard"):
            locked_branch = str(ownership.get("activeBranch", "")).strip()
            live_branch = _current_git_branch(ws_path)
            if locked_branch and live_branch and live_branch != locked_branch:
                return {
                    "decision": "deny",
                    "reason": f"Concurrent branch guard: CONTINUATION_STATE locks branch '{locked_branch}' while HEAD is '{live_branch}'.",
                }
            owned_paths = [str(p).replace("\\", "/").strip("/").lower() for p in ownership.get("ownedPaths", [])]
            rel_posix = Path(os.path.relpath(os.path.normcase(target_real), os.path.normcase(primary_ws_real))).as_posix().lower()
            if owned_paths and rel_posix != "continuation_state.json":
                if not any(rel_posix == op or rel_posix.startswith(op + "/") for op in owned_paths):
                    return {
                        "decision": "deny",
                        "reason": f"Concurrent ownership guard: '{rel_posix}' is outside locked branchOwnership.ownedPaths ({owned_paths}).",
                    }

    return {"decision": "allow"}


def handle_pre_tool_command(payload: dict[str, Any]) -> dict[str, Any]:
    """Block force-pushes/history-rewrites/global-plugin tampering and gate remote pushes."""
    tool_call = payload.get("toolCall", {})
    args = tool_call.get("args", {}) if isinstance(tool_call, dict) else {}
    cmd_line = str(args.get("CommandLine") or "")
    if not cmd_line.strip():
        return {"decision": "allow"}

    if FORCE_PUSH_OR_DESTRUCTIVE_RE.search(cmd_line):
        return {
            "decision": "deny",
            "reason": "Engineering-OS safety hook blocked destructive Git history rewrite, force-push, reset --hard, or global plugin directory mutation.",
        }
    if PUBLIC_DISCLOSURE_OR_REMOTE_RE.search(cmd_line):
        return {
            "decision": "force_ask",
            "reason": "Explicit approval boundary: publishing or modifying Git remotes requires owner confirmation after disclosure checks.",
        }
    return {"decision": "allow"}


def _build_continuity_notice(state: dict[str, Any]) -> str:
    rid = state.get("repositoryIdentity", {}).get("id", state.get("project", {}).get("name", "unknown"))
    phase = state.get("currentPhase", {})
    ver = state.get("verification", {})
    interrupted = state.get("interruptedOperation")
    next_act = state.get("nextAuthorizedAction", "")
    parts = [
        f"[Engineering-OS Continuity] repo={rid}",
        f"phase={phase.get('id', '?')}({phase.get('status', '?')})",
        f"verification={ver.get('status', 'pending')}",
    ]
    if interrupted:
        parts.append(
            f"INTERRUPTED={interrupted.get('operationId')} lastSafeStep='{interrupted.get('lastSafeStep')}'"
        )
    if next_act:
        parts.append(f"next='{next_act}'")
    return " | ".join(parts)


def handle_session_start(payload: dict[str, Any]) -> dict[str, Any]:
    """Inject concise provider-neutral continuity summary once when a session starts."""
    raw_ws = payload.get("workspacePaths") or ([payload["cwd"]] if payload.get("cwd") else [])
    if not raw_ws:
        return {}
    state, _ = _read_state_summary(Path(os.path.realpath(str(raw_ws[0]))))
    if not state:
        return {}
    return {
        "injectSteps": [
            {
                "systemMessage": {
                    "systemMessage": _build_continuity_notice(state),
                }
            }
        ]
    }


def handle_pre_invocation(payload: dict[str, Any]) -> dict[str, Any]:
    """Emit debounced recovery notice on invocationNum == 0 only when interrupted or pending."""
    if int(payload.get("invocationNum", 0)) != 0:
        return {}
    raw_ws = payload.get("workspacePaths") or ([payload["cwd"]] if payload.get("cwd") else [])
    if not raw_ws:
        return {}
    state, digest = _read_state_summary(Path(os.path.realpath(str(raw_ws[0]))))
    if not state:
        return {}
    has_interruption = bool(state.get("interruptedOperation"))
    ver_pending = state.get("verification", {}).get("status") != "passed"
    if not has_interruption and not ver_pending:
        return {}

    conv_id = str(payload.get("conversationId") or "default")
    fingerprint = f"{conv_id}:{digest}:{has_interruption}:{ver_pending}"
    art_dir = payload.get("artifactDirectoryPath")
    state_cache_file: Path | None = None
    if isinstance(art_dir, str) and art_dir.strip():
        scratch_dir = Path(os.path.realpath(art_dir)) / "scratch"
        try:
            scratch_dir.mkdir(parents=True, exist_ok=True)
            state_cache_file = scratch_dir / ".eos_hook_state.json"
            if state_cache_file.is_file():
                cached = json.loads(state_cache_file.read_text(encoding="utf-8"))
                if cached.get("lastFingerprint") == fingerprint:
                    return {}
        except (OSError, json.JSONDecodeError):
            state_cache_file = None

    if state_cache_file is not None:
        try:
            state_cache_file.write_text(
                json.dumps({"lastFingerprint": fingerprint}, indent=2),
                encoding="utf-8",
            )
        except OSError:
            pass

    return {
        "injectSteps": [
            {
                "systemMessage": {
                    "systemMessage": _build_continuity_notice(state),
                }
            }
        ],
        "terminationBehavior": "",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Engineering-OS Antigravity lifecycle hook handler")
    parser.add_argument(
        "--event",
        required=True,
        choices=["pre-tool-write", "pre-tool-command", "session-start", "pre-invocation"],
    )
    parsed = parser.parse_args(argv)
    raw_stdin = sys.stdin.read()
    try:
        payload = json.loads(raw_stdin) if raw_stdin.strip() else {}
        if not isinstance(payload, dict):
            payload = {}
    except json.JSONDecodeError:
        payload = {}

    if parsed.event == "pre-tool-write":
        result = handle_pre_tool_write(payload)
    elif parsed.event == "pre-tool-command":
        result = handle_pre_tool_command(payload)
    elif parsed.event == "session-start":
        result = handle_session_start(payload)
    else:
        result = handle_pre_invocation(payload)

    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
