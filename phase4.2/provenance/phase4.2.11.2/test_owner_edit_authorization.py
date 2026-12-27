"""Synthetic contract tests; no GitHub calls or project record writes are made."""
from __future__ import annotations

import copy
import hashlib
import json
import unittest

from owner_edit_authorization_reference import (
    AuthorizationRejected,
    MARKER,
    evaluate_authorization,
    parse_payload,
)

NOW = "2026-12-27T10:30:00Z"
ISSUED = "2026-12-27T10:00:00Z"
EXPIRES = "2026-12-27T11:00:00Z"
PROHIBITIONS = [
    "NO_KNOWLEDGE_STATE_CHANGE",
    "NO_APPROVAL_STATE_CHANGE",
    "NO_KNOWLEDGE_LAYER_CHANGE",
    "NO_REVIEW_HISTORY_CHANGE",
    "NO_OWNER_APPROVAL_EVENT",
    "NO_CARD_OR_SOURCE_REGISTRY_CHANGE",
    "NO_UNLISTED_RECORD_OR_CANONICAL_ROW_CHANGE",
]


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def fixture():
    before_record = {
        "knowledge_id": "SYNTH-001",
        "knowledge_state": "DRAFT",
        "approval_state": "PENDING",
        "knowledge_layer": "ORGANIZED_KNOWLEDGE",
        "review_history": [{"event_id": "SYNTH-REV-1", "event_type": "CONTENT_REVIEW"}],
        "scope": {"note": "synthetic-before"},
    }
    after_record = copy.deepcopy(before_record)
    after_record["scope"]["note"] = "synthetic-after"
    correction = {
        "correction_id": "SYNTH-CORR-01",
        "record_id": "SYNTH-001",
        "record_path": "fixtures/SYNTH-001.json",
        "before_record_sha256": digest(before_record),
        "changes": [{"pointer": "/scope/note", "before": "synthetic-before", "after": "synthetic-after"}],
    }
    canonical = [{
        "record_id": "SYNTH-001",
        "before_row_sha256": "c" * 64,
        "after_row_sha256": "d" * 64,
        "generator_path": "fixtures/synthetic_generator.py",
        "generator_blob_sha256": "e" * 64,
    }]
    changed_paths = ["fixtures/SYNTH-001.json", "fixtures/canonical.jsonl"]
    policy = {
        "repo_id": 99001,
        "repo_full_name": "synthetic-owner/synthetic-repo",
        "owner_id": 88001,
        "owner_login": "synthetic-owner",
        "pr_number": 31,
        "head_sha": "a" * 40,
        "base_ref": "synthetic-base",
        "base_sha": "b" * 40,
        "expected_comment_url": "https://github.com/synthetic-owner/synthetic-repo/pull/31#issuecomment-701",
        "max_lifetime_seconds": 72 * 60 * 60,
        "corrections": [correction],
        "canonical_effects": canonical,
        "changed_paths": changed_paths,
        "prohibitions": PROHIBITIONS,
        "supersedes_event_id": None,
    }
    payload = {
        "protocol": "OWNER_EDIT_AUTHORIZATION_V1",
        "nonce": "synthetic-nonce-000000000001",
        "issued_at_utc": ISSUED,
        "expires_at_utc": EXPIRES,
        "repository": {"id": policy["repo_id"], "full_name": policy["repo_full_name"]},
        "pull_request": {"number": 31, "head_sha": "a" * 40,
                         "base_ref": "synthetic-base", "base_sha": "b" * 40},
        "corrections": copy.deepcopy(policy["corrections"]),
        "canonical_effects": copy.deepcopy(canonical),
        "changed_paths": changed_paths,
        "prohibitions": PROHIBITIONS,
        "supersedes_event_id": None,
    }
    comment_id = 701
    comment_url = policy["expected_comment_url"]
    body = MARKER + "\n" + json.dumps(payload, sort_keys=True, separators=(",", ":"))
    api = {
        "repository": {"id": policy["repo_id"], "full_name": policy["repo_full_name"],
                       "owner": {"id": policy["owner_id"], "type": "User", "login": policy["owner_login"]}},
        "pull": {"number": policy["pr_number"], "state": "open", "draft": True,
                 "base": {"ref": policy["base_ref"], "sha": policy["base_sha"],
                          "repo": {"id": policy["repo_id"]}},
                 "head": {"sha": policy["head_sha"]}},
        "comment": {"id": comment_id, "body": body, "created_at": ISSUED,
                    "updated_at": ISSUED, "html_url": comment_url,
                    "issue_url": "https://api.github.com/repos/synthetic-owner/synthetic-repo/issues/31",
                    "author_association": "OWNER",
                    "user": {"id": policy["owner_id"], "type": "User", "login": policy["owner_login"]}},
    }
    return {
        "policy": policy,
        "api": api,
        "payload": payload,
        "records_before": {"SYNTH-001": before_record},
        "records_after": {"SYNTH-001": after_record},
        "record_hashes_before": {"SYNTH-001": digest(before_record)},
        "canonical_hashes_before": {"SYNTH-001": "c" * 64},
        "canonical_hashes_after": {"SYNTH-001": "d" * 64},
        "changed_files": set(changed_paths),
        "used_event_ids": set(),
        "used_nonces": set(),
        "revoked_event_ids": set(),
        "now_utc": NOW,
    }


def run(f):
    return evaluate_authorization(**{key: value for key, value in f.items() if key != "payload"})


class OwnerEditAuthorizationTests(unittest.TestCase):
    def assert_rejected(self, f, expected):
        with self.assertRaisesRegex(AuthorizationRejected, expected):
            run(f)

    def test_valid_synthetic_owner_edit_is_accepted_without_lifecycle_change(self):
        f = fixture()
        before = copy.deepcopy(f["records_before"])
        after = copy.deepcopy(f["records_after"])
        self.assertEqual(run(f), "github-comment:99001:701")
        self.assertEqual(f["records_before"], before)
        self.assertEqual(f["records_after"], after)

    def test_identity_unknown_wrong_id_or_author_association_alone_is_rejected(self):
        cases = [
            ({"user": {"id": None, "type": "User", "login": "synthetic-owner"}}, "comment_author_not_verified_owner"),
            ({"user": {"id": 999, "type": "User", "login": "synthetic-owner"}}, "comment_author_not_verified_owner"),
            ({"user": {"id": 88001, "type": "Bot", "login": "synthetic-owner"}}, "comment_author_not_verified_owner"),
            ({"user": {"id": 999, "type": "User", "login": "intruder"}}, "comment_author_not_verified_owner"),
        ]
        for replacement, reason in cases:
            with self.subTest(replacement=replacement):
                f = fixture()
                f["api"]["comment"].update(replacement)
                self.assert_rejected(f, reason)
        f = fixture()
        f["api"]["comment"]["author_association"] = "OWNER"
        f["api"]["comment"]["user"]["id"] = 999
        self.assert_rejected(f, "comment_author_not_verified_owner")
        f = fixture()
        f["api"]["comment"]["author_association"] = "COLLABORATOR"
        self.assert_rejected(f, "comment_author_association_mismatch")

    def test_repository_identity_pr_base_or_head_mismatch_is_rejected(self):
        cases = [
            ("repository", "id", -1, "repository_identity_mismatch"),
            ("repository", "full_name", "other/repo", "repository_identity_mismatch"),
            ("repository_owner", "id", -1, "repository_owner_identity_unverified"),
            ("pull", "number", 32, "target_pr_not_open_draft"),
            ("pull_head", "sha", "f" * 40, "pr_head_mismatch"),
            ("pull_base", "sha", "9" * 40, "pr_base_mismatch"),
        ]
        for area, key, value, reason in cases:
            with self.subTest(area=area, key=key):
                f = fixture()
                target = {
                    "repository": f["api"]["repository"],
                    "repository_owner": f["api"]["repository"]["owner"],
                    "pull": f["api"]["pull"],
                    "pull_head": f["api"]["pull"]["head"],
                    "pull_base": f["api"]["pull"]["base"],
                }[area]
                target[key] = value
                self.assert_rejected(f, reason)

    def test_comment_edit_or_wrong_pr_target_is_rejected(self):
        f = fixture()
        f["api"]["comment"]["updated_at"] = "2026-12-27T10:05:00Z"
        self.assert_rejected(f, "authorization_comment_edited")
        f = fixture()
        f["api"]["comment"]["issue_url"] = "https://api.github.com/repos/synthetic-owner/synthetic-repo/issues/32"
        self.assert_rejected(f, "comment_not_attached_to_target_pr")

    def test_wrong_correction_record_pointer_or_exact_values_is_rejected(self):
        mutations = [
            ("correction_id", "RC-03"),
            ("record_id", "SYNTH-OTHER"),
            ("record_path", "fixtures/OTHER.json"),
            ("pointer", "/scope/other"),
            ("before", "wrong-before"),
            ("after", "wrong-after"),
        ]
        for key, value in mutations:
            with self.subTest(correction_field=key):
                f = fixture()
                bad = copy.deepcopy(f["payload"])
                target = bad["corrections"][0]
                if key in {"pointer", "before", "after"}:
                    target["changes"][0][key] = value
                else:
                    target[key] = value
                f["api"]["comment"]["body"] = MARKER + "\n" + json.dumps(bad, sort_keys=True, separators=(",", ":"))
                self.assert_rejected(f, "correction_scope_or_values_mismatch")
        f = fixture()
        f["records_after"]["SYNTH-001"]["scope"]["note"] = "unlisted-value"
        self.assert_rejected(f, "record_field_value_mismatch")
        f = fixture()
        f["records_after"]["SYNTH-001"]["scope"]["note"] = "synthetic-after"
        f["record_hashes_before"]["SYNTH-001"] = "0" * 64
        self.assert_rejected(f, "record_before_hash_mismatch")
        f = fixture()
        f["api"]["comment"]["body"] = f["api"]["comment"]["body"].replace("synthetic-after", "unauthorized-value")
        self.assert_rejected(f, "correction_scope_or_values_mismatch")

    def test_wrong_canonical_output_or_extra_changed_path_is_rejected(self):
        f = fixture()
        f["canonical_hashes_after"]["SYNTH-001"] = "f" * 64
        self.assert_rejected(f, "canonical_after_hash_mismatch")
        f = fixture()
        f["changed_files"].add("phase4.2/migration/records/UNLISTED.json")
        self.assert_rejected(f, "changed_files_outside_exact_allowlist")
        f = fixture()
        f["canonical_hashes_after"]["SYNTH-OTHER"] = "f" * 64
        self.assert_rejected(f, "unlisted_canonical_row_in_after_set")

    def test_expired_used_revoked_or_replayed_authorization_is_rejected(self):
        f = fixture()
        f["now_utc"] = "2026-12-27T11:00:00Z"
        self.assert_rejected(f, "authorization_not_current")
        f = fixture()
        f["used_event_ids"].add("github-comment:99001:701")
        self.assert_rejected(f, "authorization_already_used_or_revoked")
        f = fixture()
        f["revoked_event_ids"].add("github-comment:99001:701")
        self.assert_rejected(f, "authorization_already_used_or_revoked")
        f = fixture()
        f["used_nonces"].add(f["payload"]["nonce"])
        self.assert_rejected(f, "nonce_already_used")
        f = fixture()
        f["api"]["pull"]["head"]["sha"] = "f" * 40
        self.assert_rejected(f, "pr_head_mismatch")

    def test_replacement_requires_a_new_id_nonce_and_revoked_prior_event(self):
        old_event = "github-comment:99001:700"
        f = fixture()
        f["revoked_event_ids"].add(old_event)
        f["api"]["comment"]["id"] = 702
        new_url = "https://github.com/synthetic-owner/synthetic-repo/pull/31#issuecomment-702"
        f["policy"]["expected_comment_url"] = new_url
        f["api"]["comment"]["html_url"] = new_url
        f["payload"]["nonce"] = "synthetic-replacement-nonce-00002"
        f["payload"]["supersedes_event_id"] = old_event
        f["policy"]["supersedes_event_id"] = old_event
        f["api"]["comment"]["body"] = MARKER + "\n" + json.dumps(f["payload"], sort_keys=True, separators=(",", ":"))
        self.assertEqual(run(f), "github-comment:99001:702")
        f = fixture()
        f["payload"]["supersedes_event_id"] = old_event
        f["policy"]["supersedes_event_id"] = old_event
        f["api"]["comment"]["body"] = MARKER + "\n" + json.dumps(f["payload"], sort_keys=True, separators=(",", ":"))
        self.assert_rejected(f, "replacement_prior_event_not_revoked")

    def test_lifecycle_promotion_review_history_change_and_owner_approval_are_rejected(self):
        for field, value, expected in [
            ("knowledge_state", "APPROVED", "lifecycle_or_review_history_changed"),
            ("approval_state", "APPROVED", "lifecycle_or_review_history_changed"),
            ("knowledge_layer", "OPERATIONAL_KNOWLEDGE", "lifecycle_or_review_history_changed"),
        ]:
            with self.subTest(field=field):
                f = fixture()
                f["records_after"]["SYNTH-001"][field] = value
                self.assert_rejected(f, expected)
        f = fixture()
        f["records_after"]["SYNTH-001"]["review_history"].append({"event_type": "OWNER_APPROVAL"})
        self.assert_rejected(f, "lifecycle_or_review_history_changed|owner_approval_event_present")
        f = fixture()
        f["records_after"]["SYNTH-001"]["review_history"].append({"event_type": "CONTENT_REVIEW"})
        self.assert_rejected(f, "lifecycle_or_review_history_changed")

    def test_duplicate_keys_unknown_payload_fields_and_knowledge_approval_marker_are_rejected(self):
        with self.assertRaisesRegex(AuthorizationRejected, "duplicate_json_key"):
            parse_payload(MARKER + '\n{"protocol":"OWNER_EDIT_AUTHORIZATION_V1","protocol":"OWNER_EDIT_AUTHORIZATION_V1"}')
        f = fixture()
        payload = copy.deepcopy(f["payload"])
        payload["actor"] = "github:synthetic-owner:88001"
        f["api"]["comment"]["body"] = MARKER + "\n" + json.dumps(payload, sort_keys=True, separators=(",", ":"))
        self.assert_rejected(f, "payload_keys_not_exact")
        with self.assertRaisesRegex(AuthorizationRejected, "edit_marker_missing_or_wrong"):
            parse_payload("APPROVE_KNOWLEDGE SYNTH-001@1.0.0")

    def test_schema_is_proposal_only_and_has_no_actor_identity_field(self):
        from pathlib import Path
        schema_path = Path(__file__).with_name("owner_edit_authorization.schema.json")
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        self.assertEqual(schema["properties"]["protocol"]["const"], "OWNER_EDIT_AUTHORIZATION_V1")
        self.assertTrue(schema["additionalProperties"] is False)
        self.assertNotIn("actor", schema["properties"])
        self.assertEqual(schema["$defs"]["field_change"]["properties"]["pointer"]["enum"][-1],
                         "/retrieval/search_fields/5/value")


if __name__ == "__main__":
    unittest.main(verbosity=2)
