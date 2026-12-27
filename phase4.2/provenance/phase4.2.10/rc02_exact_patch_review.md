# RC-02 Exact Patch Review — K-P4-001

**Status:** reviewed as a proposal only; nothing applied. **Do not edit any file.**
**Source record/card:** [`K-P4-001.json`](https://github.com/manususer999-cyber/autonomous-trading-intelligence/blob/a36598c8d21bdddbf1cef43a33b90ad2ef3c4dbd/phase4.2/migration/records/K-P4-001.json) and [card marker](https://github.com/manususer999-cyber/autonomous-trading-intelligence/blob/a36598c8d21bdddbf1cef43a33b90ad2ef3c4dbd/phase4.2/cards/K-P4-001.md); proposal values are from the Phase 4.2.9 manifest [1].

## Exact current `record.scope`

```json
{
  "asset_or_domain": "CME chart-description context; Lo, Mamaysky & Wang method and historical study sample only",
  "market": "CME educational chart context; source-specific academic method/sample; no crypto transfer validated",
  "venues": [
    "CME Group documentation",
    "Lo, Mamaysky & Wang study"
  ],
  "timeframe": "Claim-specific source intervals. For K-P4-001-C04 only, d counts trading days after pattern completion before detection in the paper-specific algorithm.",
  "data_fields": [
    "OHLC per bar in S-P4-01",
    "paper-specific kernel-smoothed price/extrema procedure and d in S-P4-02"
  ],
  "units": [
    "OHLC price fields",
    "For K-P4-001-C04 only, d is counted in trading days as defined in the paper-specific procedure."
  ],
  "scope_origin": "Phase 4.2.3 source-limited alignment; prior PR8 scope preserved in legacy payload and before snapshot."
}
```

## Exact current card `ATI_SCOPE_V1` marker JSON

```json
{
  "asset_or_domain": "CME chart-description context; Lo, Mamaysky & Wang method and historical study sample only",
  "market": "CME educational chart context; source-specific academic method/sample; no crypto transfer validated",
  "venues": [
    "CME Group documentation",
    "Lo, Mamaysky & Wang study"
  ],
  "timeframe": "source-defined bars; for K-P4-001-C04 only, l=35 and d=3 in the Section III example, giving a 38-trading-day window; d is the paper-specific post-completion detection delay",
  "data_fields": [
    "OHLC per bar in S-P4-01",
    "paper-specific kernel-smoothed price/extrema procedure and d in S-P4-02"
  ],
  "units": [
    "OHLC price fields",
    "For K-P4-001-C04 only, d is measured in trading days in the named paper-specific procedure."
  ],
  "scope_origin": "Phase 4.2.3 source-limited alignment; prior PR8 scope preserved in legacy payload and before snapshot."
}
```

## Exact current differences

The card marker already contains the proposed values. The record differs from that marker only at these two paths:

| JSON path | Current record | Current card marker |
|---|---|---|
| `/scope/timeframe` | `Claim-specific source intervals. For K-P4-001-C04 only, d counts trading days after pattern completion before detection in the paper-specific algorithm.` | `source-defined bars; for K-P4-001-C04 only, l=35 and d=3 in the Section III example, giving a 38-trading-day window; d is the paper-specific post-completion detection delay` |
| `/scope/units/1` | `For K-P4-001-C04 only, d is counted in trading days as defined in the paper-specific procedure.` | `For K-P4-001-C04 only, d is measured in trading days in the named paper-specific procedure.` |

All other displayed scope values match exactly.

## Exact proposed `record.scope` replacements

```json
{
  "timeframe": "source-defined bars; for K-P4-001-C04 only, l=35 and d=3 in the Section III example, giving a 38-trading-day window; d is the paper-specific post-completion detection delay",
  "units": [
    "OHLC price fields",
    "For K-P4-001-C04 only, d is measured in trading days in the named paper-specific procedure."
  ]
}
```

These values exactly match the corresponding card-marker strings already present. The proposed replacement is limited to `/scope/timeframe` and `/scope/units/1`; it does not change the other unit, scope fields, claims, support verdicts, sources, provenance, or lifecycle/approval state.

## Effect on canonical output

If owner-authorized later, the existing canonical serialization would mirror these two corrected fields only in the K-P4-001 row. The two-copy replay generated K-P4-001 and K-P4-003 canonical rows in fixture order; for K-P4-001, only `/scope/timeframe` and `/scope/units/1` changed. Proposed full canonical JSONL SHA-256: `6cb386908e13597c881061c22176197077e29b6b661317b57b6b1f42b48a58c9`; current canonical JSONL SHA-256: `a401cfce0903daf0aaa58fea5804fbf637d360cdc7515781b13bc92188d24aea`. Detailed deterministic output is in [`canonical_regeneration_reproducibility.json`](canonical_regeneration_reproducibility.json).

## Review boundary

No candidate record, card, canonical JSONL, historical registry, source classification, unresolved label, claim verdict, or status was edited. All 13 records remain `DRAFT` / `PENDING`.

## References

[1] [RC-02 / RC-03 proposed-corrections manifest](https://github.com/manususer999-cyber/autonomous-trading-intelligence/blob/a36598c8d21bdddbf1cef43a33b90ad2ef3c4dbd/phase4.2/provenance/phase4.2.9/proposed_record_corrections.json)
[2] [Existing canonical writer](https://github.com/manususer999-cyber/autonomous-trading-intelligence/blob/a36598c8d21bdddbf1cef43a33b90ad2ef3c4dbd/phase4.2/migration/build_phase4_2_records.py)
