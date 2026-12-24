# Phase 4.2.5 provenance recovery follow-up

**Status: `PARTIAL_REFERENCES_RECOVERED`.** Nine of the 17 unresolved source entries now have newly captured, exact publisher-response bodies that passed byte, hash, and identity checks. Eight sources remain partially recovered. The 13 candidate records and frozen registry fixtures were not changed, so none of the new hashes has been applied to canonical record fields.

## Evidence recovered

The recovery started from `phase4.2.5/provenance-reconciliation-20261223` at `bfe72dd24be10ff4789851912c2ecb012de5d596`. The unresolved baseline maps 17 sources to 146 record- and claim-level occurrences. Nine verified captures cover 60 occurrences; eight partial sources cover the remaining 86. No entry is classified `UNRECOVERABLE_WITH_CURRENT_EVIDENCE` because each has some source-identity/content corroboration, though eight still lack retained publisher bytes.

| Source | Original source | Outcome | Affected occurrences | New exact capture or remaining issue |
|---|---|---:|---:|---|
| S-P4-01 | CME Chart Types [1] | `PARTIALLY_RECOVERED` | 8 | Page identity/content corroborated, but new direct requests failed with HTTP/2 stream error 92 and HTTP/1.1 empty reply. No current response bytes. |
| S-P4-02 | NBER, *Foundations of Technical Analysis* [2] | `PARTIALLY_RECOVERED` | 10 | NBER bibliographic identity corroborated. The exact PDF request returned HTTP 403 and a 425-byte HTML denial, not the paper. |
| S-P4-03 | Binance Spot REST Market API [3] | `PARTIALLY_RECOVERED` | 34 | Page and linked official schema identity corroborated. The exact URL returned an HTTP 202 challenge with no usable source body. |
| S-P4-04 | pandas `DataFrame.resample` [4] | `VERIFIED_AND_RECOVERED` | 10 | 88,275-byte HTML response saved at `source_captures/S-P4-04.response.html`. |
| S-P4-05 | CME, *What Is Volume?* [5] | `PARTIALLY_RECOVERED` | 8 | Exact-URL extraction corroborated CME page content. Raw retrieval timed out with zero bytes. |
| S-P4-06 | StockCharts, On-Balance Volume [6] | `VERIFIED_AND_RECOVERED` | 10 | 775,536-byte HTML response saved at `source_captures/S-P4-06.response.html`. |
| S-P4-07 | Binance Spot WebSocket Market Streams [7] | `PARTIALLY_RECOVERED` | 11 | Page extraction corroborated the cited content. The exact raw request returned an HTTP 202 challenge and no usable source body. |
| S-P4-09 | CME, Market by Order FAQ [8] | `PARTIALLY_RECOVERED` | 5 | Exact-URL extraction corroborated the CME FAQ identity/content. Raw retrieval timed out with zero bytes. |
| S-P4-11 | Penn State, *The Correlation Coefficient* [9] | `PARTIALLY_RECOVERED` | 6 | Page identity/content corroborated by extraction. The direct request failed TLS certificate verification; no source body was retained. |
| S-P4-12 | White, *A Reality Check for Data Snooping* [10] | `VERIFIED_AND_RECOVERED` | 5 | 259,584-byte PDF saved at `source_captures/S-P4-12.response.pdf`. Redirect chain: 302 → 301 → 200. |
| S-P4-13 | Bailey et al., *The Probability of Backtest Overfitting* [11] | `VERIFIED_AND_RECOVERED` | 7 | 1,145,522-byte PDF saved at `source_captures/S-P4-13.response.pdf`. |
| S-P4-14 | St. Louis Fed ALFRED API [12] | `VERIFIED_AND_RECOVERED` | 5 | 31,742-byte HTML response saved at `source_captures/S-P4-14.response.html`. |
| S-P4-15 | Databento, Common Fields, Enums and Types [13] | `VERIFIED_AND_RECOVERED` | 4 | 351,902-byte HTML response saved at `source_captures/S-P4-15.response.html`. Request start and completion are separate UTC fields. |
| S-P4-16 | *Missing Data: A Statistical Framework for Practice* [14] | `PARTIALLY_RECOVERED` | 4 | Article identity corroborated through official NCBI metadata. The cited PMC page returned a browser-verification challenge; no source body was recovered. |
| S-P4-17 | W3C, PROV-DM [15] | `VERIFIED_AND_RECOVERED` | 4 | 271,572-byte HTML response saved at `source_captures/S-P4-17.response.html`. |
| S-P4-18 | FINRA, *Stop Orders in Volatile Markets* [16] | `VERIFIED_AND_RECOVERED` | 8 | 90,774-byte HTML response saved at `source_captures/S-P4-18.response.html`. Request start and completion are separate UTC fields. |
| S-P4-19 | Kelly, *A New Interpretation of Information Rate* [17] | `VERIFIED_AND_RECOVERED` | 7 | 102,470-byte PDF saved at `source_captures/S-P4-19.response.pdf`. |

The nine retained response bodies total 3,117,377 bytes. SHA-256 values and byte sizes were recomputed from the saved files. The manifest records final URLs, status and redirect chains, response headers, media checks, identity terms, and the distinction between new captures and historical retrievals. PDF identity checks used extracted first-page text; HTML checks used page title/body content. Full hashes and timing fields are in `source_capture_integrity.json` and `source_outcome_register.json`.

The historical registry hash `sha256:572ce9e24f22697fcc39aa29c907549a8c29724764585a5bf4d14a2f9a16a4f6` is a local evidence-note digest, not publisher bytes. The earlier `sha256:6d6f13e498db7fb3d0fb8e84e29e8c26dfd7bca852899774539f93dfb51312cd` has the same local-note meaning. Neither was substituted for the new response hashes. New retrieval times are recorded separately; they do not establish historical capture times.

The eight partial outcomes preserve the source identity/content corroboration and the exact retrieval failure. In particular, the CME volume and MBO sources (S-P4-05 and S-P4-09) have extraction evidence but no retained raw response bytes. The Binance documentation URLs returned challenge responses. These are not treated as publisher-source captures.

## Reference mapping and unchanged corpus

`reference_recovery_matrix.csv` contains all 146 occurrences and maps each record/claim locator to its source, prior hash meaning, recovery outcome, new capture path/hash when present, and historical registry time. The 17-source register assigns exactly one allowed outcome to each entry. `updated_unresolved_provenance_register.json` keeps evidence recovery separate from canonical-corpus status.

The candidate corpus still has 13 records in `DRAFT/PENDING`. The canonical JSONL, per-record files, PR8 source-registry fixture, validators, and historical remediation report remain unchanged. The 120 existing unresolved-label entries across 97 claims remain intact. All source references, including the 60 now supported by new exact captures, remain unapplied in canonical records; 11 records still cite at least one source whose raw publisher bytes were not recovered. The full source-to-reference mapping is evidence for review, not a claim that every linked claim is supported by that source.

## Validator results against baseline

The four existing validators were rerun from `phase4.2/migration` on the unchanged candidate corpus. The exact commands, complete stdout/stderr, and exit codes are in `validation/current_validator_runs.json`. The comparison against the byte-verified repository baseline at `../validation/after_validator_runs.json` is in `validation/baseline_comparison.json`; its SHA-256 is recorded there.

| Validator | Baseline | Current | Change |
|---|---|---|---|
| JSON Schema | PASS; 13 records; exit 0 | PASS; 13 records; exit 0 | Output identical; no change. |
| Semantic | FAIL; 255 errors; 8/9 negative/protocol tests pass; exit 1 | FAIL; 255 errors; 8/9 tests pass; exit 1 | stdout and stderr identical; zero errors reduced or added. |
| Consistency | FAIL; 50 positive errors; 7/7 negative tests pass; exit 1 | FAIL; 50 positive errors; 7/7 tests pass; exit 1 | stdout and stderr identical; zero errors reduced or added. |
| Migration | FAIL at `K-P4-001/K-P4-001-C01` for an unresolved source label; exit 1 | Same failure and exit code | stdout and stderr identical; no improvement. |

The migration contract conflict remains: the schema accepts a non-empty `unresolved_source_labels` array, while `validate_phase4_2_migration.py` rejects every non-empty array. The semantic and consistency validators also compare candidate provenance fields against the frozen PR8 registry. Applying the newly recovered hashes only to the candidate references would create registry-attribution mismatches. Removing unresolved labels, rewriting the frozen fixture, or weakening validators would conceal the evidence gap or alter the historical contract, so none was done.

The smallest safe follow-up is a separate, reviewed contract change that defines how a source-evidence overlay links source IDs and exact artifact digests to affected references, and how unresolved claims remain valid without being silently treated as resolved. The validator should check that explicit representation. This PR does not implement that contract change.

## Review readiness and publication state

The evidence bundle is ready for staged independent source/content review of the nine recovered publisher responses. It is not ready for whole-corpus acceptance or knowledge approval: eight sources remain partial, and the new hashes have not been applied to the canonical corpus. Claims that depend on S-P4-01/02/03/05/07/09/11/16 still need source-byte recovery or a separately approved source substitution before complete provenance review.

The recovery branch is `phase4.2.5/provenance-recovery-20261224`, based on `bfe72dd24be10ff4789851912c2ecb012de5d596`. Draft PR [#17](https://github.com/manususer999-cyber/autonomous-trading-intelligence/pull/17) targets `phase4.2.5/provenance-reconciliation-20261223`, not `main`. Its initial evidence-bundle commit is `74087441853d30f6b9ba0a38dbea9cb6a849706f`; the branch may contain a subsequent report-link commit. PR #16 remains open, draft, and unmerged. This work creates no owner approval, makes no lifecycle-state changes, and starts no automated task.

## Deliverable index

- `source_outcome_register.json` — 17 source outcomes and detailed identity/gap evidence.
- `updated_unresolved_provenance_register.json` — updated source/reference state with canonical-status separation.
- `reference_recovery_matrix.csv` — complete 146-occurrence mapping.
- `source_capture_integrity.json` — exact response metadata, SHA-256, byte counts, and identity checks.
- `source_captures/` — nine original response bodies plus captured headers.
- `validation/current_validator_runs.json` — exact commands, stdout/stderr, and exit codes.
- `validation/baseline_comparison.json` — baseline comparison and reductions/unchanged/new-error accounting.
- `../validation/after_validator_runs.json` — immutable baseline validator output, verified byte-identical to the execution copy.

## References

[1]: https://www.cmegroup.com/education/courses/technical-analysis/chart-types-candlestick-line-bar "CME Chart Types"
[2]: https://www.nber.org/system/files/working_papers/w7613/w7613.pdf "Foundations of Technical Analysis"
[3]: https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market "Spot REST Market API"
[4]: https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.resample.html "pandas DataFrame.resample"
[5]: https://www.cmegroup.com/education/courses/introduction-to-futures/what-is-volume "What Is Volume"
[6]: https://chartschool.stockcharts.com/table-of-contents/technical-indicators-and-overlays/technical-indicators/on-balance-volume-obv "On-Balance Volume"
[7]: https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/ws-streams/~ "Spot WebSocket Market Streams"
[8]: https://www.cmegroup.com/articles/faqs/market-by-order-mbo.html "Market by Order FAQ"
[9]: https://online.stat.psu.edu/stat414/Lesson18.html "The Correlation Coefficient"
[10]: https://www.ssc.wisc.edu/~bhansen/718/White2000.pdf "A Reality Check for Data Snooping"
[11]: https://www.davidhbailey.com/dhbpapers/backtest-prob.pdf "The Probability of Backtest Overfitting"
[12]: https://fred.stlouisfed.org/docs/api/fred/alfred.html "ALFRED API"
[13]: https://databento.com/docs/conventions/common-fields-enums-types "Common Fields, Enums and Types"
[14]: https://pmc.ncbi.nlm.nih.gov/articles/PMC7615108/ "Missing Data: A Statistical Framework for Practice"
[15]: https://www.w3.org/TR/prov-dm/ "PROV-DM"
[16]: https://www.finra.org/investors/insights/stop-orders-factors-consider-during-volatile-markets "Stop Orders in Volatile Markets"
[17]: https://www.princeton.edu/~wbialek/rome/refs/kelly_56.pdf "A New Interpretation of Information Rate"
