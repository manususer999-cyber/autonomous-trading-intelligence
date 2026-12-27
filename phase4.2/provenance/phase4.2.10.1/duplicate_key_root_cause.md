# Duplicate JSON Key Root Cause — Phase 4.2.9 Correction Manifest

## Finding

The historical file [`phase4.2/provenance/phase4.2.9/proposed_record_corrections.json`](https://github.com/manususer999-cyber/autonomous-trading-intelligence/blob/a36598c8d21bdddbf1cef43a33b90ad2ef3c4dbd/phase4.2/provenance/phase4.2.9/proposed_record_corrections.json) contains two `expected_validator_effect` members inside `corrections[1]` (the K-P4-003 / RC-03 object). They occur consecutively at source lines 75–76. The file also correctly has one such member in `corrections[0]` (RC-02); therefore the original has three occurrences across two correction objects, with one duplicated name in the RC-03 object. The exact historical file is 6,320 bytes with SHA-256 `eabd21bd1c3177c3987937258a41bd5eed0627e756a8a14257a8a7363b64f9bc`.

The raw original bytes are embedded as base64 in [`duplicate_key_regression_results.json`](duplicate_key_regression_results.json), and the original tracked file remains byte-for-byte unchanged. This preserves the historical evidence, including whitespace and line endings.

## Both values and their relationship

**First RC-03 value (the duplicate removed only from the derivative):**

> The example's market-specific wording is explicitly classified; RC-03 removed without changing the validator rule. The proposed prefix passed the consistency CLI in a disposable copy.

**Second RC-03 value (retained in the derivative):**

> The example's counterexample-only wording is explicitly classified; RC-03 removed without changing the validator rule. The minimal label insertion passed the consistency CLI in a disposable copy.

The values are **not identical**. They are not opposite pass/fail claims: both state that the validator rule is unchanged and the proposal passed. They are nevertheless materially discrepant audit descriptions: the first refers broadly to “market-specific wording” and a “proposed prefix”; the second identifies the counterexample-only text and the exact minimal label insertion. A consumer that requests this member must resolve which explanation is intended; standard Python parsing selects the latter.

## Tracked consumer and parser investigation

At the starting Phase 4.2.10 commit `e689fe9c923dcc33d07f87207073da2d04e658b0`, a tracked-code search for the manifest path, `proposed_record_corrections`, and `expected_validator_effect` found **no Python or shell runtime consumer**. The consistency validator consumes the canonical JSONL and candidate records; it does not load this proposal manifest. The Phase 4.2.9 integration test independently builds the RC-02/RC-03 corrections in a disposable tree and validates them; it does not read the proposal manifest.

The Phase 4.2.10 isolated-reproduction helper is not tracked project code. It does call Python's standard `json.loads` on the manifest, which accepts duplicate object names and retains the **last** value. Its logic reads correction `target` values to stage the two proposed changes; it never reads `expected_validator_effect`. The duplicate therefore did not alter the proposal values, record diffs, canonical outputs, or validator results in those runs. If a future consumer reads this audit field with the same parser, it will see the second sentence; that implicit behavior is unsafe without a uniqueness check.

## Root cause assessment

The duplicate is a serialization/editing defect in proposal metadata, not in an approved candidate record or validator. The two values were likely accumulated during RC-03 wording refinement without removing the earlier member. Because ordinary JSON parsing silently resolves this object to the later value, the defect was not surfaced by ordinary parse success. The remediation preserves the original, creates a minimally corrected derivative, and adds explicit duplicate-key rejection tests.

## References

1. [Original manifest at Phase 4.2.9 commit](https://github.com/manususer999-cyber/autonomous-trading-intelligence/blob/a36598c8d21bdddbf1cef43a33b90ad2ef3c4dbd/phase4.2/provenance/phase4.2.9/proposed_record_corrections.json)
2. [Consistency validator](https://github.com/manususer999-cyber/autonomous-trading-intelligence/blob/a36598c8d21bdddbf1cef43a33b90ad2ef3c4dbd/phase4.2/migration/validate_phase4_2_3_consistency.py)
3. [Phase 4.2.9 integration tests](https://github.com/manususer999-cyber/autonomous-trading-intelligence/blob/a36598c8d21bdddbf1cef43a33b90ad2ef3c4dbd/tests/test_phase4_2_9_validator_integrity.py)
4. Phase 4.2.10 reproduction helper in the temporary session workspace (not tracked in the repository).
