"""End-to-end tests for the canonical consumer using synthetic TEST_FIXTURE data only.

These tests do not run retrieval against the real origin/main. Each test creates a
throwaway Git repository and points its origin/main ref at an explicitly synthetic
fixture commit. No fixture approval is a real user approval.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

PROJECT = Path(__file__).resolve().parents[1]
SCHEMA = PROJECT / "phase4.2/schema/knowledge-record.schema.json"
CORE = PROJECT / "scripts/knowledge_core.py"
CLI = PROJECT / "scripts/retrieve_knowledge.py"
OWNER_LOGIN = "manususer999-cyber"
OWNER_ID = 342210640
REPO = "manususer999-cyber/autonomous-trading-intelligence"
KID = "K-TST-001"
SID = "S-TST-01"
ARCHIVE_HASH = "sha256:" + "a" * 64
TIMESTAMP = "2026-12-20T10:00:00Z"


def run_git(root: Path, *args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=root, text=True, stderr=subprocess.PIPE).strip()


def source_ref() -> dict:
    return {
        "source_id": SID,
        "title": "Synthetic Fixture Source",
        "provider_or_author": "TEST_FIXTURE only",
        "uri": "https://example.invalid/test-fixture",
        "source_type": "test_fixture",
        "published_at_utc": "",
        "retrieved_at_utc": "2026-12-20",
        "registry_claim_scope": "Synthetic TEST_FIXTURE; no real knowledge",
        "archive_hash": ARCHIVE_HASH,
        "quality_notes": "Synthetic fixture; no external source or owner approval.",
        "registry_status": "DRAFT",
        "claim_locator": "TEST_FIXTURE, section 1",
        "support_verdict": "DIRECT_SUPPORT_WITHIN_SCOPE",
    }


def make_record(state: str = "DRAFT", approval: str = "PENDING") -> dict:
    ref = source_ref()
    record = {
        "schema_version": "ati.knowledge/1.0.0-proposal",
        "knowledge_id": KID,
        "revision": "1.0.0-test-fixture",
        "identity": {"title": "TEST_FIXTURE volume concept", "definition": "Synthetic fixture only.", "aliases": ["volume"]},
        "claims": [{
            "claim_id": f"{KID}-C01",
            "text": "TEST_FIXTURE: a volume claim used only to exercise the consumer.",
            "claim_type": "FACT",
            "evidence_type": "DIRECT_SOURCE_STATEMENT",
            "evidence_strength": "STRONG",
            "evidence_rationale": "Synthetic test fixture; not a validated real-world claim.",
            "review_disposition": "RETAIN_WITHIN_SCOPE",
            "reviewer_support_verdict": "DIRECT_SUPPORT_WITHIN_SCOPE",
            "source_refs": [dict(ref)],
            "unresolved_source_labels": [],
            "internal_refs": [],
            "source_claim_payload": {"claim": "TEST_FIXTURE only"},
        }],
        "knowledge_state": state,
        "approval_state": approval,
        "knowledge_layer": "ORGANIZED_KNOWLEDGE" if state != "APPROVED" else "OPERATIONAL_KNOWLEDGE",
        "classification": {"school": "TEST_FIXTURE", "concept_tags": ["volume"], "asset_classes": ["crypto"]},
        "scope": {
            "asset_or_domain": "crypto", "market": "spot", "venues": ["synthetic-venue"],
            "timeframe": "4h", "data_fields": ["volume"], "units": ["base asset"],
            "scope_origin": "TEST_FIXTURE only",
        },
        "applicability_conditions": ["FEATURE_PRESENT:volume"],
        "exclusion_conditions": [],
        "invalidation_conditions": [],
        "record_sources": [ref],
        "relationships": [],
        "related_cases": [],
        "related_experiments": [],
        "content_tests": [],
        "review_history": [],
        "retrieval": {
            "search_fields": [
                {"field": "title", "value": "TEST_FIXTURE volume", "origin": "fixture", "weight": 1.0, "scope_gate": SID},
                {"field": "definition", "value": "synthetic only", "origin": "fixture", "weight": 1.0, "scope_gate": SID},
                {"field": "scope", "value": "crypto spot 4h synthetic-venue", "origin": "fixture", "weight": 1.0, "scope_gate": SID},
                {"field": "applicability", "value": "TEST_FIXTURE only", "origin": "fixture", "weight": 1.0, "scope_gate": SID},
                {"field": "tags", "value": "volume", "origin": "fixture", "weight": 1.0, "scope_gate": SID},
                {"field": "concept", "value": "volume", "origin": "fixture", "weight": 1.0, "scope_gate": SID},
            ],
            "search_terms": ["volume"],
            "field_metadata": [],
        },
        "legacy_record_metadata": {
            "created_at_utc_raw": TIMESTAMP, "last_reviewed_at_utc_raw": "", "notes_raw": "TEST_FIXTURE",
            "claim_type_raw": "FACT", "evidence_grade_raw": "STRONG", "verification_status_raw": "DRAFT",
            "record_path_raw": "TEST_FIXTURE",
        },
        "legacy_payloads": [{
            "source_schema": "TEST_FIXTURE", "source_pr": 0, "source_head_sha": "0" * 40,
            "source_path": "TEST_FIXTURE", "field_order": ["verification_status"],
            "fields": {"verification_status": "DRAFT"}, "source_registry_rows": [],
        }],
        "migration_state": "NATIVE",
        "migration_warnings": [],
        "candidate_assessment": {
            "shortlist_rank": None,
            "scores_0_to_2": {"source_strength": 2, "technical_accuracy": 2, "applicability_clarity": 2,
                               "testability": 2, "crypto_usefulness": 2, "distinctness": 2},
            "rationale": "TEST_FIXTURE only.", "remaining_limit": "No validity implied.", "not_an_approval": True,
        },
    }
    return record


class CanonicalRuntimeE2E(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory(prefix="phase4-canonical-runtime-fixture-")
        self.root = Path(self.tmp.name)
        (self.root / "scripts").mkdir(parents=True)
        (self.root / "phase4.2/schema").mkdir(parents=True)
        (self.root / "phase4.2/migration/records").mkdir(parents=True)
        (self.root / "phase4.2/provenance").mkdir(parents=True)
        (self.root / "01_KNOWLEDGE").mkdir(parents=True)
        shutil.copy2(CORE, self.root / "scripts/knowledge_core.py")
        shutil.copy2(CLI, self.root / "scripts/retrieve_knowledge.py")
        shutil.copy2(SCHEMA, self.root / "phase4.2/schema/knowledge-record.schema.json")
        (self.root / "phase4.2/provenance/pr8_source_evidence_notes.md").write_text(
            f"# TEST_FIXTURE evidence note\n\n### {SID} — Synthetic Fixture Source\nSynthetic test fixture only.\n", encoding="utf-8"
        )
        row = {
            "source_id": SID, "title": "Synthetic Fixture Source", "author_or_provider": "TEST_FIXTURE only",
            "url": "https://example.invalid/test-fixture", "source_type": "test_fixture",
            "published_at_utc": "", "retrieved_at_utc": "2026-12-20",
            "claim_scope": "Synthetic TEST_FIXTURE; no real knowledge", "archive_hash": ARCHIVE_HASH,
            "quality_notes": "Synthetic fixture; no external source or owner approval.", "status": "DRAFT",
        }
        registry = {"source": "Synthetic TEST_FIXTURE", "row_count": 1, "rows": [row]}
        (self.root / "phase4.2/migration/source_registry_snapshot.json").write_text(
            json.dumps(registry, ensure_ascii=False, sort_keys=True), encoding="utf-8"
        )
        (self.root / "phase4.2/provenance/phase4.2.4-r1_source_registry_overlay.json").write_text("{}\n", encoding="utf-8")
        self.packet = {
            "features": ["volume"], "asset_or_domain": "crypto", "market": "spot",
            "venue": "synthetic-venue", "timeframe": "4h", "data_fields": ["volume"], "units": ["base asset"],
        }
        (self.root / "packet.json").write_text(json.dumps({"packets": [self.packet]}), encoding="utf-8")
        run_git(self.root, "init", "-b", "main")
        run_git(self.root, "config", "user.name", "TEST_FIXTURE")
        run_git(self.root, "config", "user.email", "test-fixture@example.invalid")
        run_git(self.root, "remote", "add", "origin", "https://example.invalid/TEST_FIXTURE.git")
        self.record = make_record()
        self._write_record()
        self._write_canonical()
        # Legacy CSV contains a tempting approval mutation; it is never an input.
        (self.root / "01_KNOWLEDGE/knowledge_index.csv").write_text(
            "knowledge_id,status,knowledge_layer\nK-TST-001,APPROVED,OPERATIONAL_KNOWLEDGE\n", encoding="utf-8"
        )
        self.first_commit = self._commit_and_pin("synthetic draft fixture")
        self.bin = self.root / "mock-bin"
        self.bin.mkdir()

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def _write_record(self) -> None:
        target = self.root / f"phase4.2/migration/records/{KID}.json"
        target.write_text(json.dumps(self.record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    def _write_canonical(self) -> None:
        target = self.root / "phase4.2/migration/canonical_records.jsonl"
        target.write_text(json.dumps(self.record, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8")

    def _commit_and_pin(self, message: str) -> str:
        run_git(self.root, "add", "phase4.2", "01_KNOWLEDGE")
        run_git(self.root, "commit", "-m", message)
        commit = run_git(self.root, "rev-parse", "HEAD")
        run_git(self.root, "update-ref", "refs/remotes/origin/main", commit)
        return commit

    def _mock_github(self, comment_body: str | None = None, merged: bool = True) -> None:
        comment = {
            "id": 5,
            "user": {"id": OWNER_ID, "type": "User", "login": OWNER_LOGIN},
            "body": comment_body or f"APPROVE_KNOWLEDGE {KID}@1.0.0-test-fixture",
            "html_url": f"https://github.com/{REPO}/pull/99#issuecomment-5",
            "created_at": TIMESTAMP,
            "issue_url": f"https://api.github.com/repos/{REPO}/issues/99",
        }
        repo = {"full_name": REPO, "owner": {"id": OWNER_ID, "type": "User", "login": OWNER_LOGIN}}
        pull = {"number": 99, "merged": merged,
                "base": {"ref": "main", "repo": {"full_name": REPO}}}
        responses = self.root / "mock-responses"
        responses.mkdir(exist_ok=True)
        (responses / "repo.json").write_text(json.dumps(repo), encoding="utf-8")
        (responses / "pull.json").write_text(json.dumps(pull), encoding="utf-8")
        (responses / "comment.json").write_text(json.dumps(comment), encoding="utf-8")
        script = self.bin / "gh"
        script.write_text(
            "#!/usr/bin/env python3\nimport json, pathlib, sys\n"
            f"d=pathlib.Path({str(responses)!r}); endpoint=sys.argv[-1]\n"
            "name='repo.json' if endpoint == 'repos/" + REPO + "' else ('pull.json' if endpoint.endswith('/pulls/99') else ('comment.json' if endpoint.endswith('/issues/comments/5') else None))\n"
            "if name is None: sys.exit(9)\nprint((d/name).read_text())\n", encoding="utf-8"
        )
        script.chmod(0o755)

    def _run(self, expected_sha: str | None = None) -> subprocess.CompletedProcess[str]:
        env = os.environ.copy()
        env["PATH"] = str(self.bin) + os.pathsep + env.get("PATH", "")
        return subprocess.run(
            ["python3", "scripts/retrieve_knowledge.py", "--main-commit", expected_sha or run_git(self.root, "rev-parse", "origin/main"),
             "--packets", "packet.json"],
            cwd=self.root, env=env, text=True, capture_output=True, check=False,
        )

    def _approve(self) -> str:
        self.record["knowledge_state"] = "APPROVED"
        self.record["approval_state"] = "APPROVED"
        self.record["knowledge_layer"] = "OPERATIONAL_KNOWLEDGE"
        self.record["review_history"] = [{
            "event_id": "EV-TST-01", "event_type": "OWNER_APPROVAL",
            "actor": f"github:{OWNER_LOGIN}:{OWNER_ID}", "timestamp_utc": TIMESTAMP,
            "reference": f"https://github.com/{REPO}/pull/99#issuecomment-5",
            "outcome": "STATE_TRANSITION:DRAFT->APPROVED;APPROVAL:PENDING->APPROVED",
            "rationale": "TEST_FIXTURE only; not a real approval.", "commit_sha": self.first_commit,
        }]
        self._write_record()
        self._write_canonical()
        commit = self._commit_and_pin("synthetic approved fixture; TEST_FIXTURE only")
        self._mock_github()
        return commit

    def test_pending_record_is_excluded_and_legacy_approval_is_ignored(self) -> None:
        result = self._run()
        self.assertEqual(result.returncode, 0, result.stderr)
        output = json.loads(result.stdout)
        receipt = output["receipts"][0]
        self.assertEqual(receipt["retrieved"], [])
        self.assertFalse(receipt["legacy_fallback"])
        reasons = receipt["excluded"][0]["reasons"]
        self.assertIn("knowledge_state_not_approved:DRAFT", reasons)
        self.assertIn("approval_state_not_approved:PENDING", reasons)
        # A second synthetic mutation in the legacy record must not change that.
        self.record["legacy_record_metadata"]["verification_status_raw"] = "APPROVED"
        self.record["legacy_payloads"][0]["fields"]["verification_status"] = "APPROVED"
        self._write_record()
        self._write_canonical()
        self._commit_and_pin("mutated legacy fixture only")
        receipt2 = json.loads(self._run().stdout)["receipts"][0]
        self.assertEqual(receipt2["retrieved"], [])
        self.assertIn("knowledge_state_not_approved:DRAFT", receipt2["excluded"][0]["reasons"])

    def test_current_synthetic_owner_approval_can_retrieve(self) -> None:
        self._approve()
        result = self._run()
        self.assertEqual(result.returncode, 0, result.stderr)
        output = json.loads(result.stdout)
        self.assertEqual(output["status"], "OK")
        receipt = output["receipts"][0]
        self.assertEqual([item["knowledge_id"] for item in receipt["retrieved"]], [KID])
        self.assertEqual(receipt["retrieved"][0]["source_ids"], [SID])
        self.assertEqual(receipt["retrieved"][0]["claims"][0]["claim_id"], f"{KID}-C01")
        self.assertIn("TEST_FIXTURE", receipt["retrieved"][0]["claims"][0]["text"])

    def test_approved_record_with_unresolved_source_label_is_excluded(self) -> None:
        self.record["claims"][0]["unresolved_source_labels"] = [
            f"{SID}: unresolved TEST_FIXTURE provenance; archive_hash intentionally blank"
        ]
        self._write_record()
        self._write_canonical()
        self._approve()
        result = self._run()
        self.assertEqual(result.returncode, 0, result.stderr)
        receipt = json.loads(result.stdout)["receipts"][0]
        self.assertEqual(receipt["retrieved"], [])
        self.assertIn("unresolved_source_labels_present", receipt["excluded"][0]["reasons"])

    def test_stale_approved_content_is_rejected(self) -> None:
        self._approve()
        self.record["claims"][0]["text"] = "Changed after the approval commit; TEST_FIXTURE only."
        self._write_record()
        self._write_canonical()
        self._commit_and_pin("tamper synthetic approved content after approval")
        result = self._run()
        self.assertEqual(result.returncode, 0, result.stderr)
        receipt = json.loads(result.stdout)["receipts"][0]
        self.assertEqual(receipt["retrieved"], [])
        self.assertIn("approval_content_stale_or_changed", receipt["excluded"][0]["reasons"])

    def test_owner_comment_must_match_record_and_be_merged_to_main(self) -> None:
        self._approve()
        self._mock_github(comment_body="APPROVE_KNOWLEDGE K-TST-OTHER@1.0.0", merged=True)
        result = self._run()
        receipt = json.loads(result.stdout)["receipts"][0]
        self.assertEqual(receipt["retrieved"], [])
        self.assertIn("approval_comment_does_not_match_record_revision", receipt["excluded"][0]["reasons"])
        self._mock_github(merged=False)
        result2 = self._run()
        receipt2 = json.loads(result2.stdout)["receipts"][0]
        self.assertIn("approval_pr_not_merged", receipt2["excluded"][0]["reasons"])

    def test_revoked_or_invalid_claim_is_rejected(self) -> None:
        self._approve()
        self.record["approval_state"] = "REVOKED"
        self.record["review_history"].append({
            "event_id": "EV-TST-02", "event_type": "REVOCATION", "actor": "TEST_FIXTURE",
            "timestamp_utc": TIMESTAMP, "reference": "TEST_FIXTURE", "outcome": "REVOKED",
            "rationale": "TEST_FIXTURE only.",
        })
        self._write_record()
        self._write_canonical()
        self._commit_and_pin("revoke synthetic fixture")
        receipt = json.loads(self._run().stdout)["receipts"][0]
        self.assertEqual(receipt["retrieved"], [])
        self.assertIn("approval_state_not_approved:REVOKED", receipt["excluded"][0]["reasons"])
        self.assertIn("approval_revoked_or_rejected_in_review_history", receipt["excluded"][0]["reasons"])

    def test_registry_metadata_mismatch_is_fail_closed(self) -> None:
        self.record["record_sources"][0]["archive_hash"] = "sha256:" + "b" * 64
        self.record["claims"][0]["source_refs"][0]["archive_hash"] = "sha256:" + "b" * 64
        self._write_record()
        self._write_canonical()
        self._commit_and_pin("source hash mismatch fixture")
        receipt = json.loads(self._run().stdout)["receipts"][0]
        self.assertEqual(receipt["retrieved"], [])
        self.assertTrue(any("archive_hash" in reason and "registry_identity_mismatch" in reason
                            for reason in receipt["excluded"][0]["reasons"]))

    def test_wrong_pin_and_record_jsonl_disagreement_block(self) -> None:
        result = self._run(expected_sha="1" * 40)
        self.assertEqual(result.returncode, 2)
        self.assertIn("main_commit_mismatch", result.stderr)
        self._approve()
        path = self.root / "phase4.2/migration/canonical_records.jsonl"
        divergent = dict(self.record)
        divergent["identity"] = dict(self.record["identity"], title="Divergent TEST_FIXTURE JSONL value")
        path.write_text(json.dumps(divergent, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8")
        self._commit_and_pin("JSONL disagreement fixture")
        result2 = self._run()
        self.assertEqual(result2.returncode, 2)
        self.assertIn("jsonl_per_record_mismatch", result2.stderr)

    def test_packet_scope_is_mandatory(self) -> None:
        self.packet["timeframe"] = ""
        (self.root / "packet.json").write_text(json.dumps({"packets": [self.packet]}), encoding="utf-8")
        receipt = json.loads(self._run().stdout)["receipts"][0]
        self.assertEqual(receipt["retrieved"], [])
        self.assertIn("packet_scope_missing:timeframe", receipt["excluded"][0]["reasons"])

    def test_unstructured_applicability_prose_fails_closed(self) -> None:
        self.record["applicability_conditions"] = ["Only use when the analytical context is favorable."]
        self._write_record()
        self._write_canonical()
        self.first_commit = self._commit_and_pin("unstructured applicability TEST_FIXTURE")
        self._approve()
        receipt = json.loads(self._run().stdout)["receipts"][0]
        self.assertEqual(receipt["retrieved"], [])
        self.assertIn("applicability_condition_unparseable:0", receipt["excluded"][0]["reasons"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
