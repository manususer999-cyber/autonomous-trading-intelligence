# Phase 4.2.5 provenance remediation

The 13 candidate records and 19 source entries have been reconciled on `phase4.2.5/provenance-reconciliation-20261223`, based on PR #15’s head commit `933a96db2e64f8b248d1b8992bfa99f1173bb117`. The records remain `DRAFT/PENDING`. Durable source-response evidence supports corrected hashes for S-P4-08 and S-P4-10; 17 sources remain unresolved. The historical source-registry snapshot and all validators remain unchanged.

## Corpus reconciliation

The candidate corpus contains 29 record-level source references and 137 claim-level references, 166 total. The historical registry snapshot contains 19 entries. Every source ID, title, and published URL matched across the registry and reference matrix. The source registry’s historical `archive_hash` value (`sha256:572ce9e…`) and the record references’ prior value (`sha256:6d6f13e…`) identify local evidence-note material, not publisher response bytes.

The two retained exact response artifacts support 20 reference-level corrections. S-P4-08 has 12 references; its 741,640-byte retained response is the PDF for “The Price Impact of Order Book Events” and hashes to `40d1d5f0baf7944a1b9f4c12d3644038e657acf4a3dfb500b2057c2269edd25f`.[1] S-P4-10 has eight references; its 96,173-byte retained artifact is the gzip-compressed response as received, not decompressed page text, and hashes to `1eb26a54ffd5b84ab5d06d6d99b9f3202299970a68ebcb53630c595a60b7b7d8`.[2] These hashes are now recorded in the corresponding record-level and claim-level references.

The other 146 reference hashes are blank because no durable publisher-response artifact supports them. The affected claim references carry schema-valid unresolved-source labels. The remediation added 120 labels across 97 claims. It updated 20 quality-note fields for S-P4-08 and S-P4-10 to explain the corrected hash meaning and retained timestamp caveats.

The 166-row reconciliation matrix records source identity, original location, current URL-check status, durable-artifact status, hash meaning before and after, claim locator, scope, quality notes, registry comparison, and retrieval time. The source-level reconciliation preserves all 19 historical registry rows without editing the original snapshot. It retains claim-specific scope refinements instead of flattening them into the broader registry scope.

The matrix measured 21 reference-level retrieval-time differences against the historical registry, 68 claim-scope differences, and 68 quality-note differences. The 21 timestamp values and the claim-level scope and note differences were preserved. S-P4-08/S-P4-10 reference timestamps were not rewritten to a single capture time.

## Source-artifact availability

The current URL checks were recorded at `2026-12-23T05:44:35.706120Z`. Fifteen sources returned plausible HTML or PDF responses, but only S-P4-08 and S-P4-10 had retained response bytes in the repository. Transient `/tmp` response bodies and their fingerprints are recorded only as diagnostics; they were not used as archive hashes.

Four current checks remain unresolved: S-P4-02 returned HTTP 403; S-P4-03 and S-P4-07 returned HTTP 202 generic pages; S-P4-11 failed TLS certificate verification. Thirteen additional sources returned plausible responses during the check, but those response bodies were not retained durably. Together with the four unresolved checks, these make up the 17-source unresolved register.

The capture history contains conflicting times. The batch02 capture manifest states `2026-12-15T11:48:32Z`; `retrieved_at_utc.txt` states `2026-12-15T11:48:17Z`; the R1 overlay separately gives S-P4-08 as `2026-12-17T08:08:10Z`. Those values are retained as competing historical evidence. No single value was selected as authoritative.

## Validator outcomes

The exact commands, stdout, stderr, and exit codes are stored in `validation/before_validator_runs.json` and `validation/after_validator_runs.json`. The “before” run is the current candidate corpus at PR #15 head `933a96db2e64f8b248d1b8992bfa99f1173bb117`; it is distinct from earlier Phase 4.2.3 and R1 artifacts.

| Validator | Current before | After remediation | Measured change |
|---|---|---|---|
| JSON Schema | PASS, 13 records, exit 0 | PASS, 13 records, exit 0 | None |
| Semantic | FAIL, 255 errors, exit 1 | FAIL, 255 errors, exit 1 | Stdout and stderr identical |
| Record/registry consistency | FAIL, 50 positive errors, exit 1 | FAIL, 50 positive errors, exit 1 | Stdout and stderr identical |
| Migration | PASS, 13 PR8 round-trips, 19 source rows, 137 claim links, exit 0 | FAIL, exit 1 | Now rejects schema-valid unresolved labels, first at `K-P4-001/K-P4-001-C01` |

The migration validator’s new failure is recorded, not worked around. It requires every claim’s `unresolved_source_labels` array to be empty, so it cannot currently validate this evidence-preserving representation. No validator or historical fixture was edited. The remediation did not reduce the 255 semantic errors or the 50 consistency errors.

A separate saved Phase 4.2.3 result set at commit `bb468ed342579d6fce4230dd5a709a2f23e9e9d9` reported schema PASS, semantic PASS with no errors, consistency with an empty `positive_errors` list, and migration PASS with 13 exact PR8 round-trips and 19 source rows. That earlier run is not the same candidate state as PR #15 head. The later R1 legacy rerun at baseline commit `a2dccd28020aabf30cdbe447e6aae1c37090f23b` separately records schema PASS, semantic FAIL with 255 errors, consistency FAIL with 50 positive errors, and a migration failure at `K-P4-004-C02`. These runs are not combined or presented as one baseline.

## Preserved states and review history

Independent preservation checks against the PR #15 base confirmed that all 13 records remain `DRAFT` and `PENDING`. Review histories, migration states, claim scopes, support verdicts, and retrieval timestamps are unchanged. `canonical_records.jsonl` matches the 13 per-record JSON files. The immutable source-registry snapshot and PR #2/PR #7 fixtures were not changed. PR #2 and PR #7 remain `INCOMPLETE`; the migration validator’s saved inventory contains zero original records for each.

No owner approval or approval event was created. This work changes data provenance only. It does not verify the conceptual correctness of the claims, approve knowledge, or establish retrieval or trading performance.

## Records still unsuitable for approval

All 13 records remain unsuitable for approval while their source provenance is unresolved. Each has at least one source without durable publisher-response bytes.

| Record | Unresolved sources |
|---|---|
| K-P4-001 | S-P4-01, S-P4-02 |
| K-P4-002 | S-P4-01, S-P4-03 |
| K-P4-003 | S-P4-03, S-P4-05 |
| K-P4-004 | S-P4-03, S-P4-06 |
| K-P4-005 | S-P4-03, S-P4-07 |
| K-P4-006 | S-P4-09 |
| K-P4-007 | S-P4-03, S-P4-04 |
| K-P4-008 | S-P4-03 |
| K-P4-009 | S-P4-02, S-P4-11 |
| K-P4-010 | S-P4-12, S-P4-13 |
| K-P4-011 | S-P4-14, S-P4-15, S-P4-16, S-P4-17 |
| K-P4-012 | S-P4-18, S-P4-19 |
| K-P4-013 | S-P4-03, S-P4-07 |

## Deliverables and proposed PR

The additive Phase 4.2.5 evidence files are:

- `record_to_source_reconciliation_matrix.csv` — 166 reference rows.
- `source_registry_reconciliation.json` — reconciliation of all 19 source entries.
- `unresolved_provenance_register.json` — 17 unresolved source entries and affected references.
- `source_response_check_manifest.json` — time-stamped URL checks with transient hashes clearly separated from durable archives.
- `before_after_field_changes.csv` and `before_after_change_log.json` — field-level changes and summary.
- `reconciliation_integrity_check.json` — preservation and corpus synchronization checks.
- `validation/before_validator_runs.json` and `validation/after_validator_runs.json` — exact validator invocations and outputs.
- `build_reconciliation.py` — reproducible builder for the additive reconciliation.

The focused proposal is a draft PR from `phase4.2.5/provenance-reconciliation-20261223` targeting `phase4.2.4-r1/targeted-remediation-20261216`, the head branch of PR #15. It does not target `main`. The PR should remain a draft and should not request review, approval, or merge.

## References

[1]: https://arxiv.org/abs/1011.6402 "The Price Impact of Order Book Events"
[2]: https://www.tradingview.com/pine-script-docs/concepts/other-timeframes-and-data/ "Other Timeframes and Data"
[3]: https://github.com/manususer999-cyber/autonomous-trading-intelligence/pull/15 "Phase 4.2.4-R1 candidate PR"
[4]: https://github.com/manususer999-cyber/autonomous-trading-intelligence/commit/933a96db2e64f8b248d1b8992bfa99f1173bb117 "PR #15 head commit used as remediation base"
