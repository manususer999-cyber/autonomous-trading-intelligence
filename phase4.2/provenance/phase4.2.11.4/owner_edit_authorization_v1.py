"""Synthetic-only OWNER_EDIT_AUTHORIZATION_V1 verifier and local ledger.

This module has no network client, no production-path access, no record writer,
no canonical generator, and no integration with knowledge approval.
It rejects non-synthetic repository, record, and path scopes by design.
"""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any

MARKER = "PHASE4-OWNER-EDIT-AUTHORIZATION-V1"
PROTOCOL = "OWNER_EDIT_AUTHORIZATION_V1"
LIFECYCLE_FIELDS = ("knowledge_state", "approval_state", "knowledge_layer", "review_history")
REQUIRED_PAYLOAD_KEYS = {
    "protocol", "nonce", "issued_at_utc", "expires_at_utc", "repository",
    "pull_request", "corrections", "canonical_effects", "changed_paths",
    "prohibitions", "supersedes_event_id",
}
REQUIRED_PROHIBITIONS = [
    "NO_KNOWLEDGE_STATE_CHANGE",
    "NO_APPROVAL_STATE_CHANGE",
    "NO_KNOWLEDGE_LAYER_CHANGE",
    "NO_REVIEW_HISTORY_CHANGE",
    "NO_OWNER_APPROVAL_EVENT",
    "NO_UNLISTED_RECORD_OR_CANONICAL_ROW_CHANGE",
]


class ProtocolRejected(ValueError):
    """A synthetic authorization failed a fail-closed contract check."""


class LedgerRejected(ValueError):
    """A local authorization ledger state disallows the requested operation."""


class LedgerUnavailable(RuntimeError):
    """The local ledger could not be read or updated safely."""


def _json_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def digest(value: Any) -> str:
    return hashlib.sha256(_json_bytes(value)).hexdigest()


def _strict_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in pairs:
        if key in out:
            raise ProtocolRejected(f"duplicate_json_key:{key}")
        out[key] = value
    return out


def _reject_nonstandard_constant(value: str) -> None:
    raise ProtocolRejected(f"nonstandard_json_constant:{value}")


def parse_comment_body(body: Any) -> dict[str, Any]:
    if not isinstance(body, str):
        raise ProtocolRejected("comment_body_not_text")
    lines = body.splitlines()
    if len(lines) != 2 or lines[0] != MARKER:
        raise ProtocolRejected("comment_marker_or_shape_invalid")
    try:
        payload = json.loads(lines[1], object_pairs_hook=_strict_object, parse_constant=_reject_nonstandard_constant)
    except ProtocolRejected:
        raise
    except (json.JSONDecodeError, TypeError) as exc:
        raise ProtocolRejected("payload_json_invalid") from exc
    if not isinstance(payload, dict) or set(payload) != REQUIRED_PAYLOAD_KEYS:
        raise ProtocolRejected("payload_keys_not_exact")
    return payload


def _utc(value: Any) -> datetime:
    if not isinstance(value, str) or not value.endswith("Z"):
        raise ProtocolRejected("timestamp_must_be_utc_z")
    try:
        return datetime.fromisoformat(value[:-1] + "+00:00").astimezone(timezone.utc)
    except (TypeError, ValueError) as exc:
        raise ProtocolRejected("timestamp_invalid") from exc


def _path(value: Any, field: str) -> str:
    if not isinstance(value, str) or "\\" in value:
        raise ProtocolRejected(f"{field}_invalid")
    pure = PurePosixPath(value)
    if pure.is_absolute() or ".." in pure.parts or str(pure) != value:
        raise ProtocolRejected(f"{field}_invalid")
    # A synthetic authorization can refer only to synthetic fixture artifacts.
    if len(pure.parts) < 3 or pure.parts[:2] != ("fixtures", "synthetic"):
        raise ProtocolRejected(f"{field}_outside_synthetic_fixture_root")
    if any(part in {"phase4.2", "migration", "cards", "canonical_records.jsonl"} for part in pure.parts):
        raise ProtocolRejected(f"{field}_production_path_denied")
    return value


def _pointer_value(document: Any, pointer: str) -> Any:
    if not isinstance(pointer, str) or not pointer.startswith("/"):
        raise ProtocolRejected("pointer_invalid")
    current = document
    for raw in pointer[1:].split("/"):
        if re.search(r"~(?![01])", raw):
            raise ProtocolRejected(f"pointer_escape_invalid:{pointer}")
        key = raw.replace("~1", "/").replace("~0", "~")
        try:
            current = current[int(key)] if isinstance(current, list) else current[key]
        except (KeyError, IndexError, TypeError, ValueError) as exc:
            raise ProtocolRejected(f"pointer_missing:{pointer}") from exc
    return current


def _flatten(value: Any, prefix: str = "") -> dict[str, Any]:
    if isinstance(value, dict) and value:
        out: dict[str, Any] = {}
        for key, child in value.items():
            escaped = str(key).replace("~", "~0").replace("/", "~1")
            out.update(_flatten(child, prefix + "/" + escaped))
        return out
    if isinstance(value, list) and value:
        out = {}
        for index, child in enumerate(value):
            out.update(_flatten(child, prefix + "/" + str(index)))
        return out
    return {prefix or "/": value}


def _changed(before: Any, after: Any) -> dict[str, tuple[Any, Any]]:
    left, right = _flatten(before), _flatten(after)
    missing = object()
    result: dict[str, tuple[Any, Any]] = {}
    for pointer in left.keys() | right.keys():
        old, new = left.get(pointer, missing), right.get(pointer, missing)
        if old != new:
            result[pointer] = (old, new)
    return result


def revision_binding(policy: dict[str, Any]) -> str:
    """Digest all immutable revision and allowed-scope pins for one fixture."""
    binding = {
        "repo_id": policy["repo_id"],
        "repo_full_name": policy["repo_full_name"],
        "pr_number": policy["pr_number"],
        "base_ref": policy["base_ref"],
        "base_sha": policy["base_sha"],
        "head_sha": policy["head_sha"],
        "corrections": policy["corrections"],
        "canonical_effects": policy["canonical_effects"],
        "changed_paths": policy["changed_paths"],
        "prohibitions": policy["prohibitions"],
    }
    return digest(binding)


def _validate_synthetic_policy(policy: dict[str, Any], api: dict[str, Any]) -> None:
    if not isinstance(policy, dict) or not isinstance(api, dict):
        raise ProtocolRejected("policy_or_api_structure_invalid")
    if policy.get("fixture_kind") != "synthetic" or api.get("fixture_kind") != "synthetic":
        raise ProtocolRejected("synthetic_fixture_marker_required")
    full_name = policy.get("repo_full_name")
    if not isinstance(full_name, str) or len(full_name.split("/")) != 2 or not all(
        part.startswith("synthetic-") for part in full_name.split("/")
    ):
        raise ProtocolRejected("non_synthetic_repository_denied")
    if not isinstance(policy.get("repo_id"), int) or policy["repo_id"] <= 0:
        raise ProtocolRejected("synthetic_repo_id_invalid")
    if not isinstance(policy.get("owner_id"), int) or policy["owner_id"] <= 0:
        raise ProtocolRejected("synthetic_owner_id_invalid")
    if not isinstance(policy.get("owner_login"), str) or not policy["owner_login"].startswith("synthetic-"):
        raise ProtocolRejected("non_synthetic_owner_denied")
    if not isinstance(policy.get("pr_number"), int) or policy["pr_number"] <= 0:
        raise ProtocolRejected("synthetic_pr_number_invalid")
    corrections = policy.get("corrections")
    if not isinstance(corrections, list) or not corrections or not all(isinstance(item, dict) for item in corrections):
        raise ProtocolRejected("correction_scope_missing")
    correction_ids = [item.get("correction_id") for item in corrections]
    record_ids = [item.get("record_id") for item in corrections]
    record_paths = [item.get("record_path") for item in corrections]
    if not all(isinstance(value, str) for value in correction_ids + record_ids + record_paths):
        raise ProtocolRejected("correction_identity_or_path_invalid")
    if len(set(correction_ids)) != len(correction_ids) or len(set(record_ids)) != len(record_ids):
        raise ProtocolRejected("duplicate_correction_or_record_id")
    if len(set(record_paths)) != len(record_paths):
        raise ProtocolRejected("duplicate_record_path")
    for correction in corrections:
        if not isinstance(correction.get("record_id"), str) or not correction["record_id"].startswith("SYNTH-"):
            raise ProtocolRejected("non_synthetic_record_denied")
        if not isinstance(correction.get("correction_id"), str) or not correction["correction_id"].startswith("SYNTH-"):
            raise ProtocolRejected("non_synthetic_correction_denied")
        _path(correction.get("record_path"), "record_path")
    effects = policy.get("canonical_effects")
    if not isinstance(effects, list) or not effects or not all(isinstance(item, dict) for item in effects):
        raise ProtocolRejected("canonical_effect_scope_missing")
    effect_ids = [item.get("record_id") for item in effects]
    output_paths = [item.get("output_path") for item in effects]
    if not all(isinstance(value, str) for value in effect_ids + output_paths):
        raise ProtocolRejected("canonical_identity_or_output_invalid")
    if len(set(effect_ids)) != len(effect_ids) or len(set(output_paths)) != len(output_paths):
        raise ProtocolRejected("duplicate_canonical_effect_or_output")
    for effect in effects:
        if not isinstance(effect.get("record_id"), str) or not effect["record_id"].startswith("SYNTH-"):
            raise ProtocolRejected("non_synthetic_canonical_row_denied")
        _path(effect.get("output_path"), "canonical_output_path")
        _path(effect.get("generator_path"), "generator_path")
    changed = policy.get("changed_paths")
    if not isinstance(changed, list) or not changed or not all(isinstance(item, str) for item in changed):
        raise ProtocolRejected("changed_path_scope_missing")
    if len(set(changed)) != len(changed):
        raise ProtocolRejected("duplicate_changed_path")
    for changed_path in changed:
        _path(changed_path, "changed_path")


def _verify_identity_and_pr(policy: dict[str, Any], api: dict[str, Any]) -> dict[str, Any]:
    repo = api.get("repository", {})
    if not isinstance(repo, dict):
        raise ProtocolRejected("repository_api_shape_invalid")
    owner = repo.get("owner", {})
    pull = api.get("pull", {})
    if not isinstance(owner, dict) or not isinstance(pull, dict):
        raise ProtocolRejected("repository_owner_or_pr_shape_invalid")
    base = pull.get("base", {})
    head = pull.get("head", {})
    comment = api.get("comment", {})
    if not isinstance(base, dict) or not isinstance(head, dict) or not isinstance(comment, dict):
        raise ProtocolRejected("pr_or_comment_shape_invalid")
    user = comment.get("user", {})
    actor = api.get("authenticated_actor", {})
    if not isinstance(user, dict) or not isinstance(actor, dict):
        raise ProtocolRejected("comment_user_or_actor_shape_invalid")
    base_repo = base.get("repo", {})
    if not isinstance(base_repo, dict):
        raise ProtocolRejected("pr_base_repository_shape_invalid")
    if repo.get("id") != policy["repo_id"] or repo.get("full_name") != policy["repo_full_name"]:
        raise ProtocolRejected("repository_identity_mismatch")
    if owner.get("id") != policy["owner_id"] or owner.get("type") != "User" or owner.get("login") != policy["owner_login"]:
        raise ProtocolRejected("repository_owner_identity_mismatch")
    if actor.get("id") != policy["owner_id"] or actor.get("type") != "User" or actor.get("login") != policy["owner_login"]:
        raise ProtocolRejected("authenticated_actor_not_owner")
    if pull.get("number") != policy["pr_number"] or pull.get("state") != "open" or pull.get("draft") is not True:
        raise ProtocolRejected("pr_not_expected_open_draft")
    if base_repo.get("id") != policy["repo_id"]:
        raise ProtocolRejected("pr_base_repository_mismatch")
    if base.get("ref") != policy["base_ref"] or base.get("sha") != policy["base_sha"]:
        raise ProtocolRejected("pr_base_revision_mismatch")
    if head.get("sha") != policy["head_sha"]:
        raise ProtocolRejected("pr_head_revision_mismatch")
    if user.get("id") != policy["owner_id"] or user.get("type") != "User" or user.get("login") != policy["owner_login"]:
        raise ProtocolRejected("comment_author_identity_mismatch")
    if comment.get("author_association") != "OWNER":
        raise ProtocolRejected("comment_author_association_mismatch")
    comment_id = comment.get("id")
    if not isinstance(comment_id, int) or comment_id <= 0:
        raise ProtocolRejected("synthetic_comment_id_invalid")
    if comment.get("html_url") != policy.get("expected_comment_url"):
        raise ProtocolRejected("comment_url_mismatch")
    if comment.get("issue_url") != policy.get("expected_issue_url"):
        raise ProtocolRejected("comment_issue_url_mismatch")
    if comment.get("updated_at") != comment.get("created_at"):
        raise ProtocolRejected("comment_edited")
    return comment


def _verify_payload(policy: dict[str, Any], api: dict[str, Any], payload: dict[str, Any], now_utc: str) -> tuple[str, str, str]:
    if payload.get("protocol") != PROTOCOL:
        raise ProtocolRejected("protocol_type_mismatch")
    nonce = payload.get("nonce")
    if not isinstance(nonce, str) or not re.fullmatch(r"[A-Za-z0-9_-]{20,128}", nonce):
        raise ProtocolRejected("nonce_invalid")
    if payload.get("repository") != {"id": policy["repo_id"], "full_name": policy["repo_full_name"]}:
        raise ProtocolRejected("payload_repository_mismatch")
    expected_pr = {"number": policy["pr_number"], "base_ref": policy["base_ref"],
                   "base_sha": policy["base_sha"], "head_sha": policy["head_sha"]}
    if payload.get("pull_request") != expected_pr:
        raise ProtocolRejected("payload_pr_revision_mismatch")
    for key in ("corrections", "canonical_effects", "changed_paths", "prohibitions"):
        if payload.get(key) != policy.get(key):
            raise ProtocolRejected(f"payload_{key}_mismatch")
    if payload.get("prohibitions") != REQUIRED_PROHIBITIONS:
        raise ProtocolRejected("non_promotion_prohibitions_mismatch")
    if payload.get("supersedes_event_id") is not None:
        raise ProtocolRejected("replacement_not_enabled_in_synthetic_v1")
    comment = api["comment"]
    issued = _utc(payload.get("issued_at_utc"))
    expires = _utc(payload.get("expires_at_utc"))
    created = _utc(comment.get("created_at"))
    now = _utc(now_utc)
    if issued != created or issued > now or expires <= issued:
        raise ProtocolRejected("authorization_timestamps_invalid")
    if (expires - issued).total_seconds() > int(policy.get("max_lifetime_seconds", 72 * 60 * 60)):
        raise ProtocolRejected("authorization_lifetime_exceeds_limit")
    event_id = f"synthetic-comment:{policy['repo_id']}:{comment['id']}"
    return event_id, nonce, expires.isoformat().replace("+00:00", "Z")


def verify_and_consume(
    *,
    policy: dict[str, Any],
    api: dict[str, Any],
    records_before: dict[str, dict[str, Any]],
    records_after: dict[str, dict[str, Any]],
    canonical_before: dict[str, dict[str, Any]],
    canonical_after: dict[str, dict[str, Any]],
    changed_paths: set[str],
    ledger: "SQLiteConsumptionLedger",
    now_utc: str,
) -> str:
    """Verify synthetic API/payload/data pins, then atomically consume once.

    This evaluator cannot fetch GitHub data or apply an authorized edit. The API
    object must be a synthetic fixture. Real repository identities are rejected.
    """
    if not isinstance(changed_paths, set) or not all(isinstance(path, str) for path in changed_paths):
        raise ProtocolRejected("changed_path_input_invalid")
    input_maps = (records_before, records_after, canonical_before, canonical_after)
    if not all(isinstance(mapping, dict) for mapping in input_maps):
        raise ProtocolRejected("record_or_canonical_input_structure_invalid")
    if not all(isinstance(value, dict) for mapping in input_maps for value in mapping.values()):
        raise ProtocolRejected("record_or_canonical_object_not_mapping")
    _validate_synthetic_policy(policy, api)
    comment = _verify_identity_and_pr(policy, api)
    payload = parse_comment_body(comment.get("body"))
    event_id, nonce, expires_at = _verify_payload(policy, api, payload, now_utc)
    generator_evidence = api.get("generator_evidence")
    if not isinstance(generator_evidence, dict):
        raise ProtocolRejected("generator_evidence_missing")
    for effect in policy["canonical_effects"]:
        if generator_evidence.get(effect["generator_path"]) != effect.get("generator_sha256"):
            raise ProtocolRejected("generator_identity_mismatch")

    expected_record_ids = {item["record_id"] for item in policy["corrections"]}
    if set(records_before) != expected_record_ids or set(records_after) != expected_record_ids:
        raise ProtocolRejected("record_set_not_exact")
    correction_by_id = {item["record_id"]: item for item in policy["corrections"]}
    for record_id, correction in correction_by_id.items():
        before, after = records_before[record_id], records_after[record_id]
        if before.get("record_id") != record_id or after.get("record_id") != record_id:
            raise ProtocolRejected("record_object_identity_mismatch")
        if digest(before) != correction.get("before_record_sha256"):
            raise ProtocolRejected(f"record_before_hash_mismatch:{record_id}")
        if digest(after) != correction.get("after_record_sha256"):
            raise ProtocolRejected(f"record_after_hash_mismatch:{record_id}")
        if any(isinstance(event, dict) and event.get("event_type") == "OWNER_APPROVAL"
               for event in after.get("review_history", []) if isinstance(after.get("review_history", []), list)):
            raise ProtocolRejected("owner_approval_event_present")
        for field in LIFECYCLE_FIELDS:
            if before.get(field) != after.get(field):
                raise ProtocolRejected(f"lifecycle_field_changed:{field}")
        if not isinstance(after.get("review_history", []), list):
            raise ProtocolRejected("review_history_not_list")
        changes = correction.get("changes")
        if not isinstance(changes, list) or not changes or not all(isinstance(item, dict) for item in changes):
            raise ProtocolRejected("correction_pointers_missing_or_duplicated")
        if not all(isinstance(item.get("pointer"), str) for item in changes):
            raise ProtocolRejected("correction_pointer_invalid")
        expected_changes = {item["pointer"]: (item.get("before"), item.get("after")) for item in changes}
        if len(expected_changes) != len(changes):
            raise ProtocolRejected("correction_pointers_missing_or_duplicated")
        actual_changes = _changed(before, after)
        if set(actual_changes) != set(expected_changes):
            raise ProtocolRejected(f"record_diff_outside_allowlist:{record_id}")
        for pointer, pair in expected_changes.items():
            if actual_changes[pointer] != pair:
                raise ProtocolRejected(f"record_value_diff_mismatch:{record_id}:{pointer}")
            if _pointer_value(before, pointer) != pair[0] or _pointer_value(after, pointer) != pair[1]:
                raise ProtocolRejected(f"record_pointer_value_mismatch:{record_id}:{pointer}")

    expected_ids = {item["record_id"] for item in policy["canonical_effects"]}
    if set(canonical_before) != expected_ids or set(canonical_after) != expected_ids:
        raise ProtocolRejected("canonical_row_set_not_exact")
    for effect in policy["canonical_effects"]:
        record_id = effect["record_id"]
        before_row, after_row = canonical_before[record_id], canonical_after[record_id]
        if digest(before_row) != effect.get("before_row_sha256"):
            raise ProtocolRejected(f"canonical_before_hash_mismatch:{record_id}")
        if digest(after_row) != effect.get("after_row_sha256"):
            raise ProtocolRejected(f"canonical_after_hash_mismatch:{record_id}")
        if before_row.get("knowledge_id") != record_id or after_row.get("knowledge_id") != record_id:
            raise ProtocolRejected("canonical_row_identity_mismatch")
        if any(isinstance(event, dict) and event.get("event_type") == "OWNER_APPROVAL"
               for event in after_row.get("review_history", []) if isinstance(after_row.get("review_history", []), list)):
            raise ProtocolRejected("canonical_owner_approval_event_present")
        for field in LIFECYCLE_FIELDS:
            if before_row.get(field) != after_row.get(field):
                raise ProtocolRejected(f"canonical_lifecycle_field_changed:{field}")

    expected_paths = set(policy["changed_paths"])
    if changed_paths != expected_paths or len(policy["changed_paths"]) != len(expected_paths):
        raise ProtocolRejected("changed_path_set_not_exact")
    if not expected_ids.issubset(expected_record_ids):
        raise ProtocolRejected("canonical_scope_exceeds_authorized_records")
    required_paths = {item["record_path"] for item in policy["corrections"]}
    required_paths.update(item["output_path"] for item in policy["canonical_effects"])
    if not required_paths.issubset(expected_paths):
        raise ProtocolRejected("changed_paths_omit_record_or_canonical_output")
    for path in changed_paths:
        _path(path, "changed_path")
    for effect in policy["canonical_effects"]:
        if effect["output_path"] not in expected_paths:
            raise ProtocolRejected("canonical_output_outside_scope")
        _path(effect["generator_path"], "generator_path")
        if not re.fullmatch(r"[0-9a-f]{64}", effect.get("generator_sha256", "")):
            raise ProtocolRejected("generator_identity_hash_invalid")

    binding = revision_binding(policy)
    ledger.consume(event_id=event_id, nonce=nonce, revision_binding=binding,
                   expires_at_utc=expires_at, now_utc=now_utc)
    return event_id


class SQLiteConsumptionLedger:
    """Disposable SQLite ledger; requires a marked temporary fixture directory.

    This local backend is for isolated tests only. It is not a production ledger,
    not tamper-proof against its host administrator, and not suitable for shared
    multi-host authorization without an independently reviewed backend.
    """

    def __init__(self, database_path: str | Path, *, workspace_root: str | Path):
        root = Path(workspace_root).resolve()
        db = Path(database_path).resolve()
        try:
            if not root.is_dir() or not root.name.startswith("owner-edit-synthetic-"):
                raise LedgerUnavailable("workspace_not_marked_synthetic_temporary_root")
            if db.parent != root or db.name != "ledger.sqlite3":
                raise LedgerUnavailable("ledger_path_outside_synthetic_temporary_root")
            if db.exists() and not db.is_file():
                raise LedgerUnavailable("ledger_path_not_regular_file")
            self.database_path = db
            self.workspace_root = root
            with closing(self._connect()) as conn:
                conn.execute("PRAGMA journal_mode=WAL")
                conn.executescript(
                    """
                    CREATE TABLE IF NOT EXISTS authorizations (
                        event_id TEXT PRIMARY KEY,
                        nonce TEXT NOT NULL UNIQUE,
                        revision_binding TEXT NOT NULL,
                        expires_at_utc TEXT NOT NULL,
                        status TEXT NOT NULL CHECK(status IN ('ACTIVE','CONSUMED','REVOKED','EXPIRED')),
                        created_at_utc TEXT NOT NULL,
                        consumed_at_utc TEXT,
                        revoked_at_utc TEXT
                    );
                    CREATE TABLE IF NOT EXISTS audit_history (
                        sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                        event_id TEXT NOT NULL REFERENCES authorizations(event_id),
                        action TEXT NOT NULL,
                        at_utc TEXT NOT NULL,
                        detail TEXT NOT NULL
                    );
                    """
                )
        except LedgerUnavailable:
            raise
        except (OSError, sqlite3.Error) as exc:
            raise LedgerUnavailable("ledger_initialization_failed") from exc
        except Exception as exc:
            raise LedgerUnavailable("ledger_initialization_failed_closed") from exc

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.database_path), timeout=10, isolation_level=None)
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA busy_timeout=10000")
        conn.execute("PRAGMA synchronous=FULL")
        return conn

    def _after_state_update(self, conn: sqlite3.Connection) -> None:
        """Subclasses may override only in tests to simulate interruption."""
        return None

    def register(self, *, event_id: str, nonce: str, revision_binding: str,
                 expires_at_utc: str, created_at_utc: str) -> None:
        if not event_id.startswith("synthetic-comment:") or not nonce.startswith("synthetic-nonce-"):
            raise LedgerRejected("synthetic_event_and_nonce_required")
        expiry, created = _utc(expires_at_utc), _utc(created_at_utc)
        if expiry <= created:
            raise LedgerRejected("expiry_must_follow_creation")
        try:
            with closing(self._connect()) as conn:
                conn.execute("BEGIN IMMEDIATE")
                conn.execute(
                    "INSERT INTO authorizations(event_id,nonce,revision_binding,expires_at_utc,status,created_at_utc) VALUES(?,?,?,?,?,?)",
                    (event_id, nonce, revision_binding, expires_at_utc, "ACTIVE", created_at_utc),
                )
                conn.execute("INSERT INTO audit_history(event_id,action,at_utc,detail) VALUES(?,?,?,?)",
                             (event_id, "REGISTERED", created_at_utc, revision_binding))
                conn.commit()
        except sqlite3.IntegrityError as exc:
            raise LedgerRejected("duplicate_event_id_or_nonce") from exc
        except (OSError, sqlite3.Error) as exc:
            raise LedgerUnavailable("ledger_register_failed") from exc
        except Exception as exc:
            raise LedgerUnavailable("ledger_register_failed_closed") from exc

    def consume(self, *, event_id: str, nonce: str, revision_binding: str,
                expires_at_utc: str, now_utc: str) -> None:
        now = _utc(now_utc)
        expired = False
        try:
            with closing(self._connect()) as conn:
                conn.execute("BEGIN IMMEDIATE")
                row = conn.execute(
                    "SELECT nonce,revision_binding,expires_at_utc,status FROM authorizations WHERE event_id=?",
                    (event_id,),
                ).fetchone()
                if row is None:
                    raise LedgerRejected("authorization_not_registered")
                stored_nonce, stored_binding, stored_expiry, status = row
                if status != "ACTIVE":
                    raise LedgerRejected(f"authorization_status_{status.lower()}")
                if stored_nonce != nonce:
                    raise LedgerRejected("nonce_mismatch")
                if stored_binding != revision_binding:
                    raise LedgerRejected("revision_binding_mismatch")
                if stored_expiry != expires_at_utc:
                    raise LedgerRejected("expiry_binding_mismatch")
                if now >= _utc(stored_expiry):
                    conn.execute("UPDATE authorizations SET status='EXPIRED' WHERE event_id=? AND status='ACTIVE'", (event_id,))
                    conn.execute("INSERT INTO audit_history(event_id,action,at_utc,detail) VALUES(?,?,?,?)",
                                 (event_id, "EXPIRED", now_utc, "expiry reached before consumption"))
                    conn.commit()
                    expired = True
                else:
                    changed = conn.execute(
                        "UPDATE authorizations SET status='CONSUMED',consumed_at_utc=? WHERE event_id=? AND status='ACTIVE'",
                        (now_utc, event_id),
                    ).rowcount
                    if changed != 1:
                        raise LedgerRejected("atomic_consume_lost_race")
                    self._after_state_update(conn)
                    conn.execute("INSERT INTO audit_history(event_id,action,at_utc,detail) VALUES(?,?,?,?)",
                                 (event_id, "CONSUMED", now_utc, revision_binding))
                    conn.commit()
        except LedgerRejected:
            raise
        except (OSError, sqlite3.Error) as exc:
            raise LedgerUnavailable("ledger_consume_failed_closed") from exc
        except Exception as exc:
            raise LedgerUnavailable("ledger_consume_failed_closed") from exc
        if expired:
            raise LedgerRejected("authorization_expired")

    def revoke(self, *, event_id: str, now_utc: str, reason: str) -> None:
        if not isinstance(reason, str) or not reason.strip():
            raise LedgerRejected("revocation_reason_required")
        try:
            with closing(self._connect()) as conn:
                conn.execute("BEGIN IMMEDIATE")
                row = conn.execute("SELECT status FROM authorizations WHERE event_id=?", (event_id,)).fetchone()
                if row is None:
                    raise LedgerRejected("authorization_not_registered")
                if row[0] != "ACTIVE":
                    raise LedgerRejected(f"authorization_status_{row[0].lower()}")
                changed = conn.execute(
                    "UPDATE authorizations SET status='REVOKED',revoked_at_utc=? WHERE event_id=? AND status='ACTIVE'",
                    (now_utc, event_id),
                ).rowcount
                if changed != 1:
                    raise LedgerRejected("atomic_revoke_lost_race")
                conn.execute("INSERT INTO audit_history(event_id,action,at_utc,detail) VALUES(?,?,?,?)",
                             (event_id, "REVOKED", now_utc, reason.strip()))
                conn.commit()
        except LedgerRejected:
            raise
        except (OSError, sqlite3.Error) as exc:
            raise LedgerUnavailable("ledger_revoke_failed_closed") from exc
        except Exception as exc:
            raise LedgerUnavailable("ledger_revoke_failed_closed") from exc

    def status(self, event_id: str) -> str:
        try:
            with closing(self._connect()) as conn:
                row = conn.execute("SELECT status FROM authorizations WHERE event_id=?", (event_id,)).fetchone()
                if row is None:
                    raise LedgerRejected("authorization_not_registered")
                return str(row[0])
        except LedgerRejected:
            raise
        except (OSError, sqlite3.Error) as exc:
            raise LedgerUnavailable("ledger_status_unavailable") from exc

    def audit(self, event_id: str) -> list[dict[str, str]]:
        try:
            with closing(self._connect()) as conn:
                rows = conn.execute(
                    "SELECT action,at_utc,detail FROM audit_history WHERE event_id=? ORDER BY sequence",
                    (event_id,),
                ).fetchall()
                return [{"action": a, "at_utc": t, "detail": d} for a, t, d in rows]
        except sqlite3.Error as exc:
            raise LedgerUnavailable("ledger_audit_unavailable") from exc
