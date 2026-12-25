"""Regression tests for preserving unresolved provenance in Phase 4.2 migrations.

Tests operate on disposable copies of the repository data. They do not modify the
working corpus, approve knowledge, or assert market-performance claims.
"""
from __future__ import annotations

import copy
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

PROJECT = Path(__file__).resolve().parents[1]
PHASE = PROJECT / "phase4.2"
VALIDATOR_PATH = PHASE / "migration/validate_phase4_2_migration.py"
CANONICAL_REL = Path("phase4.2/migration/canonical_records.jsonl")
RECORDS_REL = Path("phase4.2/migration/records")
SCHEMA = json.loads((PHASE / "schema/knowledge-record.schema.json").read_text(encoding="utf-8"))

_spec = importlib.util.spec_from_file_location("phase4_2_migration_validator", VALIDATOR_PATH)
assert _spec and _spec.loader
migration_validator = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(migration_validator)


def load_records(root: Path) -> list[dict]:
    path = root / CANONICAL_REL
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write_records(root: Path, records: list[dict]) -> None:
    for record in records:
        path = root / RECORDS_REL / f"{record['knowledge_id']}.json"
        path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (root / CANONICAL_REL).write_text(
        "\n".join(json.dumps(record, ensure_ascii=False, separators=(",", ":")) for record in records) + "\n",
        encoding="utf-8",
    )


def claim_pairs(records: list[dict]):
    for record in records:
        for claim in record["claims"]:
            yield record, claim


def provenance_snapshot(records: list[dict]) -> list[dict]:
    return [{
        "knowledge_id": record["knowledge_id"],
        "knowledge_state": record["knowledge_state"],
        "approval_state": record["approval_state"],
        "migration_state": record["migration_state"],
        "record_sources": record["record_sources"],
        "claims": [{
            "claim_id": claim["claim_id"],
            "source_claim_payload": claim["source_claim_payload"],
            "source_refs": claim["source_refs"],
            "unresolved_source_labels": claim["unresolved_source_labels"],
        } for claim in record["claims"]],
    } for record in records]


class MigrationContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory(prefix="phase4-2-7-contract-")
        self.root = Path(self.tmp.name)
        shutil.copytree(PHASE, self.root / "phase4.2")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def _run_validator(self) -> subprocess.CompletedProcess[str]:
        env = os.environ.copy()
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        return subprocess.run(
            ["python3", "validate_phase4_2_migration.py"],
            cwd=self.root / "phase4.2/migration", env=env,
            text=True, capture_output=True, check=False,
        )

    def _run_builder(self) -> subprocess.CompletedProcess[str]:
        env = os.environ.copy()
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        return subprocess.run(
            ["python3", "phase4.2/provenance/phase4.2.5/build_reconciliation.py"],
            cwd=self.root, env=env, text=True, capture_output=True, check=False,
        )

    def test_actual_reconciled_corpus_preserves_empty_single_and_multiple_labels(self) -> None:
        result = self._run_validator()
        self.assertEqual(result.returncode, 0, result.stderr)
        output = json.loads(result.stdout)
        self.assertEqual(output["result"], "PASS_PROVENANCE_PRESERVED_DRAFT_PENDING")
        self.assertEqual(output["canonical_records_schema_validated"], 13)
        self.assertEqual(output["claim_level_source_links_preserved"], 137)
        self.assertEqual(output["current_unresolved_source_labels"], 120)
        self.assertEqual(output["claims_with_unresolved_source_labels"], 97)
        self.assertEqual(len(output["unique_unresolved_source_ids"]), 17)
        self.assertEqual(output["historical_migration_report_unresolved_label_count"], 0)
        self.assertTrue(output["migration_report_counter_is_historical_snapshot"])
        self.assertTrue(output["all_DRAFT"])
        self.assertTrue(output["all_approval_PENDING"])

        records = load_records(self.root)
        labels_per_claim = [len(claim["unresolved_source_labels"]) for _, claim in claim_pairs(records)]
        self.assertTrue(any(count == 0 for count in labels_per_claim))
        self.assertTrue(any(count == 1 for count in labels_per_claim))
        self.assertTrue(any(count > 1 for count in labels_per_claim))
        mixed = [claim for _, claim in claim_pairs(records)
                 if claim["unresolved_source_labels"]
                 and any(ref["archive_hash"] for ref in claim["source_refs"])
                 and any(not ref["archive_hash"] for ref in claim["source_refs"])]
        self.assertTrue(mixed, "expected a claim with verified and unresolved references")

    def test_fully_recovered_single_claim_record_remains_backward_compatible(self) -> None:
        records = load_records(self.root)
        record = next(record for record in records if record["knowledge_id"] == "K-P4-005")
        claim = next(claim for claim in record["claims"]
                     if not claim["unresolved_source_labels"]
                     and claim["source_refs"]
                     and all(ref["archive_hash"] for ref in claim["source_refs"]))
        resolved_record = copy.deepcopy(record)
        resolved_record["claims"] = [copy.deepcopy(claim)]
        resolved_record["record_sources"] = [
            copy.deepcopy(ref) for ref in record["record_sources"]
            if ref["source_id"] in {source["source_id"] for source in claim["source_refs"]}
        ]
        from jsonschema import Draft202012Validator
        Draft202012Validator(SCHEMA).validate(resolved_record)
        registry = json.loads((self.root / "phase4.2/migration/source_registry_snapshot.json").read_text(encoding="utf-8"))
        source_by_id = {row["source_id"]: row for row in registry["rows"]}
        self.assertEqual(migration_validator.validate_unresolved_source_labels(
            resolved_record["knowledge_id"], resolved_record["claims"][0], source_by_id), set())
        self.assertEqual(resolved_record["knowledge_state"], "DRAFT")
        self.assertEqual(resolved_record["approval_state"], "PENDING")

    def test_actual_reconciliation_builder_is_idempotent_and_preserves_provenance(self) -> None:
        before = provenance_snapshot(load_records(self.root))
        first = self._run_builder()
        self.assertEqual(first.returncode, 0, first.stderr)
        after_first = provenance_snapshot(load_records(self.root))
        self.assertEqual(after_first, before)
        second = self._run_builder()
        self.assertEqual(second.returncode, 0, second.stderr)
        after_second = provenance_snapshot(load_records(self.root))
        self.assertEqual(after_second, after_first)
        self.assertEqual(json.loads(second.stdout)["claim_unresolved_labels_added"], 0)
        self.assertEqual(self._run_validator().returncode, 0)
        self.assertTrue(all(item["knowledge_state"] == "DRAFT" for item in after_second))
        self.assertTrue(all(item["approval_state"] == "PENDING" for item in after_second))

    def test_malformed_or_inconsistent_labels_fail_closed(self) -> None:
        baseline = load_records(self.root)

        def run_case(mutator, expected_error: str) -> None:
            records = copy.deepcopy(baseline)
            target_record = next(record for record in records if record["knowledge_id"] == "K-P4-001")
            target_claim = next(claim for claim in target_record["claims"]
                                if claim["unresolved_source_labels"])
            mutator(records, target_record, target_claim)
            write_records(self.root, records)
            result = self._run_validator()
            self.assertNotEqual(result.returncode, 0, result.stdout)
            self.assertIn(expected_error, result.stderr)

        run_case(lambda _r, _d, c: c["unresolved_source_labels"].__setitem__(0, "unparseable label"),
                 "malformed unresolved source label")
        run_case(lambda _r, _d, c: c["unresolved_source_labels"].__setitem__(0,
                 "S-P4-99: publisher response unavailable; archive_hash intentionally blank"),
                 "unresolved label source missing from registry")

        def not_a_claim_ref(records, _record, claim):
            used = {ref["source_id"] for ref in claim["source_refs"]}
            all_ids = {ref["source_id"] for record in records for ref in record["record_sources"]}
            sid = sorted(all_ids - used)[0]
            claim["unresolved_source_labels"][0] = f"{sid}: publisher response unavailable; archive_hash intentionally blank"
        run_case(not_a_claim_ref, "unresolved label source missing from claim refs")

        def duplicate_label(_records, _record, claim):
            claim["unresolved_source_labels"].append(claim["unresolved_source_labels"][0])
        run_case(duplicate_label, "duplicate unresolved source label")

        def nonblank_hash_conflict(records, _record, _claim):
            record = next(record for record in records if record["knowledge_id"] == "K-P4-005")
            claim = next(claim for claim in record["claims"]
                         if "S-P4-08" in {ref["source_id"] for ref in claim["source_refs"]}
                         and claim["unresolved_source_labels"])
            claim["unresolved_source_labels"][0] = (
                "S-P4-08: publisher response unavailable; archive_hash intentionally blank"
            )
        run_case(nonblank_hash_conflict, "label says archive_hash blank but claim ref has a hash")

    def test_unsupported_approval_and_canonical_promotion_are_rejected(self) -> None:
        baseline = load_records(self.root)
        for mode in ("approved_status", "owner_event"):
            records = copy.deepcopy(baseline)
            record = records[0]
            if mode == "approved_status":
                record["knowledge_state"] = "APPROVED"
                record["approval_state"] = "APPROVED"
                record["knowledge_layer"] = "OPERATIONAL_KNOWLEDGE"
            else:
                record["review_history"].append({
                    "event_id": "EV-UNAUTHORIZED-TEST", "event_type": "OWNER_APPROVAL",
                    "actor": "TEST_FIXTURE", "timestamp_utc": "2026-12-25T00:00:00Z",
                    "reference": "TEST_FIXTURE only", "outcome": "APPROVED",
                    "rationale": "Synthetic negative test; no real approval.", "commit_sha": "0" * 40,
                })
            write_records(self.root, records)
            result = self._run_validator()
            self.assertNotEqual(result.returncode, 0, result.stdout)
            expected = "knowledge state changed" if mode == "approved_status" else "owner approval event exists"
            self.assertIn(expected, result.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
