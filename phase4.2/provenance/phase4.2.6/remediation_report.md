# Phase 4.2.6 — Evidence recovery of 17 unresolved source references

Phase 4.2.6 ends with `PARTIAL_REFERENCES_RECOVERED`: 12 sources are classified `VERIFIED_AND_RECOVERED`, five remain `PARTIALLY_RECOVERED`, and none is classified `UNRECOVERABLE_WITH_CURRENT_EVIDENCE`. The 146 mapped reference occurrences now comprise 84 verified and 62 partial references. The existing migration validator still fails on the first unresolved source label; no existing validator, canonical record, approval state, or `main` branch was changed.

## Verified starting point and scope

The live repository check found `main` at `7cd2c09840a898d75aa5b3da7550eba292be50a7`. PRs #15, #16, and #17 were all open drafts and unmerged. PR #17 was at head `d30b634f9a1268272647535a33f37cb45ac18392`; its head branch, `phase4.2.5/provenance-recovery-20261224`, is the parent of the Phase 4.2.6 branch. The exact branch and PR states are linked in [21]–[24].

A dedicated branch, `phase4.2.6/evidence-recovery-20261224`, was created at that PR #17 head. The Phase 4.2.5 artifacts and PRs #15–#17 remain untouched. All 13 candidate knowledge records compare byte-for-byte with the branch base and remain `DRAFT/PENDING`. No owner approval events or reviewer confirmations were added.

The scope is the 17 unresolved sources identified in Phase 4.2.5. S-P4-08 and S-P4-10 had already been recovered in that phase and are outside this 17-source set; their records and classifications were not changed.

## Source-by-source findings

A source is marked recovered only when inspectable source content is retained and its identity is supported by an exact original URL or an exact, immutable publisher-maintained artifact. A challenge, denial, or transport error is recorded as a negative retrieval result, not as source content. Archive capture time, source-repository revision time, and the Phase 4.2.6 retrieval time remain separate fields in the manifest.

| Source | Prior → current outcome | Reference occurrences | Evidence and remaining gap |
|---|---|---:|---|
| S-P4-01 — CME Chart Types [1] | Partial → **Verified** | 8 | Exact CME page replayed from the Internet Archive. The archived capture is `2026-12-03T06:28:31Z`; retrieval was `2026-12-24T17:36:53Z`. The retained gzip body is 6,153 bytes, SHA-256 `650e28234f833bd8b70bd647741ae5d4f02bf514724022d73e01479a2401ca0a`. Its decompressed title and canonical URL match the claimed CME page. It is an archived original-page capture, not a fresh direct CME response. |
| S-P4-02 — NBER, *Foundations of Technical Analysis* [2] [3] | Partial → **Partial** | 10 | The exact PDF endpoint returned HTTP 403; the 420-byte body is a denial page, not the paper. The official NBER record identifies Working Paper 7613 and gives an issue date of March 2000. No PDF bytes were recovered. |
| S-P4-03 — Binance Spot REST Market API [4] [5] | Partial → **Partial** | 34 | The cited developer page returned HTTP 202 with an empty WAF-challenge body. A broader REST documentation file was retrieved from the official Binance documentation repository at pinned commit `95ee7ad7cb206007aa11ff0326258ae2c2315cd8`. The file is 211,890 bytes, SHA-256 `4929c0b0b48f59f636997304364a22a974da331223b7f7ab43fc2989669a5740`. Exact equivalence to the cited page is unproven, so it remains partial. |
| S-P4-04 — pandas `DataFrame.resample` [6] | Verified → **Verified** | 10 | Prior Phase 4.2.5 classification retained. No new retrieval was performed; historical byte and timestamp limitations recorded in the earlier register remain. |
| S-P4-05 — CME, “What Is Volume?” [7] | Partial → **Partial** | 8 | Page extraction supports the page identity and lesson topic, but is not raw publisher response data. HTTP/2 failed before response headers; HTTP/1.1 timed out after 35 seconds. Both attempts returned zero body bytes. |
| S-P4-06 — On-Balance Volume [8] | Verified → **Verified** | 10 | Prior Phase 4.2.5 classification retained. No new retrieval was performed. |
| S-P4-07 — Binance Spot WebSocket Market Streams [9] [10] | Partial → **Verified** | 11 | The exact WebSocket documentation file was recovered from Binance’s official documentation repository at immutable commit `d0ff69f3fb08dfe1bedc293a014a17e342c78099`. It is 27,021 bytes, SHA-256 `d1182b1c4524c66f927399b631cbb66c447c2f9790c2bec961a5dc1b08d6f193`, and its bytes match the pinned file. The canonical developer portal remained challenged; the recovered repository file is the exact official document, not a fingerprint of a prior portal response. |
| S-P4-09 — CME Market by Order FAQ [11] | Partial → **Verified** | 5 | Exact CME FAQ recovered through the Internet Archive. Archive capture is `2026-12-14T14:24:37Z`; retrieval was `2026-12-24T17:36:36Z`. The retained gzip body is 29,764 bytes, SHA-256 `c69225a6425c0890bf23011e1832e0139b84b6f3508ee5ad0e8e39b582369019`. The decompressed title and canonical URL match the claimed FAQ. It is not a fresh direct CME response. |
| S-P4-11 — Penn State, “The Correlation Coefficient” [12] | Partial → **Partial** | 6 | Direct retrieval failed TLS certificate verification with curl exit 60; no bypass was attempted and no HTTP response was obtained. Archive availability and CDX checks found no snapshot. Existing extraction and section overview support identity or topic only. |
| S-P4-12 — White, “A Reality Check for Data Snooping” [13] | Verified → **Verified** | 5 | Prior Phase 4.2.5 classification retained. No new retrieval was performed. |
| S-P4-13 — “The Probability of Backtest Overfitting” [14] | Verified → **Verified** | 7 | Prior Phase 4.2.5 classification retained. No new retrieval was performed. |
| S-P4-14 — FRED ALFRED API [15] | Verified → **Verified** | 5 | Prior Phase 4.2.5 classification retained. No new retrieval was performed. |
| S-P4-15 — Databento common fields, enums, and types [16] | Verified → **Verified** | 4 | Prior Phase 4.2.5 classification retained. No new retrieval was performed. |
| S-P4-16 — “Missing Data, a Statistical Framework for Practice” [17] | Partial → **Partial** | 4 | The exact PMC URL returned HTTP 200 with a 21,354-byte reCAPTCHA page, SHA-256 `4648f1c04b7ae5c53e83188d0ec0163272432ad051f50c9dec244ffc723bbc70`. The body is not the article. Bibliographic identity is supported by prior official metadata only. |
| S-P4-17 — W3C PROV-DM [18] | Verified → **Verified** | 4 | Prior Phase 4.2.5 classification retained. No new retrieval was performed. |
| S-P4-18 — FINRA, “Stop Orders in Volatile Markets” [19] | Verified → **Verified** | 8 | Prior Phase 4.2.5 classification retained. No new retrieval was performed. |
| S-P4-19 — Kelly, “A New Interpretation of Information Rate” [20] | Verified → **Verified** | 7 | Prior Phase 4.2.5 classification retained. No new retrieval was performed. |

The three evidence-supported status changes are S-P4-01, S-P4-07, and S-P4-09. The two CME archive captures and Binance WebSocket file were independently checked by byte count and SHA-256. The other nine prior verified sources retain their original Phase 4.2.5 classifications. No partial source was promoted because the strongest available alternative remained broader than the cited page, lacked original source bytes, or was an access-denial response.

## Manifest, matrix, and evidence integrity

`source_outcome_manifest.json` records the 17 source classifications, prior/current status, reference counts, affected record and claim IDs, identity evidence, retrieved fields, missing fields, timestamps, artifact paths, byte counts, hashes, and next actions. `reference_recovery_matrix.csv` has 146 occurrence rows. Counts changed from 60 verified/86 partial to 84 verified/62 partial. These source-recovery statuses do not change claim support verdicts or establish claim correctness.

The supplemental Phase 4.2.6 integrity validator checks unique source entries, status transitions, matrix/source counts, file hashes, carried-forward artifact presence, record identity against the base, and lifecycle states. During final inventory review it found that `S-P4-16.request-metadata.txt` was present but not indexed. The file was preserved, its observed 114-byte size and SHA-256 `c84bd8a8b3fd67b8538fd333aeb24a034d1cb4b050bd1591494d83637297cc73` were added to the manifest, and the validator was strengthened to reject duplicate or unindexed evidence paths. It now verifies all 33 evidence files and requires the evidence directory to match the manifest. The integrity check passes. This is an artifact-integrity check, not semantic validation of the papers or a trading-performance test.

## Validator results and compatibility finding

The existing validators were rerun on the Phase 4.2.6 tree and compared with the recorded Phase 4.2.5 candidate run at `bfe72dd24be10ff4789851912c2ecb012de5d596`. Exact commands, stdout, stderr, exit codes, output hashes, and comparison flags are in `validation/validator_runs.json`.

| Check | Phase 4.2.6 result | Baseline comparison |
|---|---|---|
| JSON Schema | PASS; 13/13 records; exit 0 | stdout, stderr, and exit code identical |
| Semantic | FAIL; 255 errors; 8/9 negative/protocol tests passed; exit 1 | stdout, stderr, and exit code identical |
| Record/registry consistency | FAIL; 50 positive mismatches; 7/7 negative tests passed; exit 1 | stdout, stderr, and exit code identical |
| Migration | FAIL; exit 1 at `K-P4-001/K-P4-001-C01`, `unresolved source label` | stdout and exit code identical; raw stderr differs only by local checkout path and matches after path normalization |
| Phase 4.2.6 provenance/evidence integrity | PASS; 17 sources, 146 occurrences, 33 evidence files; 13 records unchanged and DRAFT/PENDING | New additive check; it does not replace any existing validator |
| Staged whitespace check | FAIL; `git diff --check HEAD` reports 301 findings across 12 retained transport files; CRLF-aware mode reports 21 remaining findings across 11 raw header files | Captured HTTP status-line spaces and final header separators are preserved; no evidence bytes were normalized |

The generated CSV matrix line endings were converted from CRLF to LF. Parsing before and after produced the same 146 data rows and identical field values. The remaining default diff findings are in captured response headers and the S-P4-07 redirect body. CRLF-aware checking removes the line-ending findings but still flags the original HTTP status-line spaces and final blank separators. Those response artifacts remain byte-for-byte intact, so no clean full diff check is claimed.

The schema permits `unresolved_source_labels` as an array of strings and does not require that array to be empty. The migration validator separately requires the array to be empty at line 113. Therefore, the current migration failure is a schema/validator contract mismatch for unresolved provenance, not a JSON Schema failure. This phase records the mismatch and does not modify the schema or migration validator.

No existing validator was weakened or edited. The only added validator is the Phase 4.2.6 manifest-integrity checker. Its scope is limited to traceability and preservation. Neither these checks nor the recovered source bodies verify the conceptual truth of the claims, retrieval quality, or predictive/trading performance.

## Exact Phase 4.2.6 change inventory

All changed paths are under `phase4.2/provenance/phase4.2.6/`:

- `remediation_report.md`
- `reference_recovery_matrix.csv`
- `source_outcome_manifest.json`
- `validation/phase426_integrity_check.json`
- `validation/validate_phase4_2_6_manifest.py`
- `validation/validator_runs.json`

The 33 files under `evidence/` are:

- `S-P4-01.archive-replay.body.bin`, `S-P4-01.archive-replay.headers.txt`
- `S-P4-02.nber-denial.body.html`, `S-P4-02.nber-denial.headers.txt`
- `S-P4-03.binance-rest-95ee7ad.headers.txt`, `S-P4-03.binance-rest-95ee7ad.md`, `S-P4-03.canonical-challenge.empty-body.bin`, `S-P4-03.canonical-challenge.headers.txt`
- `S-P4-05.attempt-start-utc.txt`, `S-P4-05.http11-error.txt`, `S-P4-05.http11-metadata.txt`, `S-P4-05.http2-error.txt`, `S-P4-05.http2-metadata.txt`
- `S-P4-07.binance-websocket-d0ff69f.headers.txt`, `S-P4-07.binance-websocket-d0ff69f.md`, `S-P4-07.docs-route-redirect.body.html`, `S-P4-07.docs-route-redirect.headers.txt`
- `S-P4-09.archive-index.headers.txt`, `S-P4-09.archive-index.json`, `S-P4-09.archive-query-metadata.txt`, `S-P4-09.archive-replay-metadata.txt`, `S-P4-09.archive-replay.body.bin`, `S-P4-09.archive-replay.headers.txt`
- `S-P4-11.archive-availability.headers.txt`, `S-P4-11.archive-availability.json`, `S-P4-11.archive-cdx.headers.txt`, `S-P4-11.archive-cdx.json`, `S-P4-11.attempt-utc.txt`, `S-P4-11.request-metadata.txt`, `S-P4-11.tls-error.txt`
- `S-P4-16.recaptcha-challenge.body.html`, `S-P4-16.recaptcha-challenge.headers.txt`, `S-P4-16.request-metadata.txt`

No files outside this Phase 4.2.6 directory are included in the proposed change. The new draft PR targets `phase4.2.5/provenance-recovery-20261224`, the verified PR #17 head branch, and not `main`. The containing commit SHA and resulting draft PR URL are recorded in GitHub branch/PR metadata and the completion response; the commit SHA is not embedded in its own tree. The verified base is PR #17 head `d30b634f9a1268272647535a33f37cb45ac18392` [24] [25].

## Remaining blocker and next action

The source-recovery result is partial, with the migration contract still blocking a clean migration validation. The smallest high-value follow-up is a focused, separately reviewed contract decision and regression test for preserving unresolved-source labels during migration. Keep the 13 records `DRAFT/PENDING`; do not merge or approve any knowledge as part of that follow-up.

## References

[1]: https://web.archive.org/web/20261203062831id_/https://www.cmegroup.com/education/courses/technical-analysis/chart-types-candlestick-line-bar "Internet Archive capture of CME Chart Types"
[2]: https://www.nber.org/system/files/working_papers/w7613/w7613.pdf "NBER Working Paper 7613 PDF endpoint"
[3]: https://www.nber.org/papers/w7613 "NBER Working Paper 7613 record"
[4]: https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market "Binance Spot REST Market API"
[5]: https://raw.githubusercontent.com/binance/binance-spot-api-docs/95ee7ad7cb206007aa11ff0326258ae2c2315cd8/rest-api.md "Pinned Binance Spot REST documentation file"
[6]: https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.resample.html "pandas DataFrame resample"
[7]: https://www.cmegroup.com/education/courses/introduction-to-futures/what-is-volume "CME What Is Volume"
[8]: https://chartschool.stockcharts.com/table-of-contents/technical-indicators-and-overlays/technical-indicators/on-balance-volume-obv "StockCharts On-Balance Volume"
[9]: https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/ws-streams/~ "Binance Spot WebSocket Market Streams"
[10]: https://raw.githubusercontent.com/binance/binance-spot-api-docs/d0ff69f3fb08dfe1bedc293a014a17e342c78099/web-socket-streams.md "Pinned Binance Spot WebSocket documentation file"
[11]: https://web.archive.org/web/20261214142437id_/https://www.cmegroup.com/articles/faqs/market-by-order-mbo.html "Internet Archive capture of CME Market by Order FAQ"
[12]: https://online.stat.psu.edu/stat414/Lesson18.html "Penn State The Correlation Coefficient"
[13]: https://www.ssc.wisc.edu/~bhansen/718/White2000.pdf "White A Reality Check for Data Snooping"
[14]: https://www.davidhbailey.com/dhbpapers/backtest-prob.pdf "The Probability of Backtest Overfitting"
[15]: https://fred.stlouisfed.org/docs/api/fred/alfred.html "FRED ALFRED API"
[16]: https://databento.com/docs/conventions/common-fields-enums-types "Databento Common Fields Enums and Types"
[17]: https://pmc.ncbi.nlm.nih.gov/articles/PMC7615108/ "Missing Data a Statistical Framework for Practice"
[18]: https://www.w3.org/TR/prov-dm/ "W3C PROV-DM"
[19]: https://www.finra.org/investors/insights/stop-orders-factors-consider-during-volatile-markets "FINRA Stop Orders in Volatile Markets"
[20]: https://www.princeton.edu/~wbialek/rome/refs/kelly_56.pdf "A New Interpretation of Information Rate"
[21]: https://github.com/manususer999-cyber/autonomous-trading-intelligence/tree/main "Repository main branch"
[22]: https://github.com/manususer999-cyber/autonomous-trading-intelligence/pull/15 "PR 15 state"
[23]: https://github.com/manususer999-cyber/autonomous-trading-intelligence/pull/16 "PR 16 state"
[24]: https://github.com/manususer999-cyber/autonomous-trading-intelligence/pull/17 "PR 17 state"
[25]: https://github.com/manususer999-cyber/autonomous-trading-intelligence/commit/d30b634f9a1268272647535a33f37cb45ac18392 "Phase 4.2.6 base commit"
