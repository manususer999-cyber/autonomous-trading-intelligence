from __future__ import annotations

import multiprocessing
import os
import sqlite3
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier

from owner_edit_authorization_v1 import LedgerRejected, LedgerUnavailable, SQLiteConsumptionLedger
from fixtures import NOW, close_case, new_case, verify_case


def _crash_with_uncommitted_consume(database: str, event_id: str) -> None:
    """Model process loss after UPDATE but before audit/COMMIT; SQLite must roll back."""
    conn = sqlite3.connect(database, timeout=10, isolation_level=None)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("BEGIN IMMEDIATE")
    conn.execute(
        "UPDATE authorizations SET status='CONSUMED',consumed_at_utc=? WHERE event_id=? AND status='ACTIVE'",
        (NOW, event_id),
    )
    os._exit(73)


class LedgerTransactionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.case = new_case()
        self.addCleanup(close_case, self.case)

    def test_01_event_id_is_unique(self) -> None:
        with self.assertRaisesRegex(LedgerRejected, "duplicate_event_id_or_nonce"):
            self.case["ledger"].register(
                event_id=self.case["event_id"],
                nonce="synthetic-nonce-00000000000002",
                revision_binding="synthetic-binding-02",
                expires_at_utc=self.case["expires_at"],
                created_at_utc="2026-12-27T09:00:00Z",
            )

    def test_02_nonce_is_unique_across_event_ids(self) -> None:
        with self.assertRaisesRegex(LedgerRejected, "duplicate_event_id_or_nonce"):
            self.case["ledger"].register(
                event_id="synthetic-comment:7001:8002",
                nonce=self.case["nonce"],
                revision_binding="synthetic-binding-02",
                expires_at_utc=self.case["expires_at"],
                created_at_utc="2026-12-27T09:00:00Z",
            )

    def test_03_revocation_is_transactional_and_audited(self) -> None:
        self.case["ledger"].revoke(event_id=self.case["event_id"], now_utc=NOW, reason="synthetic cancellation")
        self.assertEqual(self.case["ledger"].status(self.case["event_id"]), "REVOKED")
        self.assertEqual([row["action"] for row in self.case["ledger"].audit(self.case["event_id"])],
                         ["REGISTERED", "REVOKED"])
        with self.assertRaisesRegex(LedgerRejected, "authorization_status_revoked"):
            verify_case(self.case)

    def test_04_repeated_consume_rejects_replay(self) -> None:
        verify_case(self.case)
        with self.assertRaisesRegex(LedgerRejected, "authorization_status_consumed"):
            verify_case(self.case)

    def test_05_revision_binding_mismatch_fails_closed(self) -> None:
        with self.assertRaisesRegex(LedgerRejected, "revision_binding_mismatch"):
            self.case["ledger"].consume(
                event_id=self.case["event_id"],
                nonce=self.case["nonce"],
                revision_binding="synthetic-other-revision-binding",
                expires_at_utc=self.case["expires_at"],
                now_utc=NOW,
            )
        self.assertEqual(self.case["ledger"].status(self.case["event_id"]), "ACTIVE")

    def test_06_two_concurrent_consumers_have_exactly_one_winner(self) -> None:
        barrier = Barrier(2)

        def attempt() -> str:
            barrier.wait(timeout=5)
            try:
                verify_case(self.case)
                return "CONSUMED"
            except LedgerRejected:
                return "REJECTED"

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda _: attempt(), range(2)))
        self.assertCountEqual(results, ["CONSUMED", "REJECTED"])
        self.assertEqual(self.case["ledger"].status(self.case["event_id"]), "CONSUMED")
        self.assertEqual(sum(row["action"] == "CONSUMED" for row in self.case["ledger"].audit(self.case["event_id"])), 1)

    def test_07_partial_transaction_failure_rolls_back_and_retries_safely(self) -> None:
        def fail_after_update(_connection: sqlite3.Connection) -> None:
            raise RuntimeError("synthetic injected failure after status update")

        self.case["ledger"]._after_state_update = fail_after_update
        with self.assertRaisesRegex(LedgerUnavailable, "ledger_consume_failed_closed"):
            verify_case(self.case)
        self.assertEqual(self.case["ledger"].status(self.case["event_id"]), "ACTIVE")
        self.assertEqual([row["action"] for row in self.case["ledger"].audit(self.case["event_id"])], ["REGISTERED"])
        self.case["ledger"]._after_state_update = lambda _connection: None
        self.assertEqual(verify_case(self.case), self.case["event_id"])
        self.assertEqual(self.case["ledger"].status(self.case["event_id"]), "CONSUMED")

    def test_08_unavailable_ledger_storage_fails_closed(self) -> None:
        database = self.case["ledger"].database_path
        parked = database.with_name("ledger-parked.sqlite3")
        database.rename(parked)
        database.mkdir()
        with self.assertRaises(LedgerUnavailable):
            self.case["ledger"].status(self.case["event_id"])

    def test_09_unmarked_storage_root_is_rejected(self) -> None:
        with self.assertRaisesRegex(LedgerUnavailable, "workspace_not_marked_synthetic_temporary_root"):
            SQLiteConsumptionLedger(self.case["tempdir"].name + "/ledger.sqlite3", workspace_root="/tmp")

    def test_10_storage_outside_exact_disposable_root_is_rejected(self) -> None:
        outside = Path(self.case["tempdir"].name) / "alternate.sqlite3"
        with self.assertRaisesRegex(LedgerUnavailable, "ledger_path_outside_synthetic_temporary_root"):
            SQLiteConsumptionLedger(outside, workspace_root=self.case["tempdir"].name)

    def test_11_process_crash_before_commit_rolls_back_and_retry_consumes_once(self) -> None:
        context = multiprocessing.get_context("fork")
        process = context.Process(
            target=_crash_with_uncommitted_consume,
            args=(str(self.case["ledger"].database_path), self.case["event_id"]),
        )
        process.start()
        process.join(timeout=10)
        if process.is_alive():
            process.terminate()
            process.join(timeout=5)
            self.fail("synthetic crash worker did not terminate")
        self.assertEqual(process.exitcode, 73)
        self.assertEqual(self.case["ledger"].status(self.case["event_id"]), "ACTIVE")
        self.assertEqual(verify_case(self.case), self.case["event_id"])
        self.assertEqual(self.case["ledger"].status(self.case["event_id"]), "CONSUMED")


if __name__ == "__main__":
    unittest.main()
