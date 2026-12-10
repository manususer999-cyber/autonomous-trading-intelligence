from __future__ import annotations

import csv
import json
import sys
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import build_phase4_search_index as builder  # noqa: E402
import phase4_draft_retrieval_diagnostic as retrieval  # noqa: E402


class WeightedRetrievalTests(unittest.TestCase):
    def test_search_index_fields_are_populated_and_reproducible(self) -> None:
        self.assertEqual(builder.build(check_only=True), 0)
        with (ROOT / "01_KNOWLEDGE/knowledge_index.csv").open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
        self.assertGreaterEqual(len(rows), 13)
        for row in rows:
            for field in retrieval.SEARCH_FIELDS:
                self.assertTrue(row[field].strip(), f"{row['knowledge_id']}:{field}")

    def test_higher_field_weight_increases_equal_match_contribution(self) -> None:
        records = [
            {"_field_tokens": {field: Counter() for field in retrieval.SEARCH_FIELDS}},
            {"_field_tokens": {field: Counter() for field in retrieval.SEARCH_FIELDS}},
        ]
        records[0]["_field_tokens"]["search_title"] = Counter({"anchor": 1})
        records[1]["_field_tokens"]["search_examples"] = Counter({"anchor": 1})
        stats = retrieval.build_field_stats(records)
        weights = {
            "search_title": 5.0,
            "search_tags": 3.0,
            "search_definition": 2.0,
            "search_application_conditions": 1.5,
            "search_limitations": 1.0,
            "search_examples": 0.5,
        }
        query = Counter({"anchor": 1})
        title_score, title_fields = retrieval.weighted_bm25(query, records[0], stats, weights, 1.2, 0.75)
        example_score, example_fields = retrieval.weighted_bm25(query, records[1], stats, weights, 1.2, 0.75)
        self.assertGreater(title_score, example_score)
        self.assertAlmostEqual(
            title_fields["search_title"]["weighted_contribution"]
            / example_fields["search_examples"]["weighted_contribution"],
            10.0,
            places=4,
        )

    def test_diagnostic_exposes_all_weighted_field_contributions(self) -> None:
        records = retrieval.load_corpus(ROOT)
        stats = retrieval.build_field_stats(records)
        config = json.loads((ROOT / "scripts/phase4_search_config.json").read_text(encoding="utf-8"))
        record = next(row for row in records if row["knowledge_id"] == "K-P4-013")
        score, details = retrieval.weighted_bm25(
            Counter(retrieval.tokens("Binance Spot Kline aggregated taker delta")),
            record,
            stats,
            config["field_weights"],
            config["bm25"]["k1"],
            config["bm25"]["b"],
        )
        self.assertGreater(score, 0.0)
        self.assertEqual(set(details), set(retrieval.SEARCH_FIELDS))
        self.assertAlmostEqual(score, sum(item["weighted_contribution"] for item in details.values()), places=5)


if __name__ == "__main__":
    unittest.main()
