# Phase 4.2.4-R1 — Batch 02 direct source passages

**Prepared:** 2026-12-17. Web-page extractions were returned at approximately `2026-12-17T08:00:25Z`; the retained Cont PDF was re-extracted and checked locally at `2026-12-17T08:08:10Z`. These records verify existing claims only. Every hash below identifies the named Markdown extraction or retained response, not a publisher-signed digest. No bytes are represented as publisher bytes unless explicitly stated.

## K-P4-004 — StockCharts OBV

**Source:** [StockCharts ChartSchool, On-Balance Volume (OBV)](https://chartschool.stockcharts.com/table-of-contents/technical-indicators-and-overlays/technical-indicators/on-balance-volume-obv), sections “Calculating OBV” and “Interpreting OBV”.

The direct text extraction says the example's displayed volumes are in thousands and that `8,200` represents `8,200,000` shares. It says the example starts its first OBV value at the first period's positive or negative volume. It also says OBV's absolute value is not important and that chartists should focus on the OBV line's characteristics. The source warns that volume spikes can cause a sharp indicator move that requires a settling period.

**Extraction identity:** tool-returned Markdown at `/home/ubuntu/upload/chartschool.stockcharts.com_table-of-contents_technical-indicators-and-overlays_technical-indicators_9312b00a-2f49-4a1b-aece-50f25f20a5df.md`; SHA-256 `719fd5d6c137bfbb536ef868283771f318bc71f1e31bae722ca1e235fba21e29`. This is an extracted page representation, not publisher bytes. The direct fetch supplies current textual evidence; no page-byte archive is claimed.

## K-P4-005 — Binance Spot inputs

**REST source:** [Binance Spot REST Market API](https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market), `GET /api/v3/klines`, “Kline/Candlestick data” responses and `timeZone` note. The response labels `[5]` `Volume`, `[7]` `Quote asset volume`, `[9]` `Taker buy base asset volume`, and `[10]` `Taker buy quote asset volume`. The `timeZone` note does not publish a candle-delta formula. The schema is evidence of documented fields, not of `V=B+S` or of a signed-flow formula.

**WebSocket source:** [Binance Spot WebSocket Market Streams](https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/ws-streams/~), “Trade Streams” and “Aggregate Trade Streams”. `Trade Streams` describes raw trades and documents `p` (price), `q` (quantity), `T` (trade time), and `m` (whether the buyer is the market maker). The aggregate stream is described as trade information aggregated for a single taker order. The source does not name `m` as a direct taker-buy/taker-sell field.

**Extraction identities:** REST Markdown SHA-256 `0e633dac5fa53ce82cde87534426c9d789d1f2eeda0427561a02348a66950c14`; WebSocket Markdown SHA-256 `ff57e959e310a72e1df41116018c328bac5337488dd48164e2b32c542ecf89be`. Both hashes identify direct-fetch Markdown extractions, not publisher bytes.

## K-P4-006 — CME and Cont source scope

**CME source:** [CME Market by Order FAQ](https://www.cmegroup.com/articles/faqs/market-by-order-mbo.html), “Background” and “MBP versus MBO”. The source-specific account already retained in `phase4.2/provenance/phase4.2.4/batches/02_source_verification.md` states that MBP summarizes the top ten price levels with quantity and order count, while MBO exposes individual orders across price levels and queue-order information. The local capture is an excerpt transcription, not raw HTML.

**Cont, Kukanov & Stoikov:** [The Price Impact of Order Book Events](https://arxiv.org/abs/1011.6402), §2.1, §3.1, §3.2, and §5. The retained PDF response was checked with `pdftotext -layout`. The table of contents locates §3.2 “Empirical findings” on page 8. Footnote 3 appears in the §3.2 discussion immediately following the regression result; it notes that OFI includes price-changing events and discusses possible tautology in regression (4). §3.1 identifies the April 2010 TAQ sample of 50 randomly selected S&P 500 stocks. The result and caveat remain limited to that study.

**Capture identities:** retained response-as-received SHA-256 `40d1d5f0baf7944a1b9f4c12d3644038e657acf4a3dfb500b2057c2269edd25f` (741,640 bytes; it may reflect HTTP content encoding); retained text extraction SHA-256 `6701dfbffcc25d088c57aad4c1ebe6add17073eef5600038fa4bfc75fc995651`; current tool-returned Markdown extraction SHA-256 `b8cd26f603ef8dcaea466ce799c2211e63c96839b5aa2ab82520d24c9b043e17`. The response hash is not a publisher-signed digest.

## K-P4-007 — pandas resampling

**Source:** [pandas `DataFrame.resample`](https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.resample.html), parameter documentation and examples. The source distinguishes `closed` (which side of each bin is included) from `label` (which bin edge labels the result); it says `origin`/`offset` affect bin alignment, with the documented restriction for tick frequencies and timezone compatibility. These are pandas behaviors. They do not prescribe exchange candle boundaries or prove that local resampling matches an exchange feed.

**Extraction identity:** tool-returned Markdown SHA-256 `a314fc8877e92f276145f20867506353896b69cbbc4d60affbe87055ad1a1794`. This is an extracted page representation, not publisher bytes.

## Evidentiary limits

These source checks do not validate crypto-market behavior, retrieval execution, semantic correctness of a deployed runtime, forecast accuracy, or trading performance. K-P4-005-C07 remains suspended; locator repair does not activate the candle-delta formula. K-P4-005-C08 remains a narrow comparison of documented inputs and is not an empirical equivalence claim. All affected concepts remain `DRAFT`; owner approval remains `PENDING`.


## Durable extraction copies

The following tool-returned Markdown extractions are retained under `phase4.2/provenance/phase4.2.4/source_captures/batch02/` and their hashes are recorded in `batch02_direct_extractions_manifest.json`:

- S-P4-06 StockCharts: `S-P4-06.direct-20261217.md`, SHA-256 `719fd5d6c137bfbb536ef868283771f318bc71f1e31bae722ca1e235fba21e29`.
- S-P4-03 Binance Spot REST: `S-P4-03.direct-20261217.md`, SHA-256 `0e633dac5fa53ce82cde87534426c9d789d1f2eeda0427561a02348a66950c14`.
- S-P4-07 Binance Spot WebSocket: `S-P4-07.direct-20261217.md`, SHA-256 `ff57e959e310a72e1df41116018c328bac5337488dd48164e2b32c542ecf89be`.
- S-P4-04 pandas resample: `S-P4-04.direct-20261217.md`, SHA-256 `a314fc8877e92f276145f20867506353896b69cbbc4d60affbe87055ad1a1794`.

These are extracted text representations. They are not publisher-signed byte captures. The Cont paper's retained response and layout-preserving text extraction remain at their existing `S-P4-08.response` and `S-P4-08.extract.md` paths; hashes are listed above.
