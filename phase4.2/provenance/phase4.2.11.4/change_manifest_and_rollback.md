# Change manifest and rollback plan

## Exact intended change paths

1. `phase4.2/provenance/phase4.2.11.4/README.md`
2. `phase4.2/provenance/phase4.2.11.4/owner_edit_authorization_v1.py`
3. `phase4.2/provenance/phase4.2.11.4/static_isolation_guard.py`
4. `phase4.2/provenance/phase4.2.11.4/security_test_matrix.md`
5. `phase4.2/provenance/phase4.2.11.4/threat_model_update.md`
6. `phase4.2/provenance/phase4.2.11.4/live_integration_readiness_checklist.md`
7. `phase4.2/provenance/phase4.2.11.4/validation_report.md`
8. `phase4.2/provenance/phase4.2.11.4/validation_results.json`
9. `phase4.2/provenance/phase4.2.11.4/static_isolation_results.json`
10. `phase4.2/provenance/phase4.2.11.4/test_run_output.txt`
11. `phase4.2/provenance/phase4.2.11.4/change_manifest_and_rollback.md`
12. `tests/owner_edit_authorization_synthetic/__init__.py`
13. `tests/owner_edit_authorization_synthetic/fixtures.py`
14. `tests/owner_edit_authorization_synthetic/test_protocol_contract.py`
15. `tests/owner_edit_authorization_synthetic/test_ledger_transactions.py`
16. `phase4.2/provenance/phase4.2.11.4/protected_file_hashes.json`

No other paths are in scope. Stage only these paths. The protected-file hash file records SHA-256 comparisons against the Phase 4.2.11.4 base commit; it is an integrity record, not a copy or parse of protected data. The test fixture directory is new and contains no actual knowledge data. It must remain independent of production records and cards.

## Protected-path exclusions

The change must not include any candidate records/cards, production canonical files, provenance/source registries, prior Phase 4.2.11.2 incident evidence, Phase 4.2.11.3 containment evidence, `main`, or earlier PR content. Before commit and after push, compare the exact branch diff against the manifest and verify protected-file hashes.

## Rollback

Before commit, discard only the new untracked Phase 4.2.11.4 directory and `tests/owner_edit_authorization_synthetic/` directory. Do not use broad cleanup commands in the repository.

After commit but before push, reset or revert only the dedicated Phase 4.2.11.4 branch commit. Do not alter the base branch.

After push, close the dedicated Draft PR and revert the dedicated commit on the same branch if preserving audit history is preferred. Never merge it. Do not delete or rewrite PR #24 or earlier evidence. Confirm that `main`, PRs #22–#24, lifecycle states, and protected-file hashes remain unchanged.

The local disposable SQLite databases are created under operating-system temporary directories and cleaned by each test. They are not repository artifacts and contain no live authorization.
