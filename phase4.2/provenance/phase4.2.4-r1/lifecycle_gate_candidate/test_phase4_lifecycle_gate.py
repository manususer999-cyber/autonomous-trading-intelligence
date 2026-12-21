from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from phase4_lifecycle_gate import operational_eligibility

APPROVER = "TEST_FIXTURE_APPROVER"
SOURCE = {
    "source_id": "TEST-SOURCE-001",
    "title": "TEST_FIXTURE source",
    "provider_or_author": "TEST_FIXTURE_AUTHOR",
    "uri": "https://example.invalid/test-fixture",
    "source_type": "TEST_FIXTURE",
    "claim_locator": "TEST_FIXTURE: section 1",
    "archive_hash": "sha256:" + "a" * 64,
    "support_verdict": "DIRECT_SUPPORT_WITHIN_SCOPE",
}
CLAIM = {
    "claim_id": "TEST-CLAIM-001",
    "text": "Synthetic lifecycle gate test claim; not knowledge.",
    "claim_type": "FACT",
    "evidence_type": "DIRECT_SOURCE_STATEMENT",
    "evidence_strength": "MODERATE",
    "evidence_rationale": "TEST_FIXTURE only; synthetic test rationale.",
    "review_disposition": "RETAIN_WITHIN_SCOPE",
    "reviewer_support_verdict": "DIRECT_SUPPORT_WITHIN_SCOPE",
    "source_refs": [SOURCE],
}
OWNER_EVENT = {
    "event_id": "TEST-EVENT-001",
    "event_type": "OWNER_APPROVAL",
    "actor": APPROVER,
    "timestamp_utc": "2026-12-19T00:00:00Z",
    "reference": "TEST_FIXTURE: never a real approval",
    "outcome": "APPROVED",
    "rationale": "TEST_FIXTURE only; never a real approval.",
    "commit_sha": "b" * 40,
}


def valid_fixture() -> dict:
    return {
        "knowledge_id": "TEST_FIXTURE_APPROVED_001",
        "knowledge_state": "APPROVED",
        "approval_state": "APPROVED",
        "knowledge_layer": "OPERATIONAL_KNOWLEDGE",
        "verification_status": "APPROVED",
        "legacy_knowledge_layer": "OPERATIONAL_KNOWLEDGE",
        "record_sources": [SOURCE],
        "claims": [CLAIM],
        "review_history": [OWNER_EVENT],
        "fixture_marker": "TEST_FIXTURE",
    }


class CanonicalLifecycleGateTests(unittest.TestCase):
    def test_complete_authorized_test_fixture_passes(self):
        allowed, reasons = operational_eligibility(valid_fixture(), {APPROVER})
        self.assertTrue(allowed, reasons)

    def test_no_trusted_approver_configuration_fails_closed(self):
        allowed, reasons = operational_eligibility(valid_fixture(), set())
        self.assertFalse(allowed)
        self.assertIn("trusted_approver_allowlist_unconfigured", reasons)

    def test_each_nonapproved_knowledge_state_is_excluded(self):
        for state in ("RAW_SOURCE", "DRAFT", "TESTABLE_HYPOTHESIS", "VALIDATED_CANDIDATE", "CONFLICTED", "REJECTED", "SUPERSEDED"):
            with self.subTest(knowledge_state=state):
                row = valid_fixture()
                row["knowledge_state"] = state
                row["verification_status"] = "APPROVED"  # legacy status must not grant eligibility
                allowed, reasons = operational_eligibility(row, {APPROVER})
                self.assertFalse(allowed)
                self.assertTrue(any(reason.startswith("knowledge_state_not_approved:") for reason in reasons))

    def test_each_nonapproved_approval_state_is_excluded(self):
        for state in ("NOT_REQUESTED", "PENDING", "REVOKED"):
            with self.subTest(approval_state=state):
                row = valid_fixture()
                row["approval_state"] = state
                allowed, reasons = operational_eligibility(row, {APPROVER})
                self.assertFalse(allowed)
                self.assertTrue(any(reason.startswith("approval_state_not_approved:") for reason in reasons))

    def test_legacy_approved_and_operational_values_cannot_override_pending_canonical_state(self):
        row = valid_fixture()
        row.update(knowledge_state="DRAFT", approval_state="PENDING")
        row["verification_status"] = "APPROVED"
        row["legacy_knowledge_layer"] = "OPERATIONAL_KNOWLEDGE"
        allowed, reasons = operational_eligibility(row, {APPROVER})
        self.assertFalse(allowed)
        self.assertIn("knowledge_state_not_approved:DRAFT", reasons)
        self.assertIn("approval_state_not_approved:PENDING", reasons)

    def test_conflicting_legacy_state_fails_closed(self):
        row = valid_fixture()
        row["verification_status"] = "DRAFT"
        allowed, reasons = operational_eligibility(row, {APPROVER})
        self.assertFalse(allowed)
        self.assertIn("legacy_status_conflicts_with_canonical_state", reasons)

    def test_missing_canonical_fields_fail_closed(self):
        for field in ("knowledge_state", "approval_state", "knowledge_layer"):
            with self.subTest(field=field):
                row = valid_fixture()
                del row[field]
                allowed, reasons = operational_eligibility(row, {APPROVER})
                self.assertFalse(allowed)
                self.assertTrue(any(reason.startswith(f"missing_canonical_state:{field}") for reason in reasons))

    def test_wrong_knowledge_layer_is_excluded(self):
        row = valid_fixture()
        row["knowledge_layer"] = "ORGANIZED_KNOWLEDGE"
        allowed, reasons = operational_eligibility(row, {APPROVER})
        self.assertFalse(allowed)
        self.assertIn("knowledge_layer_not_operational", reasons)

    def test_claim_level_suspension_blocks_record(self):
        row = valid_fixture()
        row["claims"] = [{**CLAIM, "review_disposition": "SUSPEND", "reviewer_support_verdict": "UNSUPPORTED_SUSPEND"}]
        allowed, reasons = operational_eligibility(row, {APPROVER})
        self.assertFalse(allowed)
        self.assertIn("claim_0_disposition_not_operational:SUSPEND", reasons)
        self.assertIn("claim_0_support_not_operational:UNSUPPORTED_SUSPEND", reasons)

    def test_rejected_or_unassessed_claim_disposition_blocks_record(self):
        for disposition in ("REJECTED", "UNASSESSED", "SUSPEND"):
            with self.subTest(disposition=disposition):
                row = valid_fixture()
                row["claims"] = [{**CLAIM, "review_disposition": disposition}]
                allowed, reasons = operational_eligibility(row, {APPROVER})
                self.assertFalse(allowed)
                self.assertTrue(any(reason.startswith("claim_0_disposition_not_operational:") for reason in reasons))

    def test_missing_claim_identity_or_review_fields_blocks_record(self):
        for field, value in (("claim_id", None), ("text", None), ("review_disposition", None),
                             ("reviewer_support_verdict", None), ("evidence_rationale", None),
                             ("claim_id", "   "), ("text", "  "), ("evidence_rationale", "\t")):
            with self.subTest(field=field, value=value):
                row = valid_fixture()
                modified = dict(CLAIM)
                if value is None:
                    modified.pop(field, None)
                else:
                    modified[field] = value
                row["claims"] = [modified]
                allowed, reasons = operational_eligibility(row, {APPROVER})
                self.assertFalse(allowed)
                self.assertTrue(any(reason.startswith("claim_0_missing_fields:") for reason in reasons))

    def test_invalid_claim_or_evidence_type_blocks_record(self):
        for field, value, reason in (("claim_type", "MADE_UP", "claim_0_invalid_claim_type"),
                                     ("evidence_type", "UNVERIFIED", "claim_0_invalid_evidence_type")):
            with self.subTest(field=field):
                row = valid_fixture()
                row["claims"] = [{**CLAIM, field: value}]
                allowed, reasons = operational_eligibility(row, {APPROVER})
                self.assertFalse(allowed)
                self.assertTrue(any(item.startswith(reason) for item in reasons))

    def test_unassessed_or_insufficient_evidence_strength_blocks_record(self):
        for strength in ("NOT_ASSESSED", "INSUFFICIENT", ""):
            with self.subTest(strength=strength):
                row = valid_fixture()
                row["claims"] = [{**CLAIM, "evidence_strength": strength}]
                allowed, reasons = operational_eligibility(row, {APPROVER})
                self.assertFalse(allowed)
                self.assertTrue(any(reason.startswith("claim_0_evidence_strength_not_assessed:") for reason in reasons))

    def test_claim_without_source_reference_blocks_record(self):
        row = valid_fixture()
        row["claims"] = [{**CLAIM, "source_refs": []}]
        allowed, reasons = operational_eligibility(row, {APPROVER})
        self.assertFalse(allowed)
        self.assertIn("claim_0_missing_source_refs", reasons)

    def test_claim_source_must_belong_to_record_sources_and_match_identity(self):
        for changed_field, value, expected_reason in (
            ("source_id", "UNKNOWN-SOURCE", "claim_0_source_0_not_in_record_sources"),
            ("uri", "https://example.invalid/other", "claim_0_source_0_identity_mismatch"),
        ):
            with self.subTest(field=changed_field):
                row = valid_fixture()
                row["claims"] = [{**CLAIM, "source_refs": [{**SOURCE, changed_field: value}]}]
                allowed, reasons = operational_eligibility(row, {APPROVER})
                self.assertFalse(allowed)
                self.assertTrue(any(reason.startswith(expected_reason) for reason in reasons))

    def test_unsupported_or_needs_source_ref_verdict_blocks_record(self):
        for verdict in ("UNSUPPORTED_SUSPEND", "NEEDS_SOURCE_DIRECT_LOCATOR"):
            with self.subTest(verdict=verdict):
                row = valid_fixture()
                unsupported = {**SOURCE, "support_verdict": verdict}
                row["claims"] = [{**CLAIM, "source_refs": [unsupported]}]
                row["record_sources"] = [unsupported]
                allowed, reasons = operational_eligibility(row, {APPROVER})
                self.assertFalse(allowed)
                self.assertIn(f"claim_0_source_0_support_not_operational:{verdict}", reasons)

    def test_claim_verdict_cannot_overstate_partial_source_ref(self):
        row = valid_fixture()
        partial = {**SOURCE, "support_verdict": "PARTIAL_SUPPORT_NARROW"}
        row["claims"] = [{**CLAIM, "reviewer_support_verdict": "DIRECT_SUPPORT_WITHIN_SCOPE", "source_refs": [partial]}]
        row["record_sources"] = [partial]
        allowed, reasons = operational_eligibility(row, {APPROVER})
        self.assertFalse(allowed)
        self.assertIn("claim_0_support_overstates_source_refs", reasons)

    def test_missing_record_sources_blocks_record(self):
        row = valid_fixture()
        row["record_sources"] = []
        allowed, reasons = operational_eligibility(row, {APPROVER})
        self.assertFalse(allowed)
        self.assertIn("no_record_sources", reasons)

    def test_incomplete_source_provenance_blocks_record(self):
        row = valid_fixture()
        row["record_sources"] = [{"source_id": "TEST-SOURCE-001"}]
        allowed, reasons = operational_eligibility(row, {APPROVER})
        self.assertFalse(allowed)
        self.assertTrue(any(reason.startswith("source_0_missing_fields:") for reason in reasons))

    def test_missing_owner_approval_event_blocks_record(self):
        row = valid_fixture()
        row["review_history"] = []
        allowed, reasons = operational_eligibility(row, {APPROVER})
        self.assertFalse(allowed)
        self.assertIn("missing_owner_approval_event", reasons)

    def test_unauthorized_owner_event_blocks_record(self):
        row = valid_fixture()
        row["review_history"] = [{**OWNER_EVENT, "actor": "UNTRUSTED_ACTOR"}]
        allowed, reasons = operational_eligibility(row, {APPROVER})
        self.assertFalse(allowed)
        self.assertIn("no_valid_authorized_owner_approval_event", reasons)

    def test_invalid_timestamp_or_commit_blocks_approval_event(self):
        invalid_timestamps = (
            "not-a-time", "2026-12-19T00:00:00+01:00", "2026-12-19T00:00:00+00:00",
            "2026-12-19T00:00:00-00:00", "2026-12-19 00:00:00Z", "20261219T000000Z",
            " 2026-12-19T00:00:00Z", "2026-12-19T00:00:00Z ",
        )
        cases = [("timestamp_utc", value) for value in invalid_timestamps] + [("commit_sha", "not-a-commit")]
        for field, value in cases:
            with self.subTest(field=field):
                row = valid_fixture()
                row["review_history"] = [{**OWNER_EVENT, field: value}]
                allowed, reasons = operational_eligibility(row, {APPROVER})
                self.assertFalse(allowed)
                self.assertIn("no_valid_authorized_owner_approval_event", reasons)

    def test_whitespace_only_source_and_owner_fields_fail_closed(self):
        row = valid_fixture()
        bad_source = {**SOURCE, "claim_locator": "   "}
        row["record_sources"] = [bad_source]
        row["claims"] = [{**CLAIM, "source_refs": [bad_source]}]
        allowed, reasons = operational_eligibility(row, {APPROVER})
        self.assertFalse(allowed)
        self.assertTrue(any("claim_locator" in reason for reason in reasons))

        row = valid_fixture()
        row["review_history"] = [{**OWNER_EVENT, "actor": "   ", "rationale": "  "}]
        allowed, reasons = operational_eligibility(row, {APPROVER})
        self.assertFalse(allowed)
        self.assertIn("no_valid_authorized_owner_approval_event", reasons)

    def test_bad_json_fields_fail_closed(self):
        for field in ("record_sources_json", "claims_json", "review_history_json"):
            with self.subTest(field=field):
                row = valid_fixture()
                row[field] = "{broken"
                allowed, reasons = operational_eligibility(row, {APPROVER})
                self.assertFalse(allowed)
                self.assertTrue(any(reason.startswith("invalid_json:") for reason in reasons))


if __name__ == "__main__":
    unittest.main()
