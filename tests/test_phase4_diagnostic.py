from __future__ import annotations

import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/phase4_draft_retrieval_diagnostic.py"


class Phase4DiagnosticTests(unittest.TestCase):
    def run_retriever(self, mode: str, scoring: str = "weighted") -> dict:
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "result.json"
            subprocess.run(
                [sys.executable, str(SCRIPT), "--root", str(ROOT), "--mode", mode,
                 "--scoring", scoring, "--output", str(output)],
                check=True, capture_output=True, text=True,
            )
            return json.loads(output.read_text(encoding="utf-8"))

    def test_operational_mode_excludes_every_draft_record(self) -> None:
        for scoring in ("weighted", "legacy"):
            with self.subTest(scoring=scoring):
                result = self.run_retriever("operational", scoring)
                self.assertEqual(result["approved_operational_record_count"], 0)
                self.assertTrue(all(not row["returned"] for row in result["queries"]))
                self.assertEqual(result["run_label"], "operational_gate_check")

    def test_diagnostic_gates_metrics_and_known_weighted_misses(self) -> None:
        result = self.run_retriever("diagnostic", "weighted")
        by_id = {row["case_id"]: row for row in result["queries"]}
        self.assertEqual(len(by_id), 16)
        self.assertEqual(result["diagnostic_metrics"]["gate_matches"], 16)
        self.assertEqual(result["diagnostic_metrics"]["applicable_hit_cases"], 10)
        self.assertEqual(result["diagnostic_metrics"]["applicable_case_total"], 12)
        self.assertAlmostEqual(result["diagnostic_metrics"]["precision_at_k"], 10 / 28)
        self.assertAlmostEqual(result["diagnostic_metrics"]["recall_at_k"], 10 / 12)
        self.assertEqual(by_id["Q13"]["gate"], "INSUFFICIENT_DATA")
        self.assertEqual(by_id["Q14"]["gate"], "INSUFFICIENT_DATA")
        self.assertEqual(by_id["Q15"]["gate"], "NO_MATCH")
        self.assertNotIn("K-P4-004", {r["knowledge_id"] for r in by_id["Q04"]["returned"]})
        self.assertNotIn("K-P4-010", {r["knowledge_id"] for r in by_id["Q10"]["returned"]})
        self.assertIn("Synthetic author-created packets", " ".join(result["limits"]))

    def test_legacy_mode_preserves_comparison_path_and_known_metrics(self) -> None:
        result = self.run_retriever("diagnostic", "legacy")
        by_id = {row["case_id"]: row for row in result["queries"]}
        metrics = result["diagnostic_metrics"]
        self.assertEqual(result["scoring"], "legacy")
        self.assertEqual(result["scoring_version"], "legacy-combined-cosine")
        self.assertEqual(metrics["gate_matches"], 13)
        self.assertEqual(metrics["applicable_hit_cases"], 5)
        self.assertEqual(metrics["applicable_case_total"], 12)
        self.assertAlmostEqual(metrics["precision_at_k"], 5 / 11)
        self.assertAlmostEqual(metrics["recall_at_k"], 5 / 12)
        self.assertEqual(by_id["Q06"]["returned"], [])
        self.assertEqual(by_id["Q12"]["returned"], [])
        self.assertTrue(all(row["returned"][0]["field_scores"] == {} for row in by_id.values() if row["returned"]))

    def test_aliases_reference_known_concepts(self) -> None:
        with (ROOT / "01_KNOWLEDGE/knowledge_index.csv").open(encoding="utf-8-sig", newline="") as stream:
            known_ids = {row["knowledge_id"] for row in csv.DictReader(stream)}
        with (ROOT / "01_KNOWLEDGE/search_aliases.csv").open(encoding="utf-8-sig", newline="") as stream:
            aliases = list(csv.DictReader(stream))
        self.assertTrue(aliases)
        self.assertTrue(all(row["knowledge_id"] in known_ids for row in aliases))
        self.assertTrue(all(row["alias"].strip() and row["language"] in {"en", "ar"} for row in aliases))


if __name__ == "__main__":
    unittest.main()
