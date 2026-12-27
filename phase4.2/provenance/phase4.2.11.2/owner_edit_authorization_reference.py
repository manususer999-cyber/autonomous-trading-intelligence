"""Synthetic-only contract evaluator for OWNER_EDIT_AUTHORIZATION_V1.

This module performs no network I/O, reads no project records, and cannot create
or consume a live authorization. It is not imported by production retrieval.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from typing import Any

MARKER = "PHASE4-OWNER-EDIT-AUTHORIZATION-V1"
PROTOCOL = "OWNER_EDIT_AUTHORIZATION_V1"
LIFECYCLE_FIELDS = ("knowledge_state", "approval_state", "knowledge_layer", "review_history")


class AuthorizationRejected(ValueError):
    pass


def _no_duplicate_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise AuthorizationRejected(f"duplicate_json_key:{key}")
        result[key] = value
    return result


def parse_payload(comment_body: str) -> dict[str, Any]:
    if not isinstance(comment_body, str):
        raise AuthorizationRejected("comment_body_not_text")
    lines = comment_body.splitlines()
    if len(lines) < 2 or lines[0] != MARKER:
        raise AuthorizationRejected("edit_marker_missing_or_wrong")
    raw = "\n".join(lines[1:])
    try:
        value = json.loads(raw, object_pairs_hook=_no_duplicate_pairs)
    except (json.JSONDecodeError, TypeError) as exc:
        raise AuthorizationRejected(f"invalid_strict_json:{exc}") from exc
    if not isinstance(value, dict):
        raise AuthorizationRejected("payload_must_be_object")
    return value


def _utc(value: Any) -> datetime:
    if not isinstance(value, str) or not value.endswith("Z"):
        raise AuthorizationRejected("timestamp_must_be_utc_z")
    try:
        return datetime.fromisoformat(value[:-1] + "+00:00")
    except ValueError as exc:
        raise AuthorizationRejected("timestamp_invalid") from exc


def _json_digest(value: Any) -> str:
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _pointer_value(document: Any, pointer: str) -> Any:
    if not isinstance(pointer, str) or not pointer.startswith("/"):
        raise AuthorizationRejected("patch_pointer_must_be_absolute_json_pointer")
    value = document
    for raw_part in pointer[1:].split("/"):
        part = raw_part.replace("~1", "/").replace("~0", "~")
        try:
            value = value[int(part)] if isinstance(value, list) else value[part]
        except (KeyError, IndexError, ValueError, TypeError) as exc:
            raise AuthorizationRejected(f"patch_pointer_missing:{pointer}") from exc
    return value


def _leaf_map(value: Any, prefix: str = "") -> dict[str, Any]:
    if isinstance(value, dict) and value:
        result: dict[str, Any] = {}
        for key, child in value.items():
            escaped = str(key).replace("~", "~0").replace("/", "~1")
            result.update(_leaf_map(child, prefix + "/" + escaped))
        return result
    if isinstance(value, list) and value:
        result = {}
        for index, child in enumerate(value):
            result.update(_leaf_map(child, prefix + "/" + str(index)))
        return result
    return {prefix or "/": value}


def _changed_leaf_values(before: Any, after: Any) -> dict[str, tuple[Any, Any]]:
    left, right = _leaf_map(before), _leaf_map(after)
    return {path: (left.get(path), right.get(path)) for path in left.keys() | right.keys()
            if left.get(path) != right.get(path) or (path in left) != (path in right)}


def evaluate_authorization(
    *,
    policy: dict[str, Any],
    api: dict[str, Any],
    used_event_ids: set[str],
    used_nonces: set[str],
    revoked_event_ids: set[str],
    records_before: dict[str, dict[str, Any]],
    records_after: dict[str, dict[str, Any]],
    record_hashes_before: dict[str, str],
    canonical_hashes_before: dict[str, str],
    canonical_hashes_after: dict[str, str],
    changed_files: set[str],
    now_utc: str,
) -> str:
    """Return a synthetic event ID on success; otherwise reject with a reason.

    `api` must contain GitHub-shaped `repository`, `pull`, and `comment` objects.
    All trusted identity comes from those API-shaped objects and `policy`, never
    from an `actor` field in the comment JSON.
    """
    repo = api.get("repository", {})
    owner = repo.get("owner", {})
    pull = api.get("pull", {})
    base = pull.get("base", {})
    base_repo = base.get("repo", {})
    head = pull.get("head", {})
    comment = api.get("comment", {})
    user = comment.get("user", {})

    if repo.get("id") != policy.get("repo_id") or repo.get("full_name") != policy.get("repo_full_name"):
        raise AuthorizationRejected("repository_identity_mismatch")
    if owner.get("id") != policy.get("owner_id") or owner.get("type") != "User":
        raise AuthorizationRejected("repository_owner_identity_unverified")
    if repo.get("owner", {}).get("login") != policy.get("owner_login"):
        raise AuthorizationRejected("repository_owner_login_mismatch")
    if pull.get("number") != policy.get("pr_number") or pull.get("state") != "open" or pull.get("draft") is not True:
        raise AuthorizationRejected("target_pr_not_open_draft")
    if base.get("ref") != policy.get("base_ref") or base.get("sha") != policy.get("base_sha"):
        raise AuthorizationRejected("pr_base_mismatch")
    if base_repo.get("id") != policy.get("repo_id"):
        raise AuthorizationRejected("pr_base_repository_mismatch")
    if head.get("sha") != policy.get("head_sha"):
        raise AuthorizationRejected("pr_head_mismatch")

    comment_id = comment.get("id")
    if not isinstance(comment_id, int) or comment_id <= 0:
        raise AuthorizationRejected("github_comment_id_missing")
    event_id = f"github-comment:{policy['repo_id']}:{comment_id}"
    if event_id in used_event_ids or event_id in revoked_event_ids:
        raise AuthorizationRejected("authorization_already_used_or_revoked")
    if user.get("id") != policy.get("owner_id") or user.get("type") != "User":
        raise AuthorizationRejected("comment_author_not_verified_owner")
    if user.get("login") != owner.get("login") or comment.get("author_association") != "OWNER":
        raise AuthorizationRejected("comment_author_association_mismatch")
    if comment.get("issue_url", "").rstrip("/").endswith(f"/issues/{policy['pr_number']}") is False:
        raise AuthorizationRejected("comment_not_attached_to_target_pr")
    if comment.get("html_url") != policy.get("expected_comment_url"):
        raise AuthorizationRejected("comment_url_mismatch")
    if comment.get("updated_at") != comment.get("created_at"):
        raise AuthorizationRejected("authorization_comment_edited")

    payload = parse_payload(comment.get("body"))
    required_keys = {
        "protocol", "nonce", "issued_at_utc", "expires_at_utc", "repository",
        "pull_request", "corrections", "canonical_effects", "changed_paths", "prohibitions",
        "supersedes_event_id",
    }
    if set(payload) != required_keys:
        raise AuthorizationRejected("payload_keys_not_exact")
    if payload.get("protocol") != PROTOCOL:
        raise AuthorizationRejected("protocol_type_mismatch")
    supersedes = payload.get("supersedes_event_id")
    if supersedes != policy.get("supersedes_event_id"):
        raise AuthorizationRejected("replacement_reference_mismatch")
    if supersedes is not None and supersedes not in revoked_event_ids:
        raise AuthorizationRejected("replacement_prior_event_not_revoked")
    nonce = payload.get("nonce")
    if not isinstance(nonce, str) or not re.fullmatch(r"[A-Za-z0-9_-]{20,128}", nonce):
        raise AuthorizationRejected("nonce_invalid")
    if nonce in used_nonces:
        raise AuthorizationRejected("nonce_already_used")
    if payload.get("repository") != {"id": policy["repo_id"], "full_name": policy["repo_full_name"]}:
        raise AuthorizationRejected("payload_repository_mismatch")
    expected_pr = {"number": policy["pr_number"], "head_sha": policy["head_sha"],
                   "base_ref": policy["base_ref"], "base_sha": policy["base_sha"]}
    if payload.get("pull_request") != expected_pr:
        raise AuthorizationRejected("payload_pr_pin_mismatch")
    if payload.get("corrections") != policy.get("corrections"):
        raise AuthorizationRejected("correction_scope_or_values_mismatch")
    if payload.get("canonical_effects") != policy.get("canonical_effects"):
        raise AuthorizationRejected("canonical_effects_mismatch")
    if payload.get("changed_paths") != policy.get("changed_paths"):
        raise AuthorizationRejected("changed_paths_mismatch")
    if payload.get("prohibitions") != policy.get("prohibitions"):
        raise AuthorizationRejected("prohibitions_mismatch")

    created = _utc(comment.get("created_at"))
    issued = _utc(payload.get("issued_at_utc"))
    expires = _utc(payload.get("expires_at_utc"))
    now = _utc(now_utc)
    max_lifetime = int(policy.get("max_lifetime_seconds", 72 * 60 * 60))
    if issued != created or issued > now or expires <= now or expires <= issued:
        raise AuthorizationRejected("authorization_not_current")
    if (expires - issued).total_seconds() > max_lifetime:
        raise AuthorizationRejected("authorization_lifetime_exceeds_limit")

    expected_ids = {item["record_id"] for item in policy["corrections"]}
    if set(records_before) != set(records_after):
        raise AuthorizationRejected("record_set_changed")
    if expected_ids - set(records_before):
        raise AuthorizationRejected("authorized_record_missing")
    correction_by_id = {item["record_id"]: item for item in policy["corrections"]}
    for record_id in records_before:
        before = records_before[record_id]
        after = records_after[record_id]
        for field in LIFECYCLE_FIELDS:
            if before.get(field) != after.get(field):
                raise AuthorizationRejected(f"lifecycle_or_review_history_changed:{record_id}:{field}")
        if any(event.get("event_type") == "OWNER_APPROVAL" for event in after.get("review_history", [])
               if isinstance(event, dict)):
            raise AuthorizationRejected(f"owner_approval_event_present:{record_id}")
        if record_id not in correction_by_id:
            if before != after:
                raise AuthorizationRejected(f"unlisted_record_changed:{record_id}")
            continue
        correction = correction_by_id[record_id]
        if record_hashes_before.get(record_id) != correction.get("before_record_sha256"):
            raise AuthorizationRejected(f"record_before_hash_mismatch:{record_id}")
        expected_changes = {item["pointer"]: (item["before"], item["after"])
                            for item in correction["changes"]}
        actual_changes = _changed_leaf_values(before, after)
        if set(actual_changes) != set(expected_changes):
            raise AuthorizationRejected(f"record_diff_outside_allowlist:{record_id}")
        for pointer, pair in expected_changes.items():
            if actual_changes[pointer] != pair:
                raise AuthorizationRejected(f"record_field_value_mismatch:{record_id}:{pointer}")
            if _pointer_value(before, pointer) != pair[0] or _pointer_value(after, pointer) != pair[1]:
                raise AuthorizationRejected(f"record_pointer_value_mismatch:{record_id}:{pointer}")

    if changed_files != set(policy.get("changed_paths", [])):
        raise AuthorizationRejected("changed_files_outside_exact_allowlist")
    for effect in policy["canonical_effects"]:
        row_id = effect["record_id"]
        if canonical_hashes_before.get(row_id) != effect["before_row_sha256"]:
            raise AuthorizationRejected(f"canonical_before_hash_mismatch:{row_id}")
        if canonical_hashes_after.get(row_id) != effect["after_row_sha256"]:
            raise AuthorizationRejected(f"canonical_after_hash_mismatch:{row_id}")
    if set(canonical_hashes_before) != {e["record_id"] for e in policy["canonical_effects"]}:
        raise AuthorizationRejected("unlisted_canonical_row_in_before_set")
    if set(canonical_hashes_after) != {e["record_id"] for e in policy["canonical_effects"]}:
        raise AuthorizationRejected("unlisted_canonical_row_in_after_set")

    return event_id
