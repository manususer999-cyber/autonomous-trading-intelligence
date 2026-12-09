import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from validate_knowledge import REQUIRED  # noqa: E402


class ValidatorFailureTests(unittest.TestCase):
    def test_rejects_missing_source_conditions_relationships_and_approval(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "01_KNOWLEDGE").mkdir()
            (root / "05_KNOWLEDGE_GRAPH").mkdir()
            row = {field: "" for field in REQUIRED}
            row.update({
                "knowledge_id": "K-SYNTHETIC-0001",
                "title": "Synthetic validator fixture only",
                "definition": "This is not project knowledge.",
                "claim_type": "FACT",
                "knowledge_layer": "OPERATIONAL_KNOWLEDGE",
                "source_id": "SYNTHETIC",
                "source_uri": "https://example.invalid/fixture",
                "source_locator": "synthetic fixture",
                "source_snapshot_path": "missing-source.md",
                "source_line_start": "1",
                "source_line_end": "1",
                "source_sha256": "bad-hash",
                "applicability_conditions": "",
                "exclusion_conditions": "",
                "retrieval_terms": "spot",
                "asset_scope": "*",
                "market_scope": "spot",
                "timeframe_scope": "4h",
                "evidence_strength": "moderate",
                "evidence_rationale": "synthetic",
                "status": "APPROVED",
                "related_ids": "K-SYNTHETIC-MISSING",
                "relationship_rationale": "",
                "record_path": "missing-record.md",
                "created_at_utc": "2026-12-09T00:00:00Z",
                "updated_at_utc": "2026-12-09T00:00:00Z",
                "version": "0.0.1-test",
            })
            with (root / "01_KNOWLEDGE/knowledge_index.csv").open("w", newline="", encoding="utf-8") as file:
                writer = csv.DictWriter(file, fieldnames=sorted(REQUIRED))
                writer.writeheader()
                writer.writerow(row)
            (root / "01_KNOWLEDGE/knowledge_decisions.csv").write_text(
                "decision_id,knowledge_id,from_status,to_status,decision_utc,decision_by,decision_reference,reason,commit_sha\n",
                encoding="utf-8",
            )
            (root / "05_KNOWLEDGE_GRAPH/relationships.csv").write_text(
                "relationship_id,from_knowledge_id,relation,to_knowledge_id,evidence_condition,status,source_reference\n",
                encoding="utf-8",
            )
            (root / "05_KNOWLEDGE_GRAPH/contradictions.csv").write_text(
                "contradiction_id,knowledge_id_a,claim_a,knowledge_id_b,claim_b,reason_for_difference,resolution_test,status,decision_reference\n",
                encoding="utf-8",
            )
            result = subprocess.run(
                [sys.executable, str(ROOT / "scripts/validate_knowledge.py"), "--root", str(root)],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(result.returncode, 0)
            for expected in (
                "source_snapshot_missing",
                "missing_applicability_conditions",
                "missing_exclusion_conditions",
                "missing_relationship_rationale",
                "approved_missing_approval_reference",
                "approved_missing_approved_by",
                "approved_missing_approval_commit",
                "unknown_related_id:K-SYNTHETIC-MISSING",
                "record_path_missing",
            ):
                self.assertIn(expected, result.stdout)


if __name__ == "__main__":
    unittest.main()
