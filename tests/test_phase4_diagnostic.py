from __future__ import annotations
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/phase4_draft_retrieval_diagnostic.py"


class Phase4DiagnosticTests(unittest.TestCase):
    def run_retriever(self, mode: str) -> dict:
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "result.json"
            subprocess.run(
                [sys.executable, str(SCRIPT), "--root", str(ROOT), "--mode", mode, "--output", str(output)],
                check=True, capture_output=True, text=True,
            )
            return json.loads(output.read_text(encoding="utf-8"))

    def test_operational_mode_excludes_every_draft_record(self) -> None:
        result = self.run_retriever("operational")
        self.assertEqual(result["approved_operational_record_count"], 0)
        self.assertTrue(all(not row["returned"] for row in result["queries"]))
        self.assertEqual(result["run_label"], "operational_gate_check")

    def test_diagnostic_run_records_misses_and_nonmarket_refusals(self) -> None:
        result = self.run_retriever("diagnostic")
        by_id = {row["case_id"]: row for row in result["queries"]}
        self.assertEqual(len(by_id), 16)
        self.assertEqual(by_id["Q13"]["gate"], "INSUFFICIENT_DATA")
        self.assertEqual(by_id["Q14"]["gate"], "INSUFFICIENT_DATA")
        self.assertEqual(by_id["Q15"]["gate"], "NO_MATCH")
        # These visible misses are intentionally preserved; the test must not rewrite them as hits.
        self.assertNotIn("K-P4-006", {r["knowledge_id"] for r in by_id["Q06"]["returned"]})
        self.assertNotIn("K-P4-012", {r["knowledge_id"] for r in by_id["Q12"]["returned"]})
        self.assertIn("Synthetic author-created packets", " ".join(result["limits"]))


if __name__ == "__main__":
    unittest.main()
