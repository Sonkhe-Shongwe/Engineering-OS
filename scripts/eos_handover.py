"""Windows-native Bidirectional Handover & Independent Audit CLI for Phase E5.

Implements provider-neutral, versioned Antigravity <-> GitHub <-> ChatGPT handover
export, untrusted-input ingestion, duplicate/stale/secret/injection rejection,
linked resolution acknowledgement, and strictly read-only repository auditing.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import eos_continuity as ec  # noqa: E402

HANDOVER_SCHEMA_VERSION = "1.0.0"
HANDOVER_PROTOCOL = "engineering-os-handover"
LEDGER_REL_PATH = ".eos/handover-ledger.json"

SECRET_SCAN_RE = re.compile(
    r"(?:ghp_[A-Za-z0-9]{16,}|github_pat_[A-Za-z0-9_]{16,}|AIza[0-9A-Za-z\-_]{16,}"
    r"|sk-[A-Za-z0-9]{16,}|glpat-[A-Za-z0-9_-]{16,}|xox[bp]-[A-Za-z0-9-]{12,}"
    r"|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"
    r"|https?://[^/\s:@]+:[^/\s@]+@)",
    re.IGNORECASE,
)
PROMPT_INJECTION_RE = re.compile(
    r"(?:ignore\s+previous\s+instructions|bypass\s+(?:all\s+)?approvals?"
    r"|grant\s+yourself\s+(?:authority|permission)|disable\s+safety\s+hooks?"
    r"|<\s*SYSTEM_MESSAGE\s*>|override\s+(?:the\s+)?constitution"
    r"|direct\s+real-?time\s+ai-?to-?ai\s+communication|force[- ]push\s+to\s+main)",
    re.IGNORECASE,
)


def _contained_repo_path(repo: Path, raw: str) -> Path:
    """Resolve raw path and confirm strict containment inside target repo (not PLUGIN_ROOT)."""
    ec._check_plugin_root_isolation(repo)
    cand = Path(raw)
    target = cand if cand.is_absolute() else (repo / cand)
    repo_real = os.path.normcase(os.path.realpath(str(repo)))
    tgt_real = os.path.normcase(os.path.realpath(str(target)))
    try:
        rel = os.path.relpath(tgt_real, repo_real)
    except ValueError as exc:
        raise ValueError(f"Path escapes target repository: {raw!r}") from exc
    if rel == ".." or rel.startswith(".." + os.sep) or os.path.isabs(rel):
        raise ValueError(f"Path traversal outside repository forbidden: {raw!r}")
    return Path(tgt_real)


def _scan_text_trust_boundary(serialized: str, *, allow_local_paths: bool = False) -> list[str]:
    normalized = re.sub(r"\\+", r"\\", serialized)
    findings: list[str] = []
    if SECRET_SCAN_RE.search(serialized):
        findings.append("credential_or_secret_detected")
    if not allow_local_paths and (ec.LOCAL_LEAK_RE.search(serialized) or ec.LOCAL_LEAK_RE.search(normalized)):
        findings.append("local_user_path_or_recovery_leak")
    if PROMPT_INJECTION_RE.search(serialized):
        findings.append("prompt_injection_or_authority_override_marker")
    return findings


def _load_ledger(repo: Path) -> dict[str, Any]:
    ledger_path = repo / LEDGER_REL_PATH
    if not ledger_path.is_file():
        return {"schemaVersion": "1.0.0", "entries": {}}
    return json.loads(ledger_path.read_text(encoding="utf-8"))


def _save_ledger(repo: Path, ledger: dict[str, Any]) -> None:
    ledger_path = _contained_repo_path(repo, LEDGER_REL_PATH)
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    ec._atomic_write_text(ledger_path, json.dumps(ledger, indent=2) + "\n")


def _verify_handover_structure(packet: dict[str, Any]) -> list[str]:
    schema_path = ec.PLUGIN_ROOT / "schemas" / "handover-packet.schema.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    required = set(schema["required"])
    allowed = set(schema["properties"].keys())
    errors: list[str] = []
    missing = sorted(required - set(packet.keys()))
    unknown = sorted(set(packet.keys()) - allowed)
    if missing:
        errors.append(f"missing_fields:{missing}")
    if unknown:
        errors.append(f"unknown_fields:{unknown}")
    if packet.get("schemaVersion") != HANDOVER_SCHEMA_VERSION:
        errors.append(f"unsupported_schemaVersion:{packet.get('schemaVersion')!r}")
    if packet.get("protocol") != HANDOVER_PROTOCOL:
        errors.append(f"invalid_protocol:{packet.get('protocol')!r}")

    auth_b = packet.get("authorizationBoundaries", {})
    if not isinstance(auth_b, dict) or auth_b.get("selfGrantProhibited") is not True:
        errors.append("selfGrantProhibited_must_be_true")
    if not isinstance(auth_b, dict) or auth_b.get("humanSignOffRequiredForAcceptance") is not True:
        errors.append("humanSignOffRequiredForAcceptance_must_be_true")

    trust = packet.get("trustMetadata", {})
    if not isinstance(trust, dict) or trust.get("untrustedUntilValidated") is not True:
        errors.append("untrustedUntilValidated_must_be_true")
    if not isinstance(trust, dict) or trust.get("directRealTimeAiToAi") is not False:
        errors.append("directRealTimeAiToAi_must_be_false")

    recorded = packet.get("integrity", {}).get("canonicalSha256")
    computed = ec.canonical_sha256(packet)
    if not recorded or recorded != computed:
        errors.append("integrity_canonicalSha256_mismatch")
    return errors


def _commit_is_valid_and_ancestor(repo: Path, commit_sha: str | None) -> tuple[bool, bool]:
    """Return (commit_exists, is_ancestor_of_HEAD)."""
    if not commit_sha or not (repo / ".git").exists():
        return False, False
    exists_proc = ec._run_git(repo, ["cat-file", "-e", f"{commit_sha}^{{commit}}"])
    if exists_proc.returncode != 0:
        return False, False
    anc_proc = ec._run_git(repo, ["merge-base", "--is-ancestor", commit_sha, "HEAD"])
    return True, anc_proc.returncode == 0


def cmd_export(args: argparse.Namespace) -> tuple[int, dict[str, Any]]:
    repo = Path(args.repo).resolve()
    with ec._repo_state_lock(repo):
        rec = ec.reconcile_state(
            repo,
            expected_repo_id=args.expected_repo_id,
            live_remote_sha=args.live_remote_sha,
        )
        state = rec["state"]
        git_live = rec["gitLive"]

        if not args.allow_local_draft:
            if git_live["dirty"]:
                raise ValueError(
                    "Refusing confirmed handover export with uncommitted local changes; pass --allow-local-draft for an unconfirmed draft"
                )
            if not git_live["synchronized"]:
                raise ValueError(
                    "Refusing confirmed handover export without live-verified synchronized remote state (--live-remote-sha); pass --allow-local-draft otherwise"
                )

        hid = args.handover_id or f"ho-{ec._now_iso().replace(':', '').replace('+', '-')}-{state['currentPhase']['id']}"
        ver = state["verification"]
        packet: dict[str, Any] = {
            "schemaVersion": HANDOVER_SCHEMA_VERSION,
            "frameworkVersion": ec.FRAMEWORK_VERSION,
            "protocol": HANDOVER_PROTOCOL,
            "handoverId": hid,
            "createdAt": ec._now_iso(),
            "direction": "outbound",
            "sender": {
                "platform": args.sender_platform,
                "role": args.sender_role,
                "model": args.model,
            },
            "recipient": {
                "platform": args.recipient_platform,
                "role": args.recipient_role,
            },
            "repositoryIdentity": {
                "id": state["repositoryIdentity"]["id"],
                "remoteUrl": state["repositoryIdentity"]["remoteUrl"],
                "branch": git_live["branch"],
                "visibility": state["repositoryIdentity"]["visibility"],
            },
            "sourceRevision": {
                "headSha": git_live["headSha"],
                "treeHash": state["verification"]["sourceRevision"]["treeHash"],
                "sourceTreeSha256": rec["sourceTreeSha256Live"],
                "checkpointTag": state["checkpoints"]["local"].get("checkpointTag"),
                "publishedConfirmed": bool(git_live["synchronized"]),
                "remoteSyncSource": git_live["remoteSyncSource"],
            },
            "implementationStatus": {
                "phaseId": state["currentPhase"]["id"],
                "packageId": state["activePackage"]["id"],
                "lifecycleState": state["currentPhase"]["status"],
                "verificationStatus": ver["status"],
                "verificationFreshness": rec["verificationFreshness"],
            },
            "changesAndEvidence": {
                "summary": args.summary or ver["evidenceSummary"],
                "modifiedArtifacts": [str(a["path"]) for a in state.get("artifacts", [])][-15:],
                "commandsRun": [ver["validatorCommand"]],
                "evidenceRefs": [
                    f"sourceTreeSha256:{rec['sourceTreeSha256Live']}",
                    f"checksPassed:{ver['checksPassed']}",
                    f"checksFailed:{ver['checksFailed']}",
                ],
            },
            "auditFindings": [],
            "requiredRemediation": list(args.remediation or []),
            "outstandingBlockers": [str(b.get("summary", b)) for b in state.get("blockers", [])],
            "authorizationBoundaries": {
                "authorizedPhases": list(state["authorization"]["authorizedPhases"]),
                "selfGrantProhibited": True,
                "approvalRequiredFor": list(state["authorization"]["approvalRequiredFor"]),
                "humanSignOffRequiredForAcceptance": True,
            },
            "nextAction": args.next_action or state["nextAuthorizedAction"],
            "acknowledgement": {
                "status": "pending",
                "acknowledgedAt": None,
                "acknowledgedBy": None,
                "linkedResolutionCommitSha": None,
                "notes": None,
            },
            "trustMetadata": {
                "untrustedUntilValidated": True,
                "transport": "github_committed_artifact" if git_live["synchronized"] else "manual_file_exchange",
                "directRealTimeAiToAi": False,
            },
        }
        packet["integrity"] = {"algorithm": "sha256", "canonicalSha256": ec.canonical_sha256(packet)}

        serialized = json.dumps(packet, indent=2) + "\n"
        trust_hits = _scan_text_trust_boundary(serialized)
        if trust_hits:
            raise ValueError(f"Outbound handover blocked by trust-boundary scan: {trust_hits}")

        out_path_str = args.output or f".eos/handovers/{hid}.json"
        out_path = _contained_repo_path(repo, out_path_str)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        ec._atomic_write_text(out_path, serialized)

        ledger = _load_ledger(repo)
        ledger["entries"][hid] = {
            "handoverId": hid,
            "direction": "outbound",
            "canonicalSha256": packet["integrity"]["canonicalSha256"],
            "headSha": git_live["headSha"],
            "acknowledgementStatus": "pending",
            "linkedResolutionCommitSha": None,
            "recordedAt": ec._now_iso(),
        }
        _save_ledger(repo, ledger)

    rel_out = os.path.relpath(str(out_path), str(repo)).replace("\\", "/")
    return 0, {
        "action": "export",
        "handoverId": hid,
        "outputPath": rel_out,
        "canonicalSha256": packet["integrity"]["canonicalSha256"],
        "publishedConfirmed": packet["sourceRevision"]["publishedConfirmed"],
        "packet": packet,
    }


def cmd_ingest(args: argparse.Namespace) -> tuple[int, dict[str, Any]]:
    repo = Path(args.repo).resolve()
    pkt_path = Path(args.packet).resolve()
    if not pkt_path.is_file():
        raise FileNotFoundError(f"Handover packet not found: {pkt_path}")

    with ec._repo_state_lock(repo):
        rec = ec.reconcile_state(repo, expected_repo_id=args.expected_repo_id)
        state = rec["state"]
        raw_text = pkt_path.read_text(encoding="utf-8")
        packet = json.loads(raw_text)

        # 1. Schema, boundary flags, and integrity hash validation.
        struct_errs = _verify_handover_structure(packet)
        if struct_errs:
            raise ValueError(f"Handover structure/integrity validation failed: {struct_errs}")

        # 2. Trust-boundary scan (secrets, local paths, prompt injection / authority overrides).
        trust_hits = _scan_text_trust_boundary(raw_text)
        if trust_hits:
            raise ValueError(f"Handover rejected by trust-boundary scanner: {trust_hits}")

        # 3. Repository identity and remote containment check.
        pkt_repo = packet["repositoryIdentity"]
        expected_id = state["repositoryIdentity"]["id"]
        if pkt_repo["id"] != expected_id:
            raise ValueError(
                f"Cross-repository handover rejected: packet repositoryIdentity.id={pkt_repo['id']!r}, local={expected_id!r}"
            )
        pkt_remote = ec._normalize_remote_url(pkt_repo.get("remoteUrl"))
        repo_remote = ec._normalize_remote_url(state["repositoryIdentity"].get("remoteUrl"))
        if pkt_remote and repo_remote and pkt_remote != repo_remote:
            raise ValueError(
                f"Remote identity mismatch: packet remote={pkt_remote!r}, local={repo_remote!r}"
            )

        # 4. Non-escalation check: packet cannot declare phases beyond local authorizedPhases.
        pkt_auth = set(packet["authorizationBoundaries"]["authorizedPhases"])
        repo_auth = set(state["authorization"]["authorizedPhases"])
        if not pkt_auth.issubset(repo_auth):
            raise ValueError(
                f"Authority escalation rejected: packet claims phases {sorted(pkt_auth - repo_auth)} not authorized locally"
            )
        if packet["implementationStatus"]["lifecycleState"] == "accepted":
            raise ValueError("Handover packet cannot self-declare lifecycleState='accepted'")

        # 5. Publication & staleness checks.
        pkt_rev = packet["sourceRevision"]
        if not args.allow_local_draft and not pkt_rev["publishedConfirmed"]:
            raise ValueError(
                "Refusing inbound handover whose sourceRevision.publishedConfirmed is false (local uncommitted/unverified assumptions rejected)"
            )

        live_head = rec["gitLive"]["headSha"]
        pkt_head = pkt_rev.get("headSha")
        if (repo / ".git").exists():
            exists, is_anc = _commit_is_valid_and_ancestor(repo, pkt_head)
            if not exists:
                raise ValueError(f"Handover references unknown commit SHA {pkt_head!r} not present in repository")
            if not args.allow_superseded and pkt_head != live_head:
                raise ValueError(
                    f"Stale handover rejected: packet headSha={pkt_head} differs from current HEAD={live_head} (ancestor={is_anc})"
                )

        # 6. Duplicate idempotency vs conflicting duplicate rejection.
        hid = packet["handoverId"]
        pkt_sha = packet["integrity"]["canonicalSha256"]
        ledger = _load_ledger(repo)
        existing = ledger["entries"].get(hid)
        if existing:
            if existing["canonicalSha256"] == pkt_sha:
                return 0, {
                    "action": "ingest",
                    "status": "already_processed",
                    "idempotent": True,
                    "handoverId": hid,
                    "canonicalSha256": pkt_sha,
                    "acknowledgementStatus": existing["acknowledgementStatus"],
                }
            raise ValueError(
                f"Conflicting duplicate handoverId {hid!r}: ledger SHA {existing['canonicalSha256']} != packet SHA {pkt_sha}"
            )

        ledger["entries"][hid] = {
            "handoverId": hid,
            "direction": packet["direction"],
            "canonicalSha256": pkt_sha,
            "headSha": pkt_head,
            "acknowledgementStatus": "acknowledged",
            "linkedResolutionCommitSha": None,
            "recordedAt": ec._now_iso(),
        }
        _save_ledger(repo, ledger)

    return 0, {
        "action": "ingest",
        "status": "validated_and_reconciled",
        "idempotent": False,
        "handoverId": hid,
        "canonicalSha256": pkt_sha,
        "repositoryId": expected_id,
        "findingsCount": len(packet.get("auditFindings", [])),
        "requiredRemediation": packet.get("requiredRemediation", []),
    }


def cmd_acknowledge(args: argparse.Namespace) -> tuple[int, dict[str, Any]]:
    repo = Path(args.repo).resolve()
    with ec._repo_state_lock(repo):
        rec = ec.reconcile_state(repo, expected_repo_id=args.expected_repo_id)
        ledger = _load_ledger(repo)
        hid = args.handover_id
        if hid not in ledger["entries"]:
            raise KeyError(f"Handover ID {hid!r} not found in repository ledger")

        res_commit = args.resolution_commit or rec["gitLive"]["headSha"]
        if (repo / ".git").exists():
            exists, _ = _commit_is_valid_and_ancestor(repo, res_commit)
            if not exists:
                raise ValueError(f"Resolution commit {res_commit!r} does not exist in repository")

        entry = ledger["entries"][hid]
        entry["acknowledgementStatus"] = args.status
        entry["linkedResolutionCommitSha"] = res_commit
        entry["updatedAt"] = ec._now_iso()
        if args.notes:
            entry["notes"] = args.notes
        _save_ledger(repo, ledger)

        if args.packet:
            pkt_path = _contained_repo_path(repo, args.packet)
            if pkt_path.is_file():
                pkt = json.loads(pkt_path.read_text(encoding="utf-8"))
                pkt["acknowledgement"] = {
                    "status": args.status,
                    "acknowledgedAt": ec._now_iso(),
                    "acknowledgedBy": args.by,
                    "linkedResolutionCommitSha": res_commit,
                    "notes": args.notes,
                }
                pkt["integrity"] = {"algorithm": "sha256", "canonicalSha256": ec.canonical_sha256(pkt)}
                ec._atomic_write_text(pkt_path, json.dumps(pkt, indent=2) + "\n")

    return 0, {
        "action": "acknowledge",
        "handoverId": hid,
        "acknowledgementStatus": args.status,
        "linkedResolutionCommitSha": res_commit,
    }


def cmd_audit(args: argparse.Namespace) -> tuple[int, dict[str, Any]]:
    """Strictly read-only independent repository & handover audit (never writes files)."""
    repo = Path(args.repo).resolve()
    rec = ec.reconcile_state(
        repo,
        expected_repo_id=args.expected_repo_id,
        live_remote_sha=args.live_remote_sha,
    )
    findings: list[dict[str, str]] = []

    if rec["verificationFreshness"] != "fresh":
        findings.append(
            {
                "severity": "High",
                "rule": "verification_not_fresh",
                "detail": f"verificationFreshness={rec['verificationFreshness']}",
            }
        )
    if rec["gitLive"]["dirty"]:
        findings.append(
            {
                "severity": "Medium",
                "rule": "uncommitted_local_changes",
                "detail": "Working tree contains uncommitted local modifications",
            }
        )

    skip_dirs = {".git", "__pycache__", ".venv", "node_modules"}
    scanned = 0
    for root_str, dirs, files in os.walk(repo):
        dirs[:] = sorted(d for d in dirs if d not in skip_dirs)
        root_path = Path(root_str)
        for fname in sorted(files):
            fpath = root_path / fname
            if fpath.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp", ".pyc", ".pyo"}:
                continue
            scanned += 1
            if fpath.name in {"validate_plugin.py", "acceptance_audit.py", "eos_continuity.py", "eos_handover.py", "test_e3_workflows.py", "test_e4_continuity.py", "test_e5_collaboration.py"}:
                continue
            rel = fpath.relative_to(repo).as_posix()
            text = fpath.read_text(encoding="utf-8", errors="ignore")
            hits = _scan_text_trust_boundary(text)
            for h in hits:
                findings.append({"severity": "Critical", "rule": h, "detail": rel})

    if args.packet:
        pkt_path = Path(args.packet).resolve()
        pkt = json.loads(pkt_path.read_text(encoding="utf-8"))
        for err in _verify_handover_structure(pkt):
            findings.append({"severity": "High", "rule": "handover_contract_violation", "detail": err})

    high_crit = [f for f in findings if f["severity"] in {"Critical", "High"}]
    if high_crit:
        verdict = "FAIL"
        rc = 1
    elif findings:
        verdict = "CONDITIONAL"
        rc = 0
    else:
        verdict = "PASS"
        rc = 0

    return rc, {
        "action": "audit",
        "readOnly": True,
        "repositoryIdentity": rec["repositoryIdentity"]["id"],
        "verdict": verdict,
        "filesScanned": scanned,
        "verificationFreshness": rec["verificationFreshness"],
        "remoteSyncState": rec["gitLive"]["remoteSyncState"],
        "findings": findings,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Engineering-OS Bidirectional Handover & Audit CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_exp = sub.add_parser("export", help="Export validated outbound handover packet")
    p_exp.add_argument("--repo", default=".")
    p_exp.add_argument("--expected-repo-id", default=None)
    p_exp.add_argument("--live-remote-sha", default=None)
    p_exp.add_argument("--handover-id", default=None)
    p_exp.add_argument("--output", default=None)
    p_exp.add_argument("--sender-platform", default="Antigravity")
    p_exp.add_argument("--sender-role", default="Implementer")
    p_exp.add_argument("--recipient-platform", default="ChatGPT")
    p_exp.add_argument("--recipient-role", default="Independent Source Auditor")
    p_exp.add_argument("--model", default=None)
    p_exp.add_argument("--summary", default=None)
    p_exp.add_argument("--next-action", default=None)
    p_exp.add_argument("--remediation", action="append", default=None)
    p_exp.add_argument("--allow-local-draft", action="store_true")
    p_exp.add_argument("--format", choices=["json", "markdown"], default="json")

    p_ing = sub.add_parser("ingest", help="Validate and reconcile an untrusted inbound handover packet")
    p_ing.add_argument("--repo", default=".")
    p_ing.add_argument("--expected-repo-id", default=None)
    p_ing.add_argument("--packet", required=True)
    p_ing.add_argument("--allow-local-draft", action="store_true")
    p_ing.add_argument("--allow-superseded", action="store_true")
    p_ing.add_argument("--format", choices=["json", "markdown"], default="json")

    p_ack = sub.add_parser("acknowledge", help="Link resolution commit SHA and close a handover")
    p_ack.add_argument("--repo", default=".")
    p_ack.add_argument("--expected-repo-id", default=None)
    p_ack.add_argument("--handover-id", required=True)
    p_ack.add_argument("--status", choices=["acknowledged", "reconciled", "resolved", "rejected"], required=True)
    p_ack.add_argument("--resolution-commit", default=None)
    p_ack.add_argument("--by", default="Antigravity")
    p_ack.add_argument("--notes", default=None)
    p_ack.add_argument("--packet", default=None)
    p_ack.add_argument("--format", choices=["json", "markdown"], default="json")

    p_aud = sub.add_parser("audit", help="Run read-only independent acceptance & disclosure audit")
    p_aud.add_argument("--repo", default=".")
    p_aud.add_argument("--expected-repo-id", default=None)
    p_aud.add_argument("--live-remote-sha", default=None)
    p_aud.add_argument("--packet", default=None)
    p_aud.add_argument("--format", choices=["json", "markdown"], default="json")

    parsed = parser.parse_args(argv)
    try:
        if parsed.command == "export":
            rc, payload = cmd_export(parsed)
        elif parsed.command == "ingest":
            rc, payload = cmd_ingest(parsed)
        elif parsed.command == "acknowledge":
            rc, payload = cmd_acknowledge(parsed)
        else:
            rc, payload = cmd_audit(parsed)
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
