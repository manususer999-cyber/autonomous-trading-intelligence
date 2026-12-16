# R1 Batch 1 — Primary-source excerpt capture

**Capture prepared:** 2026-12-16 (UTC). This file records short passages retrieved from the named primary-source URLs. Its SHA-256 identifies this local excerpt bundle only; it is **not** a hash of publisher-hosted PDF, HTML, or API documentation bytes.

## S-P4-02 — Lo, Mamaysky & Wang, NBER Working Paper 7613

- **Source:** https://www.nber.org/system/files/working_papers/w7613/w7613.pdf
- **Locator:** Section II.B, “The Identification Algorithm”; paragraphs defining the moving window and parameter `d`. The text extraction did not provide a verified page number, so none is asserted.
- **Retrieved/extracted:** 2026-12-16T13:29:35Z via public PDF text extraction. A direct raw-byte HTTP download attempt returned **403**; publisher PDF bytes were not obtained locally.
- **Local extraction artifact:** `/home/ubuntu/upload/www.nber.org_system_files_working_papers_w7613_w7613.pdf_37e949b1-d2cd-400e-8554-521e3bc96d6c.md`, SHA-256 `8c5941ab679bfa0e6f4ab8b1371e6efa7e51d262ccf2f431fd298d73597cb37a`. This hash is for extracted Markdown, not the NBER PDF.

> “In the empirical analysis of Section III, we set l =35 and d = 3, hence each window consists of 38 trading days.”

> “The parameter d controls for the fact that in practice we do not observe a realization of a given pattern as soon as it has completed. Instead, we assume that there may be a lag between the pattern completion and the time of pattern detection.”

> “To account for this lag, we require that the final extremum that completes a pattern occurs on day t+l−1; hence d is the number of days following the completion of a pattern that must pass before the pattern is detected.”

**Scope limit:** These passages support the meaning of `d` only in this paper’s specified detection procedure and the Section III example (`l=35`, `d=3`, 38 trading days). They do not define a universal raw-OHLC pivot-confirmation rule, BOS/CHoCH rule, or crypto trading trigger. The extraction contains OCR/typesetting artifacts elsewhere; the quoted notation is recorded from the checked passage, but the absence of publisher bytes remains a provenance limitation.

## S-P4-05 — CME Group, “What Is Volume?”

- **Source:** https://www.cmegroup.com/education/courses/introduction-to-futures/what-is-volume
- **Locators:** Page headings “Active Periods” and “Summary”.
- **Retrieved/extracted:** 2026-12-16T13:29:35Z. The public page text extraction reported 11,116 characters and no truncation; this excerpt file does not contain the full page or raw publisher HTML.

Under “Active Periods”:

> “Traders typically prefer higher volume times to trade, as it means that more traders are actively interested in buying and selling.”

Under “Summary”:

> “What volume can’t show however, is whether traders are buying or selling, or opening or closing a position.”

**Scope limit:** This is CME’s educational wording in a futures context. It supports only a narrow activity/interest interpretation. It does not count unique participants, identify net direction or aggressor, or generalize to other products or venues. The summary separately limits inference about buying/selling and opening/closing.

## S-P4-03 — Binance Spot REST Market API

- **Source:** https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market
- **Locator:** `GET /api/v3/klines` → “Kline/Candlestick data” → “Responses”, entries `[5]`, `[7]`, `[9]`, `[10]`.
- **Retrieved/extracted:** 2026-12-16T13:29:39Z. The relevant response-schema excerpt was returned from the registered public documentation page.
- **Local extraction artifact:** `/home/ubuntu/upload/developers.binance.com_en_docs_catalog_core-trading-spot-trading_api_rest-api_market_954b9019-2065-4a55-8101-115893d29553.md`, SHA-256 `2fb7b8c0f293ba3050126a09c581701c702ff83242ea565dc266fa7f345f8539`. This is a local extracted Markdown artifact, not a publisher-byte capture.

The response tuple names:

- `[5]` `Volume`
- `[7]` `Quote asset volume`
- `[9]` `Taker buy base asset volume`
- `[10]` `Taker buy quote asset volume`

**Scope limit:** The names alone do not establish the unit of `[5]`. The page does not publish the candle-delta equations or prove a partition `V=B+S` / `Vq=Bq+Sq`. Such equations are conditional consumer derivations only, requiring explicitly defined signed quantities and matched fields, units, symbol, market, interval, and coverage.

## Capture integrity note

The three source identities and locators above were checked against the registered source URLs. The local hashes identify extracted Markdown artifacts or this excerpt bundle, not original publisher bytes. NBER raw-byte retrieval returned HTTP 403. No source is represented as byte-verified, and no source statement is extended beyond its locator and stated scope.
