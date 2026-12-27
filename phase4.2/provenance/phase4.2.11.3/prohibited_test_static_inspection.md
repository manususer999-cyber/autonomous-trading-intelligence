# Prohibited test: static inspection only

**Inspection result:** the RC-specific test depends directly on actual project records and the candidate-tree validator. It is unsuitable for protocol-only synthetic testing. This file records source inspection only; the test was not executed or reproduced in Phase 4.2.11.3.

## Exact dependency chain

At PR #22 head, the test file defines `PROJECT` as the repository root. Its `_copy_project()` helper calls `shutil.copytree(PROJECT, root, ...)`, excluding only `.git` and `__pycache__`. The copy therefore includes the actual migration records, cards, canonical JSONL, provenance registries, and validator code. [1]

The helper `_load_record()` reads a record from the copied `phase4.2/migration/records/` directory. `_write_record()` writes the modified record in that copy and replaces its corresponding row in the copied `canonical_records.jsonl`. `_run_cli()` invokes a validator subprocess from that copied tree. [1]

`test_proposed_rc02_and_rc03_corrections_clear_only_the_two_findings` calls `_copy_project()`. It loads copied K-P4-001 and reads the copied card's `ATI_SCOPE_V1` marker, then assigns that parsed value to the copied record's `scope`. It loads copied K-P4-003 and replaces `Counterexample: ` with `Hypothetical, untested counterexample: `. It writes both copied records and runs the consistency CLI against the modified copy. [1]

The test's temp-directory isolation prevented writes to the original checkout. It did not satisfy the task's separate constraint that RC-02 and RC-03 must not be executed. Those transformations were applied to copies of actual project records and canonical rows. The test's own module comment describes its disposable-copy strategy, but that strategy is not equivalent to independently authored synthetic fixtures. [1]

## Prior execution record

The earlier whole-suite run reported 30 passing tests. The Phase 4.2.11.2 report and results file identify this test and disclose that it performed the two corrections in a temporary project copy. The suite has not been rerun during this containment phase. [2] [3]

## Disposition

Keep this test out of every protocol-only test command and CI selection. Do not rerun it to prove isolation. Replace its role only with the independently authored fixture architecture in `synthetic_fixture_isolation_spec.md`. Any future change to the historical test should be separately reviewed and must not be represented as erasing the earlier run.

## References

[1]: https://github.com/manususer999-cyber/autonomous-trading-intelligence/blob/ebaac8ee9dd7c125ddc5ef7f8106275e34fd934a/tests/test_phase4_2_9_validator_integrity.py "PR #22 test source at pinned head"
[2]: https://github.com/manususer999-cyber/autonomous-trading-intelligence/blob/0f26356d20c95eb5c7ec5a2860b6d0a7b70226c2/phase4.2/provenance/phase4.2.11.2/phase4.2.11.2_governance_gap_analysis.md "Phase 4.2.11.2 report"
[3]: https://github.com/manususer999-cyber/autonomous-trading-intelligence/blob/0f26356d20c95eb5c7ec5a2860b6d0a7b70226c2/phase4.2/provenance/phase4.2.11.2/synthetic_validation_results.json "Phase 4.2.11.2 results"
