"""Windows-native Bidirectional Handover & Independent Audit CLI for Phase E5.

Implements provider-neutral, versioned Antigravity <-> GitHub <-> ChatGPT handover
export, untrusted-input ingestion, metadata-only descendant freshness checks,
direct `git ls-remote` verification, recursive Draft 2020-12 contract validation,
immutable packets with separate signed acknowledgement records, and strictly
read-only multi-dimensional independent auditing.
"""

from __future__ import annotations

import argparse
from datetime import datetime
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
LEDGER_SCHEMA_VERSION = "1.1.0"
LEDGER_REL_PATH = ".eos/handover-ledger.json"
ACK_DIR_REL = ".eos/acknowledgements"
SHA40_RE = re.compile(r"^[0-9a-f]{40}$")
HANDOVER_ID_RE = re.compile(r"^[A-Za-z0-9._-]{4,120}$")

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


def _load_ledger(repo: Path, *, verify_integrity: bool = True) -> dict[str, Any]:
    ledger_path = repo / LEDGER_REL_PATH
    if not ledger_path.is_file():
        return {"schemaVersion": LEDGER_SCHEMA_VERSION, "entries": {}}
    data = json.loads(ledger_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("entries"), dict):
        raise ValueError("Malformed handover ledger structure in .eos/handover-ledger.json")
    if verify_integrity and ("integrity" in data or str(data.get("schemaVersion")) == LEDGER_SCHEMA_VERSION):
        recorded = data.get("integrity", {}).get("canonicalSha256") if isinstance(data.get("integrity"), dict) else None
        computed = ec.canonical_sha256(data)
        if not recorded or recorded != computed:
            raise ValueError(f"Handover ledger integrity mismatch (expected {recorded!r}, computed {computed!r})")
    return data


def _save_ledger(repo: Path, ledger: dict[str, Any]) -> None:
    ledger_path = _contained_repo_path(repo, LEDGER_REL_PATH)
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    ledger["schemaVersion"] = LEDGER_SCHEMA_VERSION
    ledger["integrity"] = {"algorithm": "sha256", "canonicalSha256": ec.canonical_sha256(ledger)}
    ec._atomic_write_text(ledger_path, json.dumps(ledger, indent=2) + "\n")


def _matches_json_type(instance: Any, expected_type: str) -> bool:
    if expected_type == "object":
        return isinstance(instance, dict)
    if expected_type == "array":
        return isinstance(instance, list)
    if expected_type == "string":
        return isinstance(instance, str)
    if expected_type == "boolean":
        return isinstance(instance, bool)
    if expected_type == "integer":
        return isinstance(instance, int) and not isinstance(instance, bool)
    if expected_type == "number":
        return isinstance(instance, (int, float)) and not isinstance(instance, bool)
    if expected_type == "null":
        return instance is None
    return False


def _validate_json_schema(instance: Any, schema: dict[str, Any], path: str = "$") -> list[str]:
    """Validate instance recursively against Draft 2020-12 subset used by handover-packet.schema.json."""
    errors: list[str] = []
    if "type" in schema:
        expected = schema["type"]
        types = expected if isinstance(expected, list) else [expected]
        if not any(_matches_json_type(instance, t) for t in types):
            errors.append(f"schema_type_mismatch:{path}:expected_{expected}")
            return errors

    if "const" in schema and instance != schema["const"]:
        errors.append(f"schema_const_mismatch:{path}:{instance!r}!={schema['const']!r}")

    if "enum" in schema and instance not in schema["enum"]:
        errors.append(f"schema_enum_mismatch:{path}:{instance!r}")

    if isinstance(instance, str):
        if "minLength" in schema and len(instance) < int(schema["minLength"]):
            errors.append(f"schema_minLength:{path}")
        if "pattern" in schema and not re.fullmatch(schema["pattern"], instance):
            errors.append(f"schema_pattern_mismatch:{path}:{instance!r}")

    if isinstance(instance, dict):
        props = schema.get("properties", {})
        req = schema.get("required", [])
        missing = [k for k in req if k not in instance]
        if missing:
            errors.append(f"missing_fields:{path}:{sorted(missing)}")
        if schema.get("additionalProperties") is False:
            unknown = sorted(set(instance.keys()) - set(props.keys()))
            if unknown:
                errors.append(f"unknown_fields:{path}:{unknown}")
        for key, val in instance.items():
            if key in props and isinstance(props[key], dict):
                errors.extend(_validate_json_schema(val, props[key], f"{path}.{key}"))

    if isinstance(instance, list) and isinstance(schema.get("items"), dict):
        item_schema = schema["items"]
        for idx, item in enumerate(instance):
            errors.extend(_validate_json_schema(item, item_schema, f"{path}[{idx}]"))

    return errors


def _verify_handover_structure(packet: Any) -> list[str]:
    """Enforce full recursive JSON schema, trust-boundary invariants, and canonical SHA-256."""
    if not isinstance(packet, dict):
        return ["packet_must_be_json_object"]
    schema_path = ec.PLUGIN_ROOT / "schemas" / "handover-packet.schema.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    errors = _validate_json_schema(packet, schema)

    if packet.get("schemaVersion") != HANDOVER_SCHEMA_VERSION:
        errors.append(f"unsupported_schemaVersion:{packet.get('schemaVersion')!r}")
    if packet.get("protocol") != HANDOVER_PROTOCOL:
        errors.append(f"invalid_protocol:{packet.get('protocol')!r}")
    hid = packet.get("handoverId")
    if not isinstance(hid, str) or not HANDOVER_ID_RE.fullmatch(hid):
        errors.append(f"invalid_handoverId:{hid!r}")
    created_at = packet.get("createdAt")
    if not isinstance(created_at, str):
        errors.append("invalid_createdAt")
    else:
        try:
            datetime.fromisoformat(created_at)
        except ValueError:
            errors.append(f"invalid_createdAt_iso:{created_at!r}")

    auth_b = packet.get("authorizationBoundaries")
    if not isinstance(auth_b, dict) or auth_b.get("selfGrantProhibited") is not True:
        errors.append("selfGrantProhibited_must_be_true")
    if not isinstance(auth_b, dict) or auth_b.get("humanSignOffRequiredForAcceptance") is not True:
        errors.append("humanSignOffRequiredForAcceptance_must_be_true")

    trust = packet.get("trustMetadata")
    if not isinstance(trust, dict) or trust.get("untrustedUntilValidated") is not True:
        errors.append("untrustedUntilValidated_must_be_true")
    if not isinstance(trust, dict) or trust.get("directRealTimeAiToAi") is not False:
        errors.append("directRealTimeAiToAi_must_be_false")

    src_rev = packet.get("sourceRevision")
    if isinstance(src_rev, dict):
        head_sha = src_rev.get("headSha")
        tree_hash = src_rev.get("treeHash")
        if head_sha is not None and (not isinstance(head_sha, str) or not SHA40_RE.fullmatch(head_sha)):
            errors.append(f"invalid_headSha:{head_sha!r}")
        if tree_hash is not None and (not isinstance(tree_hash, str) or not SHA40_RE.fullmatch(tree_hash)):
            errors.append(f"invalid_treeHash:{tree_hash!r}")
        if src_rev.get("publishedConfirmed") is True:
            if src_rev.get("remoteSyncSource") != "live_remote_verified":
                errors.append("publishedConfirmed_requires_live_remote_verified")
            if not isinstance(head_sha, str) or not SHA40_RE.fullmatch(head_sha):
                errors.append("publishedConfirmed_requires_40char_headSha")
            if isinstance(trust, dict) and trust.get("transport") == "manual_file_exchange":
                errors.append("publishedConfirmed_incompatible_with_manual_file_exchange")

    ack = packet.get("acknowledgement")
    if isinstance(ack, dict):
        res_sha = ack.get("linkedResolutionCommitSha")
        if res_sha is not None and (not isinstance(res_sha, str) or not SHA40_RE.fullmatch(res_sha)):
            errors.append(f"invalid_linkedResolutionCommitSha:{res_sha!r}")

    recorded = packet.get("integrity", {}).get("canonicalSha256") if isinstance(packet.get("integrity"), dict) else None
    computed = ec.canonical_sha256(packet)
    if not recorded or recorded != computed:
        errors.append("integrity_canonicalSha256_mismatch")
    return errors


def _commit_is_valid_and_ancestor(repo: Path, commit_sha: str | None) -> tuple[bool, bool]:
    """Return (commit_exists, is_ancestor_of_HEAD)."""
    if not commit_sha or not SHA40_RE.fullmatch(commit_sha) or not (repo / ".git").exists():
        return False, False
    exists_proc = ec._run_git(repo, ["cat-file", "-e", f"{commit_sha}^{{commit}}"])
    if exists_proc.returncode != 0:
        return False, False
    anc_proc = ec._run_git(repo, ["merge-base", "--is-ancestor", commit_sha, "HEAD"])
    return True, anc_proc.returncode == 0


def _is_ancestor_of(repo: Path, ancestor_sha: str, descendant_sha: str) -> bool:
    """Return True iff ancestor_sha is an ancestor of descendant_sha."""
    if not (SHA40_RE.fullmatch(ancestor_sha) and SHA40_RE.fullmatch(descendant_sha)):
        return False
    proc = ec._run_git(repo, ["merge-base", "--is-ancestor", ancestor_sha, descendant_sha])
    return proc.returncode == 0


def _verify_packet_repo_identity(packet: dict[str, Any], state: dict[str, Any]) -> None:
    """Enforce symmetric repository ID, normalized remote URL, and concrete visibility match."""
    pkt_repo = packet["repositoryIdentity"]
    expected_id = state["repositoryIdentity"]["id"]
    if pkt_repo["id"] != expected_id:
        raise ValueError(
            f"Cross-repository handover rejected: packet repositoryIdentity.id={pkt_repo['id']!r}, local={expected_id!r}"
        )
    pkt_remote = ec._normalize_remote_url(pkt_repo.get("remoteUrl"))
    repo_remote = ec._normalize_remote_url(state["repositoryIdentity"].get("remoteUrl"))
    if pkt_remote != repo_remote:
        raise ValueError(
            f"Remote identity mismatch: packet remote={pkt_remote!r}, local={repo_remote!r}"
        )
    pkt_vis = pkt_repo.get("visibility")
    repo_vis = state["repositoryIdentity"].get("visibility")
    if pkt_vis in {"public", "private"} and repo_vis in {"public", "private"} and pkt_vis != repo_vis:
        raise ValueError(
            f"Repository visibility mismatch: packet={pkt_vis!r}, local={repo_vis!r}"
        )


def _export_semantic_payload(packet: dict[str, Any]) -> dict[str, Any]:
    """Return canonical outbound packet fields excluding volatile timestamp and integrity hash."""
    return {k: v for k, v in packet.items() if k not in {"createdAt", "integrity"}}


def _reconcile_ledger_and_acknowledgements(
    repo: Path,
    state: dict[str, Any],
) -> tuple[bool, list[str], list[dict[str, str]], dict[str, Any]]:
    """Verify signed ledger, acknowledgement history, and disk records bidirectionally."""
    findings: list[dict[str, str]] = []
    open_handovers: list[str] = []
    ledger_ok = True
    expected_repo_id = state["repositoryIdentity"]["id"]

    ack_dir = repo / ACK_DIR_REL
    disk_acks: dict[str, Path] = {}
    if ack_dir.is_dir():
        for ack_file in sorted(ack_dir.glob("*.json")):
            rel = ack_file.relative_to(repo).as_posix()
            disk_acks[rel] = ack_file

    referenced_acks: set[str] = set()
    missing_count = 0
    conflict_count = 0
    orphan_count = 0
    checked_count = 0

    ledger_path = repo / LEDGER_REL_PATH
    if ledger_path.is_file():
        try:
            ledger = _load_ledger(repo, verify_integrity=True)
        except Exception as exc:  # noqa: BLE001
            ledger_ok = False
            findings.append({"severity": "High", "rule": "ledger_integrity_invalid", "detail": str(exc)})
            ledger = {"entries": {}}

        for hid, entry in sorted(ledger.get("entries", {}).items()):
            if not isinstance(entry, dict):
                ledger_ok = False
                conflict_count += 1
                findings.append({"severity": "High", "rule": "acknowledgement_ledger_conflict", "detail": f"{hid}: malformed ledger entry"})
                continue
            if entry.get("acknowledgementStatus") not in {"resolved", "rejected"}:
                open_handovers.append(f"{hid}:{entry.get('acknowledgementStatus')}")
            if entry.get("repositoryId") and entry["repositoryId"] != expected_repo_id:
                ledger_ok = False
                conflict_count += 1
                findings.append(
                    {
                        "severity": "High",
                        "rule": "acknowledgement_ledger_conflict",
                        "detail": f"{hid}: repositoryId {entry['repositoryId']!r} != {expected_repo_id!r}",
                    }
                )

            history = entry.get("acknowledgementHistory")
            if history is None:
                history = []
            if not isinstance(history, list):
                ledger_ok = False
                conflict_count += 1
                findings.append({"severity": "High", "rule": "acknowledgement_ledger_conflict", "detail": f"{hid}: acknowledgementHistory must be a list"})
                continue

            if history:
                last_item = history[-1]
                if not isinstance(last_item, dict) or (
                    entry.get("acknowledgementStatus") != last_item.get("status")
                    or entry.get("linkedResolutionCommitSha") != last_item.get("linkedResolutionCommitSha")
                    or entry.get("latestAcknowledgementRecordPath") != last_item.get("acknowledgementRecordPath")
                ):
                    ledger_ok = False
                    conflict_count += 1
                    findings.append(
                        {
                            "severity": "High",
                            "rule": "acknowledgement_ledger_conflict",
                            "detail": f"{hid}: ledger summary fields diverge from latest acknowledgementHistory entry",
                        }
                    )

            for idx, h_item in enumerate(history, 1):
                if not isinstance(h_item, dict):
                    ledger_ok = False
                    conflict_count += 1
                    findings.append({"severity": "High", "rule": "acknowledgement_ledger_conflict", "detail": f"{hid}: malformed history item #{idx}"})
                    continue
                if h_item.get("sequence") != idx:
                    ledger_ok = False
                    conflict_count += 1
                    findings.append(
                        {
                            "severity": "High",
                            "rule": "acknowledgement_ledger_conflict",
                            "detail": f"{hid}: non-contiguous sequence {h_item.get('sequence')!r} (expected {idx})",
                        }
                    )
                ack_rel = str(h_item.get("acknowledgementRecordPath") or "").replace("\\", "/")
                if not ack_rel:
                    ledger_ok = False
                    missing_count += 1
                    findings.append({"severity": "High", "rule": "acknowledgement_record_missing", "detail": f"{hid}: empty acknowledgementRecordPath at seq {idx}"})
                    continue
                referenced_acks.add(ack_rel)
                if ack_rel not in disk_acks:
                    ledger_ok = False
                    missing_count += 1
                    findings.append({"severity": "High", "rule": "acknowledgement_record_missing", "detail": f"{hid}: missing {ack_rel}"})
                    continue

                checked_count += 1
                ack_file = disk_acks[ack_rel]
                try:
                    ack_obj = json.loads(ack_file.read_text(encoding="utf-8"))
                    rec_sha = ack_obj.get("integrity", {}).get("canonicalSha256")
                    if not rec_sha or rec_sha != ec.canonical_sha256(ack_obj):
                        raise ValueError("canonicalSha256 mismatch")
                except Exception as exc:  # noqa: BLE001
                    ledger_ok = False
                    findings.append(
                        {
                            "severity": "High",
                            "rule": "acknowledgement_record_integrity_invalid",
                            "detail": f"{ack_rel}: {exc}",
                        }
                    )
                    continue

                mismatches: list[str] = []
                if rec_sha != h_item.get("recordCanonicalSha256"):
                    mismatches.append("recordCanonicalSha256")
                if ack_obj.get("handoverId") != hid:
                    mismatches.append("handoverId")
                if ack_obj.get("sequence") != h_item.get("sequence"):
                    mismatches.append("sequence")
                if ack_obj.get("status") != h_item.get("status"):
                    mismatches.append("status")
                if ack_obj.get("linkedResolutionCommitSha") != h_item.get("linkedResolutionCommitSha"):
                    mismatches.append("linkedResolutionCommitSha")
                if ack_obj.get("originalPacketSha256") != entry.get("canonicalSha256"):
                    mismatches.append("originalPacketSha256")
                if ack_obj.get("repositoryIdentity", {}).get("id") != expected_repo_id:
                    mismatches.append("repositoryIdentity.id")
                ev = ack_obj.get("verificationEvidence")
                if (
                    ack_obj.get("status") in {"reconciled", "resolved"}
                    and isinstance(ev, dict)
                    and "resolutionCommitSourceTreeSha256" in ev
                    and "verifiedSourceTreeSha256" in ev
                    and ev.get("resolutionCommitSourceTreeSha256") != ev.get("verifiedSourceTreeSha256")
                ):
                    mismatches.append("verificationEvidence.resolutionCommitSourceTreeSha256")
                if mismatches:
                    ledger_ok = False
                    conflict_count += 1
                    findings.append(
                        {
                            "severity": "High",
                            "rule": "acknowledgement_ledger_conflict",
                            "detail": f"{ack_rel}: mismatched fields {mismatches}",
                        }
                    )

    for orphan_rel in sorted(set(disk_acks.keys()) - referenced_acks):
        ledger_ok = False
        orphan_count += 1
        checked_count += 1
        findings.append({"severity": "High", "rule": "acknowledgement_record_orphaned", "detail": orphan_rel})

    meta = {
        "ok": ledger_ok,
        "openHandovers": open_handovers,
        "ackRecordsChecked": checked_count,
        "missingAckRecords": missing_count,
        "conflictingAckRecords": conflict_count,
        "orphanedAckRecords": orphan_count,
    }
    return ledger_ok, open_handovers, findings, meta


def cmd_export(args: argparse.Namespace) -> tuple[int, dict[str, Any]]:
    repo = Path(args.repo).resolve()
    with ec._repo_state_lock(repo):
        rec = ec.reconcile_state(
            repo,
            expected_repo_id=args.expected_repo_id,
            live_remote_sha=args.live_remote_sha,
            verify_remote=bool(args.verify_remote),
        )
        state = rec["state"]
        git_live = rec["gitLive"]

        if not args.allow_local_draft:
            if git_live["sourceDirty"]:
                raise ValueError(
                    "Refusing confirmed handover export with uncommitted local changes; pass --allow-local-draft for an unconfirmed draft"
                )
            if git_live["remoteSyncSource"] == "caller_asserted_unverified":
                raise ValueError(
                    "Refusing confirmed handover export: caller-supplied --live-remote-sha is not independent proof of remote publication; "
                    "pass --verify-remote to probe origin via git ls-remote, or --allow-local-draft for an unconfirmed draft"
                )
            if not (git_live["remoteSyncSource"] == "live_remote_verified" and git_live["remoteSyncState"] == "in_sync_live"):
                raise ValueError(
                    "Refusing confirmed handover export without live-verified synchronized remote state (--verify-remote); "
                    "pass --allow-local-draft otherwise"
                )

        hid = args.handover_id or f"ho-{ec._now_iso().replace(':', '').replace('+', '-')}-{state['currentPhase']['id']}"
        if not HANDOVER_ID_RE.fullmatch(hid):
            raise ValueError(f"Invalid handoverId {hid!r}; must match {HANDOVER_ID_RE.pattern}")
        ver = state["verification"]
        live_git_full = ec.inspect_git_state(repo)
        is_live_synced = bool(
            not git_live["sourceDirty"]
            and git_live["remoteSyncSource"] == "live_remote_verified"
            and git_live["remoteSyncState"] == "in_sync_live"
        )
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
                "treeHash": live_git_full["treeHash"] or ver["sourceRevision"]["treeHash"],
                "sourceTreeSha256": rec["sourceTreeSha256Live"],
                "checkpointTag": state["checkpoints"]["local"].get("checkpointTag"),
                "publishedConfirmed": bool(is_live_synced and not git_live["dirty"]) if not args.allow_local_draft else False,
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
                "transport": "github_committed_artifact" if (not args.allow_local_draft and is_live_synced) else "manual_file_exchange",
                "directRealTimeAiToAi": False,
            },
        }
        # Note: for idempotent retry immediately after first export (when only .eos/ metadata is dirty),
        # temporarily match publishedConfirmed against clean-source live sync, then require full clean tree for new exports.
        if not args.allow_local_draft and is_live_synced:
            packet["sourceRevision"]["publishedConfirmed"] = True
        packet["integrity"] = {"algorithm": "sha256", "canonicalSha256": ec.canonical_sha256(packet)}

        serialized = json.dumps(packet, indent=2) + "\n"
        trust_hits = _scan_text_trust_boundary(serialized)
        if trust_hits:
            raise ValueError(f"Outbound handover blocked by trust-boundary scan: {trust_hits}")

        out_path_str = args.output or f".eos/handovers/{hid}.json"
        out_path = _contained_repo_path(repo, out_path_str)
        rel_out = os.path.relpath(str(out_path), str(repo)).replace("\\", "/")

        ledger = _load_ledger(repo)
        existing = ledger["entries"].get(hid)
        if existing:
            existing_rel = str(existing.get("packetPath") or rel_out).replace("\\", "/")
            existing_path = _contained_repo_path(repo, existing_rel)
            if existing_rel == rel_out and existing_path.is_file():
                try:
                    existing_pkt = json.loads(existing_path.read_text(encoding="utf-8"))
                except (OSError, json.JSONDecodeError):
                    existing_pkt = None
                if (
                    isinstance(existing_pkt, dict)
                    and _verify_handover_structure(existing_pkt) == []
                    and existing_pkt.get("integrity", {}).get("canonicalSha256") == existing.get("canonicalSha256")
                    and _export_semantic_payload(existing_pkt) == _export_semantic_payload(packet)
                ):
                    return 0, {
                        "action": "export",
                        "status": "already_exported",
                        "idempotent": True,
                        "overwritten": False,
                        "handoverId": hid,
                        "outputPath": existing_rel,
                        "canonicalSha256": existing["canonicalSha256"],
                        "publishedConfirmed": existing_pkt["sourceRevision"]["publishedConfirmed"],
                        "remoteSyncSource": existing_pkt["sourceRevision"]["remoteSyncSource"],
                        "packet": existing_pkt,
                    }
            raise ValueError(
                f"Conflicting duplicate outbound handoverId {hid!r}: refusing to overwrite existing immutable handover packet "
                f"(existing SHA {existing.get('canonicalSha256')})"
            )

        if not args.allow_local_draft and git_live["dirty"]:
            raise ValueError(
                "Refusing confirmed handover export with uncommitted local changes; pass --allow-local-draft for an unconfirmed draft"
            )

        if out_path.exists():
            raise ValueError(
                f"Refusing to overwrite existing file at {rel_out!r} not owned by matching ledger entry"
            )

        out_path.parent.mkdir(parents=True, exist_ok=True)
        ec._atomic_write_text(out_path, serialized)

        ledger["entries"][hid] = {
            "handoverId": hid,
            "direction": "outbound",
            "repositoryId": state["repositoryIdentity"]["id"],
            "packetPath": rel_out,
            "canonicalSha256": packet["integrity"]["canonicalSha256"],
            "headSha": git_live["headSha"],
            "sourceTreeSha256": rec["sourceTreeSha256Live"],
            "findingsCount": 0,
            "requiredRemediationCount": len(packet["requiredRemediation"]),
            "acknowledgementStatus": "pending",
            "linkedResolutionCommitSha": None,
            "acknowledgementHistory": [],
            "latestAcknowledgementRecordPath": None,
            "recordedAt": ec._now_iso(),
        }
        _save_ledger(repo, ledger)

    return 0, {
        "action": "export",
        "status": "exported",
        "idempotent": False,
        "overwritten": False,
        "handoverId": hid,
        "outputPath": rel_out,
        "canonicalSha256": packet["integrity"]["canonicalSha256"],
        "publishedConfirmed": packet["sourceRevision"]["publishedConfirmed"],
        "remoteSyncSource": packet["sourceRevision"]["remoteSyncSource"],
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

        # 1. Full recursive Draft 2020-12 schema, trust flags, and integrity hash validation.
        struct_errs = _verify_handover_structure(packet)
        if struct_errs:
            raise ValueError(f"Handover structure/integrity validation failed: {struct_errs}")

        # 2. Trust-boundary scan (secrets, local paths, prompt injection / authority overrides).
        trust_hits = _scan_text_trust_boundary(raw_text)
        if trust_hits:
            raise ValueError(f"Handover rejected by trust-boundary scanner: {trust_hits}")

        # 3. Repository identity, normalized remote URL, visibility, and branch validation.
        _verify_packet_repo_identity(packet, state)
        if not args.allow_superseded and packet["repositoryIdentity"]["branch"] != rec["gitLive"]["branch"]:
            raise ValueError(
                f"Branch mismatch: packet branch={packet['repositoryIdentity']['branch']!r}, local={rec['gitLive']['branch']!r}"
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

        # 5. Publication, source-freshness & safe metadata-only descendant checks (AUD-E5-01).
        pkt_rev = packet["sourceRevision"]
        if not args.allow_local_draft and not pkt_rev["publishedConfirmed"]:
            raise ValueError(
                "Refusing inbound handover whose sourceRevision.publishedConfirmed is false (local uncommitted/unverified assumptions rejected)"
            )

        live_head = rec["gitLive"]["headSha"]
        pkt_head = pkt_rev.get("headSha")
        metadata_only_descendant = False
        if (repo / ".git").exists():
            exists, is_anc = _commit_is_valid_and_ancestor(repo, pkt_head)
            if not exists:
                raise ValueError(f"Handover references unknown commit SHA {pkt_head!r} not present in repository")
            if not args.allow_superseded:
                if pkt_rev["sourceTreeSha256"] != rec["sourceTreeSha256Live"]:
                    raise ValueError(
                        "Stale handover rejected: live sourceTreeSha256 differs from audited packet sourceTreeSha256"
                    )
                if pkt_head != live_head:
                    if not is_anc:
                        raise ValueError(
                            f"Stale handover rejected: packet headSha={pkt_head} is not an ancestor of HEAD={live_head}"
                        )
                    diff_proc = ec._run_git(repo, ["diff", "--name-only", f"{pkt_head}..HEAD"])
                    changed = [p.strip().replace("\\", "/") for p in diff_proc.stdout.splitlines() if p.strip()]
                    if (
                        diff_proc.returncode != 0
                        or not changed
                        or not all(ec.is_continuity_metadata_path(p) for p in changed)
                    ):
                        raise ValueError(
                            f"Stale handover rejected: non-metadata changes exist between packet headSha={pkt_head} and HEAD={live_head}"
                        )
                    metadata_only_descendant = True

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
                    "metadataOnlyDescendant": metadata_only_descendant,
                }
            raise ValueError(
                f"Conflicting duplicate handoverId {hid!r}: ledger SHA {existing['canonicalSha256']} != packet SHA {pkt_sha}"
            )

        ledger["entries"][hid] = {
            "handoverId": hid,
            "direction": packet["direction"],
            "repositoryId": state["repositoryIdentity"]["id"],
            "canonicalSha256": pkt_sha,
            "headSha": pkt_head,
            "sourceTreeSha256": pkt_rev["sourceTreeSha256"],
            "findingsCount": len(packet.get("auditFindings", [])),
            "requiredRemediationCount": len(packet.get("requiredRemediation", [])),
            "acknowledgementStatus": "acknowledged",
            "linkedResolutionCommitSha": None,
            "acknowledgementHistory": [],
            "latestAcknowledgementRecordPath": None,
            "recordedAt": ec._now_iso(),
        }
        _save_ledger(repo, ledger)

    return 0, {
        "action": "ingest",
        "status": "validated_and_reconciled",
        "idempotent": False,
        "handoverId": hid,
        "canonicalSha256": pkt_sha,
        "repositoryId": state["repositoryIdentity"]["id"],
        "metadataOnlyDescendant": metadata_only_descendant,
        "findingsCount": len(packet.get("auditFindings", [])),
        "requiredRemediation": packet.get("requiredRemediation", []),
    }


def cmd_acknowledge(args: argparse.Namespace) -> tuple[int, dict[str, Any]]:
    repo = Path(args.repo).resolve()
    with ec._repo_state_lock(repo):
        rec = ec.reconcile_state(repo, expected_repo_id=args.expected_repo_id)
        state = rec["state"]
        ledger = _load_ledger(repo)
        hid = args.handover_id
        if hid not in ledger["entries"]:
            raise KeyError(f"Handover ID {hid!r} not found in repository ledger")

        entry = ledger["entries"][hid]
        if entry.get("repositoryId") and entry["repositoryId"] != state["repositoryIdentity"]["id"]:
            raise ValueError(
                f"Ledger repository mismatch for {hid!r}: {entry['repositoryId']!r} != {state['repositoryIdentity']['id']!r}"
            )

        meta_scan = _scan_text_trust_boundary(json.dumps({"by": args.by, "notes": args.notes or ""}))
        if meta_scan:
            raise ValueError(f"Acknowledgement metadata blocked by trust-boundary scan: {meta_scan}")

        res_commit = (args.resolution_commit or rec["gitLive"]["headSha"] or "").strip()
        if not SHA40_RE.fullmatch(res_commit):
            raise ValueError(f"Invalid resolution commit SHA {res_commit!r}; expected 40-char lowercase hex")
        if (repo / ".git").exists():
            exists, is_head_anc = _commit_is_valid_and_ancestor(repo, res_commit)
            if not exists:
                raise ValueError(f"Resolution commit {res_commit!r} does not exist in repository")
            if not is_head_anc:
                raise ValueError(
                    f"Resolution commit {res_commit!r} is not an ancestor of current HEAD {rec['gitLive']['headSha']}"
                )
            baseline_head = entry.get("headSha")
            if baseline_head and not _is_ancestor_of(repo, str(baseline_head), res_commit):
                raise ValueError(
                    f"Resolution commit {res_commit!r} does not descend from handover baseline headSha={baseline_head}"
                )

        res_tree_hash = ec.get_commit_tree_hash(repo, res_commit) if (repo / ".git").exists() else None
        res_source_sha = (
            ec.compute_commit_source_tree_sha256(repo, res_commit)
            if (repo / ".git").exists()
            else rec["sourceTreeSha256Live"]
        )

        ver = state["verification"]
        ver_rev = ver.get("sourceRevision", {})
        ver_src_sha = ver_rev.get("sourceTreeSha256")
        if args.status in {"reconciled", "resolved"}:
            if rec["gitLive"]["sourceDirty"]:
                raise ValueError(
                    f"Refusing acknowledgement status {args.status!r} while source working tree has uncommitted changes"
                )
            if (
                rec["verificationFreshness"] != "fresh"
                or ver.get("status") != "passed"
                or int(ver.get("checksFailed", 0)) > 0
                or int(ver.get("checksPassed", 0)) <= 0
            ):
                raise ValueError(
                    f"Refusing acknowledgement status {args.status!r} without fresh passing verification evidence "
                    f"(freshness={rec['verificationFreshness']}, status={ver.get('status')})"
                )
            if res_source_sha != ver_src_sha:
                raise ValueError(
                    f"Refusing acknowledgement status {args.status!r}: nominated resolution commit {res_commit} "
                    f"sourceTreeSha256 ({res_source_sha}) does not match verified sourceTreeSha256 ({ver_src_sha})"
                )

        packet_rel: str | None = None
        if args.packet:
            pkt_path = _contained_repo_path(repo, args.packet)
            if not pkt_path.is_file():
                raise FileNotFoundError(f"Associated handover packet not found: {args.packet}")
            raw_pkt = pkt_path.read_text(encoding="utf-8")
            pkt = json.loads(raw_pkt)
            struct_errs = _verify_handover_structure(pkt)
            if struct_errs:
                raise ValueError(f"Associated packet structure/integrity invalid: {struct_errs}")
            trust_hits = _scan_text_trust_boundary(raw_pkt)
            if trust_hits:
                raise ValueError(f"Associated packet failed trust-boundary scan: {trust_hits}")
            if pkt["handoverId"] != hid:
                raise ValueError(
                    f"Associated packet handoverId {pkt['handoverId']!r} does not match --handover-id {hid!r}"
                )
            if pkt["integrity"]["canonicalSha256"] != entry["canonicalSha256"]:
                raise ValueError(
                    f"Associated packet canonicalSha256 {pkt['integrity']['canonicalSha256']} does not match immutable ledger SHA {entry['canonicalSha256']}"
                )
            _verify_packet_repo_identity(pkt, state)
            packet_rel = os.path.relpath(str(pkt_path), str(repo)).replace("\\", "/")

        history = list(entry.get("acknowledgementHistory", []))
        seq = len(history) + 1
        ack_rel = f"{ACK_DIR_REL}/{hid}-ack-{seq:03d}.json"
        ack_path = _contained_repo_path(repo, ack_rel)
        ack_path.parent.mkdir(parents=True, exist_ok=True)
        ack_time = ec._now_iso()

        ack_record: dict[str, Any] = {
            "schemaVersion": "1.0.0",
            "recordType": "handover-acknowledgement",
            "handoverId": hid,
            "sequence": seq,
            "originalPacketSha256": entry["canonicalSha256"],
            "originalHeadSha": entry.get("headSha"),
            "packetPath": packet_rel,
            "repositoryIdentity": dict(state["repositoryIdentity"]),
            "status": args.status,
            "acknowledgedAt": ack_time,
            "acknowledgedBy": args.by,
            "linkedResolutionCommitSha": res_commit,
            "verificationEvidence": {
                "verificationStatus": ver.get("status"),
                "verificationFreshness": rec["verificationFreshness"],
                "resolutionCommitSha": res_commit,
                "resolutionCommitTreeHash": res_tree_hash,
                "resolutionCommitSourceTreeSha256": res_source_sha,
                "verifiedSourceTreeSha256": ver_src_sha,
                "verifiedSourceRevisionHeadSha": ver_rev.get("headSha"),
                "sourceTreeSha256": res_source_sha,
                "validatorCommand": ver.get("validatorCommand"),
            },
            "notes": args.notes,
        }
        ack_record["integrity"] = {"algorithm": "sha256", "canonicalSha256": ec.canonical_sha256(ack_record)}
        ec._atomic_write_text(ack_path, json.dumps(ack_record, indent=2) + "\n")

        history.append(
            {
                "sequence": seq,
                "status": args.status,
                "acknowledgedAt": ack_time,
                "acknowledgedBy": args.by,
                "linkedResolutionCommitSha": res_commit,
                "acknowledgementRecordPath": ack_rel,
                "recordCanonicalSha256": ack_record["integrity"]["canonicalSha256"],
            }
        )
        entry["acknowledgementHistory"] = history
        entry["acknowledgementStatus"] = args.status
        entry["linkedResolutionCommitSha"] = res_commit
        entry["latestAcknowledgementRecordPath"] = ack_rel
        entry["updatedAt"] = ack_time
        if args.notes:
            entry["notes"] = args.notes
        _save_ledger(repo, ledger)

    return 0, {
        "action": "acknowledge",
        "handoverId": hid,
        "originalPacketSha256": entry["canonicalSha256"],
        "acknowledgementStatus": args.status,
        "linkedResolutionCommitSha": res_commit,
        "acknowledgementRecordPath": ack_rel,
        "packetMutated": False,
    }


def cmd_audit(args: argparse.Namespace) -> tuple[int, dict[str, Any]]:
    """Strictly read-only independent multi-dimensional repository & handover audit (never writes files)."""
    repo = Path(args.repo).resolve()
    rec = ec.reconcile_state(
        repo,
        expected_repo_id=args.expected_repo_id,
        live_remote_sha=args.live_remote_sha,
        verify_remote=bool(args.verify_remote),
    )
    state = rec["state"]
    ver = state["verification"]
    git_live = rec["gitLive"]
    findings: list[dict[str, str]] = []

    # Dimension 1: Source verification freshness and passing test evidence.
    source_ver_ok = (
        rec["verificationFreshness"] == "fresh"
        and ver.get("status") == "passed"
        and int(ver.get("checksFailed", 0)) == 0
        and int(ver.get("checksPassed", 0)) > 0
    )
    if rec["verificationFreshness"] != "fresh":
        findings.append(
            {
                "severity": "High",
                "rule": "verification_not_fresh",
                "detail": f"verificationFreshness={rec['verificationFreshness']}",
            }
        )
    elif not source_ver_ok:
        findings.append(
            {
                "severity": "High",
                "rule": "verification_not_passed",
                "detail": f"status={ver.get('status')}, passed={ver.get('checksPassed')}, failed={ver.get('checksFailed')}",
            }
        )

    # Dimension 2: Remote publication readiness & clean working tree.
    if git_live["remoteSyncState"] in {"behind", "diverged"}:
        findings.append(
            {
                "severity": "High",
                "rule": "remote_history_diverged_or_behind",
                "detail": f"remoteSyncState={git_live['remoteSyncState']} (behind={git_live['behindCommits']}, ahead={git_live['unpushedCommits']})",
            }
        )
    if git_live["dirty"]:
        findings.append(
            {
                "severity": "Medium",
                "rule": "uncommitted_local_changes",
                "detail": f"Working tree dirty (sourceDirty={git_live['sourceDirty']}, metadataDirty={git_live['metadataDirty']})",
            }
        )
    if not (git_live["remoteSyncSource"] == "live_remote_verified" and git_live["remoteSyncState"] == "in_sync_live"):
        findings.append(
            {
                "severity": "Medium",
                "rule": "remote_publication_unverified",
                "detail": f"remoteSyncSource={git_live['remoteSyncSource']}, remoteSyncState={git_live['remoteSyncState']}",
            }
        )

    # Dimension 3: Signed handover ledger & acknowledgement record reconciliation.
    ledger_ok, open_handovers, ledger_findings, ledger_meta = _reconcile_ledger_and_acknowledgements(repo, state)
    findings.extend(ledger_findings)
    if open_handovers:
        findings.append(
            {
                "severity": "Medium",
                "rule": "open_unacknowledged_or_unresolved_handovers",
                "detail": ", ".join(open_handovers),
            }
        )

    # Interruption, blocker & unexecuted-check gating (AUD-E5-07).
    if rec.get("interruptedOperation"):
        findings.append(
            {
                "severity": "High",
                "rule": "interrupted_operation_pending",
                "detail": str(rec["interruptedOperation"].get("operationId")),
            }
        )
    if state.get("blockers"):
        findings.append(
            {
                "severity": "Medium",
                "rule": "open_blockers_present",
                "detail": f"{len(state['blockers'])} open blocker(s)",
            }
        )
    unexecuted = [str(u) for u in ver.get("unexecutedChecks", []) if str(u).strip()]
    if unexecuted:
        findings.append(
            {
                "severity": "Medium",
                "rule": "unexecuted_verification_checks_present",
                "detail": f"{len(unexecuted)} unexecuted check(s)",
            }
        )

    # Disclosure & trust-boundary scan across repository files.
    skip_dirs = {".git", "__pycache__", ".venv", "node_modules"}
    disclosure_allowlist = {
        "validate_plugin.py",
        "acceptance_audit.py",
        "eos_continuity.py",
        "eos_handover.py",
        "test_e3_workflows.py",
        "test_e4_continuity.py",
        "test_e5_collaboration.py",
    }
    scanned = 0
    skipped_disclosure_files: list[str] = []
    for root_str, dirs, files in os.walk(repo):
        dirs[:] = sorted(d for d in dirs if d not in skip_dirs)
        root_path = Path(root_str)
        for fname in sorted(files):
            fpath = root_path / fname
            if fpath.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp", ".pyc", ".pyo"}:
                continue
            rel = fpath.relative_to(repo).as_posix()
            if fpath.name in disclosure_allowlist:
                skipped_disclosure_files.append(rel)
                continue
            scanned += 1
            text = fpath.read_text(encoding="utf-8", errors="ignore")
            hits = _scan_text_trust_boundary(text)
            for h in hits:
                findings.append({"severity": "Critical", "rule": h, "detail": rel})

    if args.packet:
        pkt_path = Path(args.packet).resolve()
        raw_pkt = pkt_path.read_text(encoding="utf-8")
        pkt = json.loads(raw_pkt)
        for err in _verify_handover_structure(pkt):
            findings.append({"severity": "High", "rule": "handover_contract_violation", "detail": err})
        for h in _scan_text_trust_boundary(raw_pkt):
            findings.append({"severity": "Critical", "rule": f"packet_{h}", "detail": pkt_path.name})
        if isinstance(pkt, dict) and isinstance(pkt.get("repositoryIdentity"), dict):
            try:
                _verify_packet_repo_identity(pkt, state)
            except (ValueError, KeyError, TypeError) as exc:
                findings.append({"severity": "High", "rule": "packet_repository_identity_mismatch", "detail": str(exc)})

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
        "verdictScope": "automated_pre_acceptance_checks_only",
        "filesScanned": scanned,
        "skippedDisclosureFiles": skipped_disclosure_files,
        "verificationFreshness": rec["verificationFreshness"],
        "remoteSyncSource": git_live["remoteSyncSource"],
        "remoteSyncState": git_live["remoteSyncState"],
        "dimensions": {
            "sourceVerification": {
                "ok": source_ver_ok,
                "verificationFreshness": rec["verificationFreshness"],
                "verificationStatus": ver.get("status"),
                "checksPassed": ver.get("checksPassed"),
                "checksFailed": ver.get("checksFailed"),
            },
            "publicationReadiness": {
                "publishedConfirmed": bool(git_live["synchronized"]),
                "remoteSyncSource": git_live["remoteSyncSource"],
                "remoteSyncState": git_live["remoteSyncState"],
                "dirty": git_live["dirty"],
                "sourceDirty": git_live["sourceDirty"],
                "metadataDirty": git_live["metadataDirty"],
            },
            "ledgerAndMetadataIntegrity": {
                **ledger_meta,
                "metadataTreeSha256": rec["metadataTreeSha256Live"],
            },
            "independentAcceptance": {
                "phaseId": state["currentPhase"]["id"],
                "phaseLifecycleState": state["currentPhase"]["status"],
                "humanAccepted": state["currentPhase"]["status"] == "accepted",
                "automatedAuditGrantsAcceptance": False,
            },
        },
        "findings": findings,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Engineering-OS Bidirectional Handover & Audit CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_exp = sub.add_parser("export", help="Export validated outbound handover packet")
    p_exp.add_argument("--repo", default=".")
    p_exp.add_argument("--expected-repo-id", default=None)
    p_exp.add_argument("--live-remote-sha", default=None)
    p_exp.add_argument("--verify-remote", action="store_true")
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

    p_ack = sub.add_parser("acknowledge", help="Link resolution commit SHA and record immutable acknowledgement")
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
    p_aud.add_argument("--verify-remote", action="store_true")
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
