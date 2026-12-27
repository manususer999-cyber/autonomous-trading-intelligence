"""Literal, independently authored synthetic fixtures for protocol contract tests."""
from __future__ import annotations

import copy
import json
import tempfile
from pathlib import Path
from typing import Any

from owner_edit_authorization_v1 import (
    MARKER,
    REQUIRED_PROHIBITIONS,
    SQLiteConsumptionLedger,
    digest,
    revision_binding,
)

ISSUED = "2026-12-27T09:00:00Z"
EXPIRES = "2026-12-27T11:00:00Z"
NOW = "2026-12-27T10:00:00Z"
NONCE = "synthetic-nonce-00000000000001"
RECORD_PATH = "fixtures/synthetic/record-01.json"
CANONICAL_PATH = "fixtures/synthetic/canonical-rows.jsonl"
GENERATOR_PATH = "fixtures/synthetic/generator-01.py"
EVENT_ID = "synthetic-comment:7001:8001"


def _payload(policy: dict[str, Any], nonce: str = NONCE) -> dict[str, Any]:
    return {
        "protocol": "OWNER_EDIT_AUTHORIZATION_V1",
        "nonce": nonce,
        "issued_at_utc": ISSUED,
        "expires_at_utc": EXPIRES,
        "repository": {"id": policy["repo_id"], "full_name": policy["repo_full_name"]},
        "pull_request": {
            "number": policy["pr_number"],
            "base_ref": policy["base_ref"],
            "base_sha": policy["base_sha"],
            "head_sha": policy["head_sha"],
        },
        "corrections": copy.deepcopy(policy["corrections"]),
        "canonical_effects": copy.deepcopy(policy["canonical_effects"]),
        "changed_paths": copy.deepcopy(policy["changed_paths"]),
        "prohibitions": copy.deepcopy(policy["prohibitions"]),
        "supersedes_event_id": None,
    }


def _body(policy: dict[str, Any], nonce: str = NONCE) -> str:
    return MARKER + "\n" + json.dumps(_payload(policy, nonce), sort_keys=True, separators=(",", ":"))


def new_case(*, expired: bool = False) -> dict[str, Any]:
    before = {
        "record_id": "SYNTH-REC-01",
        "knowledge_state": "DRAFT",
        "approval_state": "PENDING",
        "knowledge_layer": "ORGANIZED_KNOWLEDGE",
        "review_history": [{"event_id": "SYNTH-REVIEW-01", "event_type": "CONTENT_REVIEW"}],
        "metadata": {"note": "before-note"},
    }
    after = copy.deepcopy(before)
    after["metadata"]["note"] = "after-note"
    canonical_before = {
        "knowledge_id": "SYNTH-REC-01",
        "knowledge_state": "DRAFT",
        "approval_state": "PENDING",
        "knowledge_layer": "ORGANIZED_KNOWLEDGE",
        "review_history": copy.deepcopy(before["review_history"]),
        "metadata": {"note": "before-note"},
    }
    canonical_after = copy.deepcopy(canonical_before)
    canonical_after["metadata"]["note"] = "after-note"

    policy = {
        "fixture_kind": "synthetic",
        "repo_id": 7001,
        "repo_full_name": "synthetic-owner/synthetic-repo",
        "owner_id": 7002,
        "owner_login": "synthetic-owner",
        "pr_number": 31,
        "base_ref": "synthetic-base",
        "base_sha": "a" * 40,
        "head_sha": "b" * 40,
        "expected_comment_url": "https://github.invalid/synthetic-owner/synthetic-repo/pull/31#issuecomment-8001",
        "expected_issue_url": "https://api.github.invalid/repos/synthetic-owner/synthetic-repo/issues/31",
        "max_lifetime_seconds": 72 * 60 * 60,
        "prohibitions": list(REQUIRED_PROHIBITIONS),
        "corrections": [{
            "correction_id": "SYNTH-CORR-01",
            "record_id": "SYNTH-REC-01",
            "record_path": RECORD_PATH,
            "before_record_sha256": digest(before),
            "after_record_sha256": digest(after),
            "changes": [{"pointer": "/metadata/note", "before": "before-note", "after": "after-note"}],
        }],
        "canonical_effects": [{
            "record_id": "SYNTH-REC-01",
            "output_path": CANONICAL_PATH,
            "generator_path": GENERATOR_PATH,
            "generator_sha256": digest({"synthetic_generator_source": "version-1"}),
            "before_row_sha256": digest(canonical_before),
            "after_row_sha256": digest(canonical_after),
        }],
        "changed_paths": [RECORD_PATH, CANONICAL_PATH],
    }
    api = {
        "fixture_kind": "synthetic",
        "repository": {
            "id": 7001,
            "full_name": "synthetic-owner/synthetic-repo",
            "owner": {"id": 7002, "login": "synthetic-owner", "type": "User"},
        },
        "pull": {
            "number": 31,
            "state": "open",
            "draft": True,
            "base": {"ref": "synthetic-base", "sha": "a" * 40, "repo": {"id": 7001}},
            "head": {"sha": "b" * 40},
        },
        "authenticated_actor": {"id": 7002, "login": "synthetic-owner", "type": "User"},
        "generator_evidence": {
            GENERATOR_PATH: digest({"synthetic_generator_source": "version-1"}),
        },
        "comment": {
            "id": 8001,
            "user": {"id": 7002, "login": "synthetic-owner", "type": "User"},
            "author_association": "OWNER",
            "html_url": "https://github.invalid/synthetic-owner/synthetic-repo/pull/31#issuecomment-8001",
            "issue_url": "https://api.github.invalid/repos/synthetic-owner/synthetic-repo/issues/31",
            "created_at": ISSUED,
            "updated_at": ISSUED,
        },
    }
    expires_at = "2026-12-27T09:30:00Z" if expired else EXPIRES
    # Expiry is bound in the payload and local ledger; an expired case still has a valid issue time.
    body_payload = _payload(policy)
    body_payload["expires_at_utc"] = expires_at
    api["comment"]["body"] = MARKER + "\n" + json.dumps(body_payload, sort_keys=True, separators=(",", ":"))

    tempdir = tempfile.TemporaryDirectory(prefix="owner-edit-synthetic-")
    root = Path(tempdir.name)
    ledger = SQLiteConsumptionLedger(root / "ledger.sqlite3", workspace_root=root)
    binding = revision_binding(policy)
    ledger.register(
        event_id=EVENT_ID,
        nonce=NONCE,
        revision_binding=binding,
        expires_at_utc=expires_at,
        created_at_utc=ISSUED,
    )
    return {
        "policy": policy,
        "api": api,
        "records_before": {"SYNTH-REC-01": before},
        "records_after": {"SYNTH-REC-01": after},
        "canonical_before": {"SYNTH-REC-01": canonical_before},
        "canonical_after": {"SYNTH-REC-01": canonical_after},
        "changed_paths": set(policy["changed_paths"]),
        "ledger": ledger,
        "tempdir": tempdir,
        "event_id": EVENT_ID,
        "nonce": NONCE,
        "expires_at": expires_at,
    }


def refresh_comment(case: dict[str, Any], *, nonce: str | None = None) -> None:
    case["api"]["comment"]["body"] = _body(case["policy"], nonce or case["nonce"])


def verify_case(case: dict[str, Any], *, now_utc: str = NOW) -> str:
    from owner_edit_authorization_v1 import verify_and_consume

    return verify_and_consume(
        policy=case["policy"],
        api=case["api"],
        records_before=case["records_before"],
        records_after=case["records_after"],
        canonical_before=case["canonical_before"],
        canonical_after=case["canonical_after"],
        changed_paths=case["changed_paths"],
        ledger=case["ledger"],
        now_utc=now_utc,
    )


def close_case(case: dict[str, Any]) -> None:
    case["tempdir"].cleanup()
