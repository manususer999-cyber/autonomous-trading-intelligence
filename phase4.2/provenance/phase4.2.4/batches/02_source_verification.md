# Phase 4.2.4 batch 02 — source verification record

**Verified locally:** 2026-12-15T11:54:56Z. This is source recovery for existing claims, not a new-topic research expansion. All affected cards remain `DRAFT`; approvals remain `PENDING`.

## S-P4-08 — Cont, Kukanov & Stoikov

The retained response `source_captures/batch02/S-P4-08.response` was received by curl and converted with `pdftotext -layout` for inspection. Its SHA-256 is `40d1d5f0baf7944a1b9f4c12d3644038e657acf4a3dfb500b2057c2269edd25f` (741,640 bytes). The retained extraction has SHA-256 `6701dfbffcc25d088c57aad4c1ebe6add17073eef5600038fa4bfc75fc995651`.

Section 3.1 says the data set is one calendar month, April 2010, of TAQ data for 50 stocks selected by a random-number generator from S&P 500 constituents. It says the source databases were TAQ consolidated quotes and TAQ consolidated trades. The same section describes quote updates as best-bid/ask queue-size changes and gives trade records as timestamp, price, and size. These details support the sample-specific language in K-P4-005-C05 and K-P4-006-C02. They do not extend the study to crypto markets.

## S-P4-09 — CME Market by Order FAQ

The retained `S-P4-09.extracted.md` is a 1,764-byte excerpt transcription with SHA-256 `d9e263018b34e6f940c392b24bbc3fa4b4458d97d29108fc79d27086c59f4f98`; it is not raw HTML. The directly returned public-page extraction was reviewed during this task. Under “Background” and “MBP versus MBO”, CME states that MBP disseminates summary information for the top 10 price levels, with total quantity and number of orders at each level. It states that MBO provides individual orders at all price levels; OrderID and PriorityID support queue ordering/position.

## S-P4-03 — Binance Spot REST Klines

The retained page extraction `S-P4-03.extract.md` has SHA-256 `625411dde05fe0d99101dff25744954dd41ad62a54925ad4d5e8f52fc7f49e20`. Raw HTTP capture failed and was discarded. The extraction labels response field [5] `Volume`, [9] `Taker buy base asset volume`, and [10] `Taker buy quote asset volume`. Its `timeZone` note says intervals use the supplied timezone when provided while `startTime` and `endTime` remain interpreted in UTC. The documented source does not define the candidate formula for a bar delta. Therefore K-P4-005-C07 remains suspended; only its stale locator was corrected.

## S-P4-10 — TradingView Pine documentation

The retained response `S-P4-10.response` is gzip-compressed as received by curl (96,173 bytes; SHA-256 `1eb26a54ffd5b84ab5d06d6d99b9f3202299970a68ebcb53630c595a60b7b7d8`). The extracted page is 272,038 bytes with SHA-256 `0656eee8df2ddc8e4f0a9dae2df9f572f621e14496fe40c1dd5ff46166199c2a`. The “lookahead” text shows `request.security(..., high, lookahead = barmerge.lookahead_on)` and the comparison `request.security(..., high[1], lookahead = barmerge.lookahead_on)`. It describes the former as exposing values that should not yet be accessible on historical bars and the latter as behaving the same on historical and realtime bars without lookahead bias or repainting in the illustrated pattern. The same section describes repainting after reload when elapsed realtime bars become historical. This is Pine-specific documentation, not a market-performance result.

## Archive and timestamp limits

The existing registry `archive_hash` values still hash the older local note `pr8_source_evidence_notes.md`, not these new upstream representations. The batch capture manifest records `capture_time_utc=2026-12-15T11:48:32Z`, while `retrieved_at_utc.txt` records `2026-12-15T11:48:17Z`; the 15-second difference is unresolved and both values are preserved. CME is excerpt-only and Binance is extraction-only. These facts leave an upstream-byte provenance gap for those two sources.


## Migration snapshot alignment and preserved history

The active `pr8_source_registry.csv` has four source-metadata rows updated after direct review (S-P4-03, S-P4-08, S-P4-09, S-P4-10). To let the existing migration validator compare the active registry fixture to its canonical snapshot without erasing provenance, the prior `source_registry_snapshot.json` bytes were preserved verbatim as `batches/02_source_registry_snapshot_before_alignment.json` (SHA-256 `700f777c81947e90980c4843c9711f19f9b1917ecbfb2d892dddc08a16b4e19f`). The current snapshot now mirrors the active 19-row fixture and records that it is an aligned working snapshot, not a replacement for the archived PR8 snapshot. After alignment, the migration validator advanced past the snapshot check but still fails on the known earlier unresolved source label `K-P4-001/K-P4-001-C04`; this is retained as `FAIL/INCOMPLETE`, not suppressed. The global source-byte limitation remains: CME is excerpt-only and Binance is extraction-only, and the original registry archive hashes still identify the older local note rather than upstream bytes.
