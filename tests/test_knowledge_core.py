import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from knowledge_core import evaluate_record, retrieve  # noqa: E402


class RetrievalGateTests(unittest.TestCase):
    def setUp(self):
        self.row = {
            "knowledge_id": "K-TEST-0001",
            "title": "Synthetic fixture only",
            "definition": "Not a project rule.",
            "status": "APPROVED",
            "knowledge_layer": "OPERATIONAL_KNOWLEDGE",
            "retrieval_terms": "spot|obv",
            "required_features": "spot",
            "excluded_features": "perpetual",
            "asset_scope": "crypto",
            "market_scope": "spot",
            "timeframe_scope": "4h|1d",
            "contradiction_ids": "",
            "source_id": "SYNTHETIC-ONLY",
            "source_uri": "https://example.invalid/synthetic",
            "source_locator": "fixture, not evidence",
            "source_snapshot_path": "tests/fixtures/synthetic.txt",
            "source_line_start": "1",
            "source_line_end": "1",
            "source_sha256": "synthetic",
            "record_path": "tests/fixtures/synthetic.md",
            "approval_reference": "https://example.invalid/approval",
            "approved_by": "synthetic-test-owner",
            "approved_at_utc": "2026-12-09T00:00:00Z",
            "approval_commit": "a" * 40,
        }
        self.packet = {
            "asset": "crypto",
            "market_type": "spot",
            "timeframes": ["4h", "1d"],
            "features": ["spot", "obv", "base-volume"],
        }

    def test_matching_approved_in_scope_record_is_retrieved(self):
        ok, reasons, matched = evaluate_record(self.row, self.packet)
        self.assertTrue(ok)
        self.assertEqual(reasons, [])
        self.assertEqual(matched, ["obv", "spot"])

    def test_each_nonapproved_state_is_excluded(self):
        for status in ("DRAFT", "TESTABLE_HYPOTHESIS", "CONFLICTED", "REJECTED"):
            with self.subTest(status=status):
                row = dict(self.row, status=status)
                selected, excluded = retrieve([row], self.packet)
                self.assertEqual(selected, [])
                self.assertTrue(any(f"status_not_approved:{status}" in item["reasons"] for item in excluded))

    def test_conflict_link_blocks_approved_record(self):
        row = dict(self.row, contradiction_ids="X-0001")
        ok, reasons, _ = evaluate_record(row, self.packet)
        self.assertFalse(ok)
        self.assertIn("linked_contradiction_requires_review", reasons)

    def test_market_mismatch_blocks_record(self):
        packet = dict(self.packet, market_type="perpetual")
        ok, reasons, _ = evaluate_record(self.row, packet)
        self.assertFalse(ok)
        self.assertIn("scope_mismatch:market_type", reasons)

    def test_missing_scope_and_required_data_are_reported(self):
        packet = {"asset": "crypto", "features": ["obv"]}
        ok, reasons, _ = evaluate_record(self.row, packet)
        self.assertFalse(ok)
        self.assertIn("missing_scope_field:market_type", reasons)
        self.assertIn("missing_scope_field:timeframe", reasons)
        self.assertIn("missing_required_features:spot", reasons)

    def test_excluded_feature_blocks_record(self):
        packet = dict(self.packet, features=[*self.packet["features"], "perpetual"])
        ok, reasons, _ = evaluate_record(self.row, packet)
        self.assertFalse(ok)
        self.assertIn("excluded_features_present:perpetual", reasons)

    def test_matching_is_exact_not_fuzzy(self):
        packet = dict(self.packet, features=["spot-volume-ish"])
        ok, reasons, matched = evaluate_record(self.row, packet)
        self.assertFalse(ok)
        self.assertIn("no_exact_retrieval_term_match", reasons)
        self.assertEqual(matched, [])

    def test_missing_source_or_approval_provenance_blocks_record(self):
        row = dict(self.row, source_uri="", approval_reference="")
        ok, reasons, _ = evaluate_record(row, self.packet)
        self.assertFalse(ok)
        self.assertIn("missing_provenance:source_uri|approval_reference", reasons)

    def test_result_contains_provenance_fields(self):
        selected, _ = retrieve([self.row], self.packet)
        self.assertEqual(selected[0]["source"]["source_sha256"], "synthetic")
        self.assertEqual(selected[0]["source"]["source_line_start"], "1")
        self.assertEqual(selected[0]["source"]["record_path"], "tests/fixtures/synthetic.md")


if __name__ == "__main__":
    unittest.main()
