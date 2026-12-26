"""Phase 4.2.9 integration tests for provenance and consistency validators.

Every mutation is made in a disposable copy and is checked through the real CLI
entry points. Candidate cards, records, and canonical JSONL in the test checkout
are never changed. Passing these tests is not evidence of source truth or market
performance.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

PROJECT = Path(__file__).resolve().parents[1]
SEMANTIC_CLI = "phase4.2/migration/validate_phase4_2_semantics.py"
CONSISTENCY_CLI = "phase4.2/migration/validate_phase4_2_3_consistency.py"
CANONICAL = Path("phase4.2/migration/canonical_records.jsonl")
RECORDS = Path("phase4.2/migration/records")
REF_REGISTRY = Path("phase4.2/provenance/phase4.2.8/reference_provenance_registry.json")


def _copy_project() -> tuple[tempfile.TemporaryDirectory, Path]:
    tmp = tempfile.TemporaryDirectory(prefix="phase4-2-9-validator-e2e-")
    root = Path(tmp.name) / "repo"
    shutil.copytree(PROJECT, root, ignore=shutil.ignore_patterns(".git", "__pycache__"))
    return tmp, root


def _load_record(root: Path, record_id: str) -> dict:
    return json.loads((root / RECORDS / f"{record_id}.json").read_text(encoding="utf-8"))


def _write_record(root: Path, record: dict) -> None:
    (root / RECORDS / f"{record['knowledge_id']}.json").write_text(
        json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    rows = [json.loads(line) for line in (root / CANONICAL).read_text(encoding="utf-8").splitlines() if line.strip()]
    for index, row in enumerate(rows):
        if row["knowledge_id"] == record["knowledge_id"]:
            rows[index] = record
            break
    else:
        raise AssertionError(f"canonical row not found: {record['knowledge_id']}")
    (root / CANONICAL).write_text(
        "".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n" for row in rows),
        encoding="utf-8",
    )


def _reference(record: dict, claim_id: str, source_id: str) -> dict:
    claim = next(claim for claim in record["claims"] if claim["claim_id"] == claim_id)
    return next(ref for ref in claim["source_refs"] if ref["source_id"] == source_id)


def _run_cli(root: Path, script: str) -> tuple[subprocess.CompletedProcess[str], dict]:
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    result = subprocess.run(
        ["python3", "-B", script], cwd=root, env=env,
        text=True, capture_output=True, check=False,
    )
    try:
        payload = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise AssertionError(f"validator did not emit JSON: {result.stdout!r}; stderr={result.stderr!r}") from exc
    return result, payload


class ProvenanceValidatorEntryPointTests(unittest.TestCase):
    def run_semantic_mutation(self, mutator):
        tmp, root = _copy_project()
        self.addCleanup(tmp.cleanup)
        mutator(root)
        return _run_cli(root, SEMANTIC_CLI)

    def test_legitimate_reference_level_timestamp_difference_is_accepted(self) -> None:
        tmp, root = _copy_project()
        self.addCleanup(tmp.cleanup)
        record = _load_record(root, "K-P4-001")
        c03 = _reference(record, "K-P4-001-C03", "S-P4-02")["retrieved_at_utc"]
        c04 = _reference(record, "K-P4-001-C04", "S-P4-02")["retrieved_at_utc"]
        self.assertNotEqual(c03, c04, "fixture must include legitimate per-reference retrieval differences")
        result, payload = _run_cli(root, SEMANTIC_CLI)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(payload["status"], "PASS")
        self.assertEqual(payload["errors"], [])

    def test_record_only_unsupported_retrieval_timestamp_is_rejected(self) -> None:
        def mutate(root: Path) -> None:
            record = _load_record(root, "K-P4-001")
            _reference(record, "K-P4-001-C04", "S-P4-02")["retrieved_at_utc"] = "not-a-timestamp"
            _write_record(root, record)
        result, payload = self.run_semantic_mutation(mutate)
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue(any("retrieved_at_utc" in error for error in payload["errors"]), payload["errors"])

    def test_coordinated_record_and_reference_registry_tampering_is_rejected(self) -> None:
        def mutate(root: Path) -> None:
            record = _load_record(root, "K-P4-001")
            ref = _reference(record, "K-P4-001-C04", "S-P4-02")
            key = ("K-P4-001", "K-P4-001-C04", "claim_source_ref", "S-P4-02")
            ref["retrieved_at_utc"] = "not-a-timestamp"
            registry_path = root / REF_REGISTRY
            registry = json.loads(registry_path.read_text(encoding="utf-8"))
            row = next(item for item in registry["references"] if (
                item["record_id"], item["claim_id"], item["reference_kind"], item["source_id"]
            ) == key)
            row["reference_metadata"]["retrieved_at_utc"] = "not-a-timestamp"
            registry_path.write_text(json.dumps(registry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            _write_record(root, record)
        result, payload = self.run_semantic_mutation(mutate)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("phase4_2_8_reference_registry_sha256_mismatch", payload["errors"])

    def test_fabricated_archive_hash_is_rejected(self) -> None:
        def mutate(root: Path) -> None:
            registry = json.loads((root / REF_REGISTRY).read_text(encoding="utf-8"))
            row = next(item for item in registry["references"] if item["reference_kind"] == "claim_source_ref"
                       and item["reference_metadata"].get("archive_hash"))
            record = _load_record(root, row["record_id"])
            ref = _reference(record, row["claim_id"], row["source_id"])
            ref["archive_hash"] = "sha256:" + "f" * 64
            _write_record(root, record)
        result, payload = self.run_semantic_mutation(mutate)
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue(any("archive_hash" in error for error in payload["errors"]), payload["errors"])

    def test_archive_hash_mismatching_retained_artifact_bytes_is_rejected(self) -> None:
        def mutate(root: Path) -> None:
            registry = json.loads((root / REF_REGISTRY).read_text(encoding="utf-8"))
            row = next(item for item in registry["references"] if item["reference_kind"] == "claim_source_ref"
                       and item["reference_metadata"].get("archive_hash"))
            artifact_path = root / row["artifact_lineage"]["record_archive_artifact_path"]
            artifact_path.write_bytes(artifact_path.read_bytes() + b"\nphase4.2.9 disposable tamper test\n")
        result, payload = self.run_semantic_mutation(mutate)
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue(any("archive_hash_not_verified_against_retained_bytes" in error for error in payload["errors"]), payload["errors"])

    def test_wrong_source_identity_is_rejected(self) -> None:
        def mutate(root: Path) -> None:
            record = _load_record(root, "K-P4-001")
            _reference(record, "K-P4-001-C04", "S-P4-02")["title"] = "Fabricated source title"
            _write_record(root, record)
        result, payload = self.run_semantic_mutation(mutate)
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue(any("title" in error and ("identity" in error or "mismatch" in error)
                            for error in payload["errors"]), payload["errors"])

    def test_wrong_source_to_claim_association_is_rejected(self) -> None:
        def mutate(root: Path) -> None:
            record = _load_record(root, "K-P4-001")
            ref = _reference(record, "K-P4-001-C04", "S-P4-02")
            ref["source_id"] = "S-P4-03"
            _write_record(root, record)
        result, payload = self.run_semantic_mutation(mutate)
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue(any("reference" in error or "source" in error for error in payload["errors"]), payload["errors"])

    def test_missing_required_claim_provenance_is_rejected(self) -> None:
        def mutate(root: Path) -> None:
            record = _load_record(root, "K-P4-001")
            claim = next(claim for claim in record["claims"] if claim["claim_id"] == "K-P4-001-C04")
            claim["source_refs"] = []
            _write_record(root, record)
        result, payload = self.run_semantic_mutation(mutate)
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue(any("source" in error or "attribution" in error for error in payload["errors"]), payload["errors"])

    def test_contradictory_reference_metadata_is_rejected(self) -> None:
        def mutate(root: Path) -> None:
            record = _load_record(root, "K-P4-001")
            _reference(record, "K-P4-001-C04", "S-P4-02")["quality_notes"] = "Contradictory disposable test metadata."
            _write_record(root, record)
        result, payload = self.run_semantic_mutation(mutate)
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue(any("quality_notes" in error or "metadata" in error for error in payload["errors"]), payload["errors"])


class CandidateConsistencyEntryPointTests(unittest.TestCase):
    def test_baseline_entry_point_reports_only_rc02_and_rc03(self) -> None:
        tmp, root = _copy_project()
        self.addCleanup(tmp.cleanup)
        result, payload = _run_cli(root, CONSISTENCY_CLI)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(payload["total_error_count"], 2, payload["positive_errors"])
        self.assertIn("K-P4-001: card scope marker differs from record.scope", payload["positive_errors"])
        self.assertIn("K-P4-003: market/indicator example lacks hypothetical/untested label", payload["positive_errors"])
        self.assertEqual(payload["negative_tests"]["passed"], 8)
        self.assertEqual(payload["negative_tests"]["total"], 8)

    def test_proposed_rc02_and_rc03_corrections_clear_only_the_two_findings(self) -> None:
        tmp, root = _copy_project()
        self.addCleanup(tmp.cleanup)
        record = _load_record(root, "K-P4-001")
        card = (root / "phase4.2/cards/K-P4-001.md").read_text(encoding="utf-8")
        marker = re.search(r"<!-- ATI_SCOPE_V1 (.*?) -->", card)
        self.assertIsNotNone(marker)
        record["scope"] = json.loads(marker.group(1))
        _write_record(root, record)

        record3 = _load_record(root, "K-P4-003")
        example = next(field for field in record3["retrieval"]["search_fields"] if field["field"] == "search_examples")
        self.assertIn("Counterexample: ", example["value"])
        example["value"] = example["value"].replace(
            "Counterexample: ", "Hypothetical, untested counterexample: ", 1
        )
        self.assertEqual(example["value"].count("Hypothetical, untested counterexample:"), 1)
        _write_record(root, record3)

        result, payload = _run_cli(root, CONSISTENCY_CLI)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(payload["total_error_count"], 0, payload["positive_errors"])
        self.assertEqual(payload["negative_tests"]["passed"], 8)
        self.assertEqual(payload["negative_tests"]["total"], 8)


if __name__ == "__main__":
    unittest.main(verbosity=2)
