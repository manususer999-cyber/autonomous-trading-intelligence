# Read-only repository integrity verification

**Result: no discrepancy found in the checked artifacts.** All comparisons were read-only and pinned to PR #22 head `ebaac8ee9dd7c125ddc5ef7f8106275e34fd934a`.

## GitHub state

- `main` remains at `7cd2c09840a898d75aa5b3da7550eba292be50a7`; its tree contains only `README.md`.
- PR #22 remains open and draft. Its head is `ebaac8ee9dd7c125ddc5ef7f8106275e34fd934a`; its base is `phase4.2.9/final-consistency-20261226` at `a36598c8d21bdddbf1cef43a33b90ad2ef3c4dbd`.
- PR #23 remains open and draft, based on PR #22's head branch. Its commit adds the Phase 4.2.11.2 proposal package only.

## Target record and related file hashes

The local bytes were compared with `git show` at the pinned PR #22 head. Every listed file matched byte-for-byte.

| Artifact | SHA-256 |
|---|---|
| K-P4-001 record | `6615cdd5638f36f38298f810a203ac1d474ab392dbf8ddab08b440075b2ba527` |
| K-P4-003 record | `e7b4b0ab6276887610fca12d8e042d2c71791ac64e6306fe8e8baac7ba37c7c4` |
| K-P4-001 card | `98ef8d37e9698edb82916a92830831705aa4cf160a55df0c482fbce48be00b1b` |
| K-P4-003 card | `2b67e8ee19ebf3a8365ac9e92458572f81f50f73cb06813d79acfa6c1afa8cfd` |
| `canonical_records.jsonl` | `a401cfce0903daf0aaa58fea5804fbf637d360cdc7515781b13bc92188d24aea` |
| `source_registry_snapshot.json` | `700f777c81947e90980c4843c9711f19f9b1917ecbfb2d892dddc08a16b4e19f` |
| `reference_provenance_registry.json` | `cc3edd61b1a9db98d0de7f3f33a36e71a81462b7f4d7b844f62d9624c51567bf` |
| `source_registry_reconciliation.json` | `da495bb7b52d02e7df59041d10faeabec66368c5bf781cc0d72b7835f49cfbbb` |
| `source_registry_r1_overlay.json` | `da5e67cc01be0e02de04852b018592b9238b2426f28f0aa2a909e0d729acb926` |

## Canonical lifecycle and review history

The canonical file contains 13 rows. All 13 are `DRAFT`, `PENDING`, and `ORGANIZED_KNOWLEDGE`. No row contains an `OWNER_APPROVAL` event. K-P4-001 and K-P4-003 each retain three review-history entries. Their file bytes match PR #22 head, so those histories have not changed in the checked tree.

The source snapshot contains 19 source rows. It is pinned to PR #8 at source head `bc535e5423c62adb9fef80670efe436cbbcee426`. Its source IDs include the IDs referenced by the two target records. The Phase 4.2.8 provenance registry contains 166 reference entries; 13 entries are keyed to K-P4-001 and 13 to K-P4-003. The Phase 4.2.5 reconciliation and Phase 4.2.4-R1 overlay also contain references to both records. These checks establish the referenced data is present and unchanged; they are not a fresh semantic audit of every provenance assertion.

## Scope limits

The main branch contains no candidate record, card, or canonical data because its verified tree contains only the README. The record and lifecycle checks therefore apply to the PR #22 candidate tree, not to main. No validator, test suite, mutation helper, or correction generator was run during this verification.

## References

[1]: https://github.com/manususer999-cyber/autonomous-trading-intelligence/pull/22 "PR #22 state"
[2]: https://github.com/manususer999-cyber/autonomous-trading-intelligence/commit/7cd2c09840a898d75aa5b3da7550eba292be50a7 "Verified main commit"
[3]: https://github.com/manususer999-cyber/autonomous-trading-intelligence/blob/ebaac8ee9dd7c125ddc5ef7f8106275e34fd934a/phase4.2/migration/records/K-P4-001.json "K-P4-001 record"
[4]: https://github.com/manususer999-cyber/autonomous-trading-intelligence/blob/ebaac8ee9dd7c125ddc5ef7f8106275e34fd934a/phase4.2/migration/records/K-P4-003.json "K-P4-003 record"
[5]: https://github.com/manususer999-cyber/autonomous-trading-intelligence/blob/ebaac8ee9dd7c125ddc5ef7f8106275e34fd934a/phase4.2/cards/K-P4-001.md "K-P4-001 card"
[6]: https://github.com/manususer999-cyber/autonomous-trading-intelligence/blob/ebaac8ee9dd7c125ddc5ef7f8106275e34fd934a/phase4.2/cards/K-P4-003.md "K-P4-003 card"
[7]: https://github.com/manususer999-cyber/autonomous-trading-intelligence/blob/ebaac8ee9dd7c125ddc5ef7f8106275e34fd934a/phase4.2/migration/canonical_records.jsonl "Canonical records"
[8]: https://github.com/manususer999-cyber/autonomous-trading-intelligence/blob/ebaac8ee9dd7c125ddc5ef7f8106275e34fd934a/phase4.2/migration/source_registry_snapshot.json "Source registry snapshot"
[9]: https://github.com/manususer999-cyber/autonomous-trading-intelligence/blob/ebaac8ee9dd7c125ddc5ef7f8106275e34fd934a/phase4.2/provenance/phase4.2.8/reference_provenance_registry.json "Reference provenance registry"
[10]: https://github.com/manususer999-cyber/autonomous-trading-intelligence/blob/ebaac8ee9dd7c125ddc5ef7f8106275e34fd934a/phase4.2/provenance/phase4.2.5/source_registry_reconciliation.json "Source-registry reconciliation"
[11]: https://github.com/manususer999-cyber/autonomous-trading-intelligence/blob/ebaac8ee9dd7c125ddc5ef7f8106275e34fd934a/phase4.2/provenance/phase4.2.4-r1/source_registry_r1_overlay.json "Source-registry overlay"
