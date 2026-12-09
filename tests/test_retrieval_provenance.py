import hashlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from retrieve_knowledge import build_receipt, validate_approved_provenance  # noqa: E402


class PinnedProvenanceTests(unittest.TestCase):
    def test_receipt_marks_unlabelled_misses(self):
        receipt = build_receipt({"packet_id": "synthetic", "features": []}, [], {"commit": "a" * 40})
        self.assertTrue(receipt["missed_ids_unlabelled"])
        self.assertIsNone(receipt["missed_expected_ids"])

    def make_repo(self, root: Path) -> str:
        subprocess.run(["git", "init", "-q", str(root)], check=True)
        subprocess.run(["git", "-C", str(root), "config", "user.name", "Synthetic Test"], check=True)
        subprocess.run(["git", "-C", str(root), "config", "user.email", "test@example.invalid"], check=True)
        (root / "sources").mkdir()
        (root / "records").mkdir()
        (root / "sources/origin.md").write_text("line one\nline two\n", encoding="utf-8")
        (root / "records/K-1.md").write_text("Synthetic record, not project knowledge.\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(root), "add", "."], check=True)
        subprocess.run(["git", "-C", str(root), "commit", "-qm", "synthetic fixtures"], check=True)
        return subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()

    def make_row(self, root: Path, commit: str) -> dict[str, str]:
        source = (root / "sources/origin.md").read_bytes()
        return {
            "knowledge_id": "K-SYNTHETIC-1",
            "status": "APPROVED",
            "knowledge_layer": "OPERATIONAL_KNOWLEDGE",
            "source_id": "SYNTHETIC-ONLY",
            "source_uri": "https://example.invalid/source",
            "source_locator": "synthetic lines 1-2",
            "source_snapshot_path": "sources/origin.md",
            "source_line_start": "1",
            "source_line_end": "2",
            "source_sha256": hashlib.sha256(source).hexdigest(),
            "record_path": "records/K-1.md",
            "approval_reference": "https://example.invalid/approval",
            "approved_by": "synthetic-test-owner",
            "approved_at_utc": "2026-12-09T00:00:00Z",
            "approval_commit": commit,
        }

    def test_valid_source_and_record_are_reachable_at_pinned_commit(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            commit = self.make_repo(root)
            validate_approved_provenance(root, commit, [self.make_row(root, commit)])

    def test_changed_source_hash_fails_closed(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            commit = self.make_repo(root)
            row = self.make_row(root, commit)
            row["source_sha256"] = "0" * 64
            with self.assertRaisesRegex(ValueError, "source_sha256_mismatch"):
                validate_approved_provenance(root, commit, [row])

    def test_path_traversal_fails_closed(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            commit = self.make_repo(root)
            row = self.make_row(root, commit)
            row["source_snapshot_path"] = "../outside.md"
            with self.assertRaisesRegex(ValueError, "invalid_repository_path"):
                validate_approved_provenance(root, commit, [row])


if __name__ == "__main__":
    unittest.main()
