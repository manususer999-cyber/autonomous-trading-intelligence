from __future__ import annotations

import copy
import json
import unittest

from owner_edit_authorization_v1 import (
    LedgerRejected,
    ProtocolRejected,
    REQUIRED_PROHIBITIONS,
    digest,
)
from fixtures import NOW, close_case, new_case, refresh_comment, verify_case


class ProtocolContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.case = new_case()
        self.addCleanup(close_case, self.case)

    def reject(self, reason: str) -> None:
        with self.assertRaisesRegex(ProtocolRejected, reason):
            verify_case(self.case)

    def test_01_exact_synthetic_authorization_is_consumed_once(self) -> None:
        self.assertEqual(verify_case(self.case), self.case["event_id"])
        self.assertEqual(self.case["ledger"].status(self.case["event_id"]), "CONSUMED")
        self.assertEqual([row["action"] for row in self.case["ledger"].audit(self.case["event_id"])],
                         ["REGISTERED", "CONSUMED"])

    def test_02_invalid_numeric_owner_identity_is_rejected(self) -> None:
        self.case["api"]["repository"]["owner"]["id"] = 9902
        self.reject("repository_owner_identity_mismatch")

    def test_03_forged_owner_association_is_rejected(self) -> None:
        self.case["api"]["comment"]["author_association"] = "COLLABORATOR"
        self.reject("comment_author_association_mismatch")

    def test_04_comment_login_and_numeric_id_mismatch_is_rejected(self) -> None:
        self.case["api"]["comment"]["user"]["login"] = "synthetic-impostor"
        self.reject("comment_author_identity_mismatch")

    def test_05_authenticated_actor_must_match_owner_id_and_login(self) -> None:
        self.case["api"]["authenticated_actor"]["id"] = 9999
        self.reject("authenticated_actor_not_owner")

    def test_06_wrong_repository_identity_is_rejected(self) -> None:
        self.case["api"]["repository"]["id"] = 7999
        self.reject("repository_identity_mismatch")

    def test_07_wrong_pull_request_number_is_rejected(self) -> None:
        self.case["api"]["pull"]["number"] = 32
        self.reject("pr_not_expected_open_draft")

    def test_08_changed_base_revision_is_rejected(self) -> None:
        self.case["api"]["pull"]["base"]["sha"] = "c" * 40
        self.reject("pr_base_revision_mismatch")

    def test_09_changed_pull_request_head_is_rejected_before_consumption(self) -> None:
        self.case["api"]["pull"]["head"]["sha"] = "d" * 40
        self.reject("pr_head_revision_mismatch")
        self.assertEqual(self.case["ledger"].status(self.case["event_id"]), "ACTIVE")

    def test_10_changed_record_before_hash_is_rejected(self) -> None:
        self.case["records_before"]["SYNTH-REC-01"]["metadata"]["note"] = "tampered-before"
        self.reject("record_before_hash_mismatch")

    def test_11_changed_correction_value_is_rejected(self) -> None:
        self.case["policy"]["corrections"][0]["changes"][0]["after"] = "not-the-authorized-after-value"
        refresh_comment(self.case)
        with self.assertRaisesRegex(ProtocolRejected, "record_value_diff_mismatch"):
            verify_case(self.case)

    def test_12_candidate_record_path_is_rejected_without_access(self) -> None:
        self.case["policy"]["corrections"][0]["record_path"] = "/".join(
            ("phase4.2", "migration", "records", "synthetic-only-name.json")
        )
        self.reject("record_path_outside_synthetic_fixture_root")

    def test_13_production_canonical_filename_is_rejected(self) -> None:
        self.case["policy"]["canonical_effects"][0]["output_path"] = "fixtures/synthetic/canonical_records.jsonl"
        self.reject("canonical_output_path_production_path_denied")

    def test_14_unauthorized_changed_path_set_is_rejected(self) -> None:
        self.case["policy"]["changed_paths"].append("fixtures/synthetic/unlisted.json")
        refresh_comment(self.case)
        with self.assertRaisesRegex(ProtocolRejected, "changed_path_set_not_exact"):
            verify_case(self.case)

    def test_15_generator_is_identity_pinned_not_a_changed_file(self) -> None:
        self.assertNotIn(self.case["policy"]["canonical_effects"][0]["generator_path"],
                         self.case["policy"]["changed_paths"])
        self.assertEqual(verify_case(self.case), self.case["event_id"])

    def test_16_expired_authorization_is_rejected_and_marked_expired(self) -> None:
        close_case(self.case)
        self.case = new_case(expired=True)
        self.addCleanup(close_case, self.case)
        with self.assertRaisesRegex(LedgerRejected, "authorization_expired"):
            verify_case(self.case, now_utc=NOW)
        self.assertEqual(self.case["ledger"].status(self.case["event_id"]), "EXPIRED")

    def test_17_edited_comment_is_rejected(self) -> None:
        self.case["api"]["comment"]["updated_at"] = "2026-12-27T09:01:00Z"
        self.reject("comment_edited")

    def test_18_duplicate_json_keys_are_rejected(self) -> None:
        self.case["api"]["comment"]["body"] = 'PHASE4-OWNER-EDIT-AUTHORIZATION-V1\n{"protocol":"first","protocol":"second"}'
        with self.assertRaisesRegex(ProtocolRejected, "duplicate_json_key:protocol"):
            verify_case(self.case)

    def test_19_approval_marker_or_extra_payload_field_is_rejected(self) -> None:
        body = self.case["api"]["comment"]["body"].splitlines()[1]
        payload = json.loads(body)
        payload["approval_event"] = "SYNTHETIC_PROMOTION_ATTEMPT"
        self.case["api"]["comment"]["body"] = "PHASE4-OWNER-EDIT-AUTHORIZATION-V1\n" + json.dumps(payload, sort_keys=True, separators=(",", ":"))
        self.reject("payload_keys_not_exact")

    def test_20_knowledge_state_promotion_is_rejected(self) -> None:
        after = self.case["records_after"]["SYNTH-REC-01"]
        after["knowledge_state"] = "APPROVED"
        self.case["policy"]["corrections"][0]["after_record_sha256"] = digest(after)
        refresh_comment(self.case)
        with self.assertRaisesRegex(ProtocolRejected, "lifecycle_field_changed:knowledge_state"):
            verify_case(self.case)

    def test_21_approval_state_promotion_is_rejected(self) -> None:
        after = self.case["records_after"]["SYNTH-REC-01"]
        after["approval_state"] = "APPROVED"
        self.case["policy"]["corrections"][0]["after_record_sha256"] = digest(after)
        refresh_comment(self.case)
        with self.assertRaisesRegex(ProtocolRejected, "lifecycle_field_changed:approval_state"):
            verify_case(self.case)

    def test_22_knowledge_layer_change_is_rejected(self) -> None:
        after = self.case["records_after"]["SYNTH-REC-01"]
        after["knowledge_layer"] = "SYNTHETIC_OTHER_LAYER"
        self.case["policy"]["corrections"][0]["after_record_sha256"] = digest(after)
        refresh_comment(self.case)
        with self.assertRaisesRegex(ProtocolRejected, "lifecycle_field_changed:knowledge_layer"):
            verify_case(self.case)

    def test_23_review_history_mutation_is_rejected(self) -> None:
        after = self.case["records_after"]["SYNTH-REC-01"]
        after["review_history"].append({"event_id": "SYNTH-REVIEW-02", "event_type": "CONTENT_REVIEW"})
        self.case["policy"]["corrections"][0]["after_record_sha256"] = digest(after)
        refresh_comment(self.case)
        with self.assertRaisesRegex(ProtocolRejected, "lifecycle_field_changed:review_history"):
            verify_case(self.case)

    def test_24_owner_approval_event_is_rejected(self) -> None:
        after = self.case["records_after"]["SYNTH-REC-01"]
        after["review_history"].append({"event_id": "SYNTH-REVIEW-02", "event_type": "OWNER_APPROVAL"})
        self.case["policy"]["corrections"][0]["after_record_sha256"] = digest(after)
        refresh_comment(self.case)
        with self.assertRaisesRegex(ProtocolRejected, "owner_approval_event_present"):
            verify_case(self.case)

    def test_25_canonical_row_lifecycle_change_is_rejected(self) -> None:
        row = self.case["canonical_after"]["SYNTH-REC-01"]
        row["approval_state"] = "APPROVED"
        effect = self.case["policy"]["canonical_effects"][0]
        effect["after_row_sha256"] = digest(row)
        refresh_comment(self.case)
        with self.assertRaisesRegex(ProtocolRejected, "canonical_lifecycle_field_changed:approval_state"):
            verify_case(self.case)

    def test_26_revision_reuse_on_another_head_is_rejected(self) -> None:
        verify_case(self.case)
        self.assertEqual(self.case["ledger"].status(self.case["event_id"]), "CONSUMED")
        self.case["api"]["pull"]["head"]["sha"] = "e" * 40
        with self.assertRaisesRegex(ProtocolRejected, "pr_head_revision_mismatch"):
            verify_case(self.case)

    def test_27_malformed_policy_structure_fails_closed(self) -> None:
        self.case["policy"]["corrections"] = [None]
        with self.assertRaisesRegex(ProtocolRejected, "correction_scope_missing"):
            verify_case(self.case)

    def test_28_path_traversal_is_rejected(self) -> None:
        self.case["policy"]["corrections"][0]["record_path"] = "fixtures/synthetic/../record.json"
        with self.assertRaisesRegex(ProtocolRejected, "record_path_invalid"):
            verify_case(self.case)

    def test_29_owner_approval_prohibition_is_exact(self) -> None:
        self.case["policy"]["prohibitions"] = list(REQUIRED_PROHIBITIONS[:-1])
        refresh_comment(self.case)
        self.reject("non_promotion_prohibitions_mismatch")

    def test_30_payload_correction_id_must_match_the_pinned_id(self) -> None:
        payload = json.loads(self.case["api"]["comment"]["body"].splitlines()[1])
        payload["corrections"][0]["correction_id"] = "SYNTH-CORR-UNLISTED"
        self.case["api"]["comment"]["body"] = "PHASE4-OWNER-EDIT-AUTHORIZATION-V1\n" + json.dumps(payload, sort_keys=True, separators=(",", ":"))
        self.reject("payload_corrections_mismatch")

    def test_31_record_object_identity_must_match_record_map_key(self) -> None:
        before = self.case["records_before"]["SYNTH-REC-01"]
        before["record_id"] = "SYNTH-REC-OTHER"
        self.case["policy"]["corrections"][0]["before_record_sha256"] = digest(before)
        refresh_comment(self.case)
        with self.assertRaisesRegex(ProtocolRejected, "record_object_identity_mismatch"):
            verify_case(self.case)

    def test_32_canonical_before_row_hash_is_enforced(self) -> None:
        self.case["canonical_before"]["SYNTH-REC-01"]["metadata"]["note"] = "tampered-canonical"
        with self.assertRaisesRegex(ProtocolRejected, "canonical_before_hash_mismatch"):
            verify_case(self.case)

    def test_33_generator_evidence_must_match_pinned_generator_digest(self) -> None:
        path = self.case["policy"]["canonical_effects"][0]["generator_path"]
        self.case["api"]["generator_evidence"][path] = "0" * 64
        with self.assertRaisesRegex(ProtocolRejected, "generator_identity_mismatch"):
            verify_case(self.case)

    def test_34_canonical_output_must_be_in_the_exact_changed_path_set(self) -> None:
        self.case["policy"]["canonical_effects"][0]["output_path"] = "fixtures/synthetic/other-output.jsonl"
        refresh_comment(self.case)
        with self.assertRaisesRegex(ProtocolRejected, "changed_paths_omit_record_or_canonical_output"):
            verify_case(self.case)

    def test_35_comment_url_must_match_the_expected_synthetic_comment(self) -> None:
        self.case["api"]["comment"]["html_url"] = "https://github.invalid/other/comment"
        self.reject("comment_url_mismatch")

    def test_36_authenticated_actor_type_must_be_user(self) -> None:
        self.case["api"]["authenticated_actor"]["type"] = "Bot"
        self.reject("authenticated_actor_not_owner")

    def test_37_nonstandard_json_numeric_constant_is_rejected(self) -> None:
        self.case["api"]["comment"]["body"] = "PHASE4-OWNER-EDIT-AUTHORIZATION-V1\n{" + '"x":NaN}'
        with self.assertRaisesRegex(ProtocolRejected, "nonstandard_json_constant:NaN"):
            verify_case(self.case)

    def test_38_expiry_beyond_policy_window_is_rejected(self) -> None:
        payload = json.loads(self.case["api"]["comment"]["body"].splitlines()[1])
        payload["expires_at_utc"] = "2026-12-31T00:00:00Z"
        self.case["api"]["comment"]["body"] = "PHASE4-OWNER-EDIT-AUTHORIZATION-V1\n" + json.dumps(payload, sort_keys=True, separators=(",", ":"))
        self.reject("authorization_lifetime_exceeds_limit")

    def test_39_malformed_pull_request_base_repository_fails_closed(self) -> None:
        self.case["api"]["pull"]["base"]["repo"] = None
        self.reject("pr_base_repository_shape_invalid")


if __name__ == "__main__":
    unittest.main()
