# RC-03 Exact Patch Review — K-P4-003

**Status:** reviewed as a proposal only; nothing applied. **Do not edit any file.**
The current retrieval example is in [`K-P4-003.json`](https://github.com/manususer999-cyber/autonomous-trading-intelligence/blob/a36598c8d21bdddbf1cef43a33b90ad2ef3c4dbd/phase4.2/migration/records/K-P4-003.json); the proposed text is in the Phase 4.2.9 manifest [1].

## Complete current `search_examples` value

```text
Positive: describe CME’s bounded higher-volume activity/interest wording without turning it into participant counts or net direction. Counterexample: infer buying versus selling, opening versus closing, unique participant count, or crypto/Bybit performance from the cited source statements.
```

## Exact proposed revised value

```text
Positive: describe CME’s bounded higher-volume activity/interest wording without turning it into participant counts or net direction. Hypothetical, untested counterexample: infer buying versus selling, opening versus closing, unique participant count, or crypto/Bybit performance from the cited source statements.
```

## Minimal unified diff

```diff
--- current search_examples
+++ proposed search_examples
@@
-Positive: describe CME’s bounded higher-volume activity/interest wording without turning it into participant counts or net direction. Counterexample: infer buying versus selling, opening versus closing, unique participant count, or crypto/Bybit performance from the cited source statements.
+Positive: describe CME’s bounded higher-volume activity/interest wording without turning it into participant counts or net direction. Hypothetical, untested counterexample: infer buying versus selling, opening versus closing, unique participant count, or crypto/Bybit performance from the cited source statements.
```

The only text change is the label insertion `Counterexample:` → `Hypothetical, untested counterexample:`. The positive sentence is byte-for-byte unchanged. Claim objects and their text, source links, support verdicts, and lifecycle fields are unchanged; the reproduced deep diff changes only `/retrieval/search_fields/5/value` in K-P4-003. The claim-object SHA-256 remains `0aaf247397fb7a6fd7e2e1ff9b8d7d3553e0529d54a7cff0e7416cfcdc9d4ca2` in the proposal simulation.

## Interpretation and limits

This is a retrieval-example wording change, not new evidence and not a change in claim meaning. The counterexample remains explicitly hypothetical and untested. It does not change any support verdict or validator rule. In isolated copies, the exact proposal passes consistency validation; the current pristine baseline continues to show the existing RC-03 consistency finding.

No candidate record or card was edited, and all 13 records remain `DRAFT` / `PENDING`.

## References

[1] [RC-02 / RC-03 proposed-corrections manifest](https://github.com/manususer999-cyber/autonomous-trading-intelligence/blob/a36598c8d21bdddbf1cef43a33b90ad2ef3c4dbd/phase4.2/provenance/phase4.2.9/proposed_record_corrections.json)
[2] [K-P4-003 record](https://github.com/manususer999-cyber/autonomous-trading-intelligence/blob/a36598c8d21bdddbf1cef43a33b90ad2ef3c4dbd/phase4.2/migration/records/K-P4-003.json)
