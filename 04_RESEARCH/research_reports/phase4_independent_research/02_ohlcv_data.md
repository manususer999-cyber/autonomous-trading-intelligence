# OHLCV Data Capabilities and Limitations

**Research note; proposal only. Access date: 2026-12-10 UTC.** This note proposes three atomic knowledge-core concepts. GitHub `main` currently contains only `README.md`; PR #7 is open and unmerged. Nothing here, nor in that PR, is treated as canonical or approved. Suggested statuses below are limited to `DRAFT`.

## Synthesis

OHLCV is a lossy summary over a specified observation universe and aggregation window. For a trade-based time bar, open and close conventionally identify the first and last eligible trade prices; high and low are the maximum and minimum eligible prices; volume is a sum whose unit and inclusion rules must be obtained from the venue/feed schema. Those five values do not encode a unique intrabar path. Bars also depend on interval alignment, timezone, trade filters, empty-period treatment, and whether the current observation is still being updated. Binance, Coinbase, Kraken, and Databento document materially different details, so an OHLCV record must retain its market/feed, timeframe, timestamp convention, completion state, and volume denomination before it is interpreted or compared. [1] [2] [5] [6] [7] [8] [10]

This note separates (a) **data definitions** stated by exchange/vendor documentation, (b) **mathematical consequences** of those definitions, (c) a narrow **empirical finding** from one preprint and one dataset, and (d) **practitioner interpretations** that are not validated by the source as general causal facts.

## Concept 1 — OHLC is an ordered-trade summary, not an intrabar path

### Proposed definition and claim type

For a fixed interval and a defined set of eligible observations, let the prices in temporal order be `p₁,…,pₙ`. Under the usual trade-based definition, `O = p₁`, `C = pₙ`, `H = max(pᵢ)`, and `L = min(pᵢ)`. If the bar has volume `V`, the volume field separately summarizes activity under the feed’s unit and inclusion rules. Coinbase describes open as the first trade, close as the last trade, and high/low as the extrema in its bucket; CME’s chart guide likewise describes highs/lows as traded extrema and open/close within a time frame. Databento defines its OHLCV records as aggregates from trades. [1] [2] [3]

This is a **data definition**. The non-uniqueness of the price path is a **mathematical consequence**: many distinct ordered sequences can have the same first, last, minimum, and maximum. An OHLC tuple therefore supports range and endpoint facts, but does not uniquely specify what happened between endpoints.

### Logic and aggregation

For chronologically ordered, non-empty child bars that cover exactly the same parent interval and use the same trade universe and compatible boundary convention, a parent can be formed as:

- `O_parent = O_first_child`
- `H_parent = max(H_child_i)`
- `L_parent = min(L_child_i)`
- `C_parent = C_last_child`
- `V_parent = Σ V_child_i`, only if every child volume uses the same unit, venue scope, and trade filters.

These identities follow from first/last/extrema and additive volume semantics; they do not guarantee that separately published bars will match. Databento explicitly warns that vendor implementations can differ over trade conditions, retroactive trade breaks, timestamps used, bar publication/closure timing, and even daily high/low and volume scope. It recommends reconstructing from trades where full transparency and internal consistency are required. [2]

The ordinary validity relations for a coherent, positive-price trade bar are `H ≥ max(O,C)`, `L ≤ min(O,C)`, and `H ≥ L`. A validator can test those relations, but passing them does not establish that the bar came from a complete or correctly aligned trade set.

### What the values permit and forbid

Permitted, assuming the feed defines the fields as trade prices over the stated interval: the opening and closing eligible prices; the maximum and minimum eligible prices; the observed price range `H−L`; and the net endpoint change `C−O` (or a chosen return transform). With consistent and documented volume semantics, the bar also permits the reported aggregate volume and any properly defined sums across compatible child intervals.

Not permitted from OHLC alone: whether the high came before the low; the path between open and close; the number or timing of reversals; the number of visits to a price; a continuous path, realized variance, or executable fill sequence; whether a particular stop/limit level was touched before another; or a causal claim that buyers or sellers controlled the interval. A bar’s high and low do not establish the ordering of events. The OHLC mapping discards the order of interior observations.

A synthetic logic-only example illustrates the loss. Path A: `100 → 110 → 90 → 105`; Path B: `100 → 90 → 110 → 105`. Both produce `O=100, H=110, L=90, C=105`, yet the extreme ordering differs. These are synthetic paths, not market observations and not evidence of trading edge.

The additional timestamps studied by Tepelyan identify when open/high/low/close observations occurred, rather than adding the missing full trade path. The paper reports improved VWAP prediction from timing-augmented one-minute data for Russell 3000 constituents in 2021, but that result is an **empirical finding** for its stated sample, target, features, models, and test interval. It does not establish a universal effect, reconstruct the entire intrabar path, or demonstrate a profitable strategy. [4, §§3.1.2, 4.2–4.4, 5]

### Conditions, exceptions, and interpretation limits

Apply the definition only after identifying whether a feed aggregates trades, quotes, midpoint prices, settlements, or another observation universe. Do not assume the words “OHLC” mean the same eligible records across vendors. Databento lists trade-condition handling, timestamp basis, retroactive breaks, publication timing, and daily-session choices as implementation differences. [2]

CME’s education material says traders use wick/body shapes to infer buying/selling pressure and “control.” That is best classified as **practitioner interpretation** of a chart, not a consequence proven by the four extrema. The candle alone lacks the event sequence and participant-side detail needed to establish that explanation. [3]

### Bounded falsifiable test protocol

For a proposed venue/feed adapter, freeze one venue, one spot instrument, one documented interval, one UTC date, and the feed’s published eligible-trade/filter policy. Obtain that interval’s complete trade records and published bars. Independently sort trades using the provider’s documented event-time/tie-break convention; compute first price, last price, extrema, and any documented volume sums. Reconcile only after matching time boundaries and correction/condition policies. The concept’s field-mapping hypothesis fails if a source-defined field is inconsistent with the independently computed result on any fully covered interval, or if the adapter claims path-order facts not present in its inputs. Record unresolved trade-time ties or correction policy as a test blocker rather than guessing. This is a proposed test, not a test already run.

## Concept 2 — A bar timestamp denotes a provider-defined interval; current bars may be provisional

### Proposed definition and claim type

A time-bar timestamp commonly denotes the **start** of an aggregation interval, not the instant of the open trade. This is a **data definition**, but the exact boundary grid, timezone, selector semantics, empty-interval behavior, and publication/finality behavior are provider-specific. The timestamp alone does not establish that a bar is complete.

Binance Spot REST identifies klines by open time, provides open and close times, permits interval alignment in a selected timezone, and states that request `startTime` and `endTime` remain UTC regardless of that timezone. Its WebSocket UTC+8 stream says the bar intervals open/close in UTC+8 while the payload’s event, start, and close timestamps are Unix timestamps interpreted in UTC. The WebSocket field `x` explicitly says whether the kline is closed. [5, “Kline/Candlestick data” query parameters and response tuple] [6, “Kline/Candlestick Streams for UTC” and “with timezone offset”]

Databento identifies `ts_event` as the inclusive start of its bar aggregation period, based on trade-message receive timestamps (`ts_recv`), and states that its daily bars are UTC-date based. It notes that exchange-session daily bars may require building from a finer interval. [2, “Aggregate bars (OHLCV),” `ts_event`, “Best practices”]

Coinbase Exchange documents a candle bucket’s `time` as its start time and limits listed granularities; its REST page warns that there are no published data points for intervals with no ticks. The Advanced Trade candle schema also names `start` as the start of the interval. The cited Coinbase candle documentation does not specify a universal edge-inclusion rule or a close/final flag. [1, “Time Range” and “Response Items”] [9, `Candle.start`]

### Completed versus open bars

Kraken’s OHLC REST contract says the last returned entry is always the current, not-yet-committed timeframe, regardless of `since`; it can include up to 720 committed entries plus that current entry. Kraken’s historical-data guide says the current candle has not closed and can change until the interval ends, and instructs clients to replace a stored candle when a subsequent poll returns the same start time. [7, endpoint description and `since` parameter] [8, “OHLCV candles,” “Polling”]

Binance’s WebSocket `x` flag is an explicit closed/open signal. Coinbase Advanced Trade’s candle WebSocket page describes five-minute buckets updated every second, but the cited schema does not expose a corresponding closed flag. Update cadence alone is therefore not proof of finality. [6, kline field `x`] [9, page title/description and `Candles` message schema]

“Completed” should mean the provider says the interval has closed/committed under that feed’s contract, not that the record can never be revised. Databento warns that vendors may differ on retroactive trade breaks and precisely when a bar is closed or published. [2, “Best practices”]

### Conditions, exclusions, and counterexamples

Do not merge or compare bars merely because their displayed interval widths match. Require compatible start/end boundaries, timezone/session anchor, price universe, and empty-interval rules. Binance provides UTC and UTC+8 kline conventions; Databento’s daily bars are UTC-based; those facts are counterexamples to assuming one universal “day.” [2] [5] [6]

Missing bars do not have one universal meaning. Coinbase Exchange says it publishes no data for intervals without ticks. Databento says it prints no record when there is no trade. Kraken REST instead returns a zero-count bar whose OHLC equal the previous close and whose volume and VWAP are zero. Kraken’s downloadable OHLCVT files include only intervals in which trades occurred. Thus even two official Kraken data products distinguish empty-interval handling. [1, “WARNING”] [2, “Aggregate bars (OHLCV)”] [7, endpoint description] [10, “About the data”]

The cited API pages establish start labels and some close labels, but do not provide a universal cross-venue rule for whether selector endpoints are inclusive, nor do they specify every vendor’s tie-breaking or late-correction behavior. Those policies remain feed-specific gaps.

### Bounded falsifiable test protocol

For one symbol and one provider’s real-time API, capture 30 consecutive interval transitions at a single granularity, retaining raw messages and server/local receive times. For Binance, assert that `x=false` observations are treated as provisional and the provider’s `x=true` observation is marked closed; verify the start and close timestamps against the documented selected timezone. For Kraken, retain the current row across polls and verify that the same start-time row is replaceable until it ceases to be current; do not infer finality merely from `since`. Assert there is one normalized key per `(venue, market, interval, bucket-start, timezone/session convention)` and flag missing/duplicate/overlapping buckets. Any mismatch falsifies the adapter’s boundary/finality rule; it does not by itself show the provider is wrong. This is a proposed test, not a test already run.

## Concept 3 — Volume is a typed quantity, not a universal scalar

### Proposed definition and claim type

Every OHLCV volume field must be associated with a venue/feed, instrument type, and unit. For a spot pair with base asset `B` and quote asset `Q`, base volume is a quantity in `B`; quote-asset volume is a notional-like aggregate in `Q`. A raw number without its denomination cannot safely be compared, added, or given an economic interpretation across feeds. This is a **data definition** and a dimensional-analysis rule.

Binance Spot’s kline tuple distinguishes “Volume,” “Quote asset volume,” “Number of trades,” “Taker buy base asset volume,” and “Taker buy quote asset volume.” Its WebSocket schema explicitly labels `v` as base asset volume and `q` as quote asset volume. Binance’s Spot glossary defines the base asset as the first symbol asset/quantity and quote asset as the second asset used to quote prices. [5, response tuple fields `[5]`–`[10]`] [6, kline fields `v`, `q`, `V`, `Q`, `n`] [11, “baseAsset” and “quoteAsset”]

Coinbase Advanced Trade’s candle WebSocket specifies `volume` as the base amount traded during the interval. Kraken’s downloadable OHLCVT page explicitly defines volume as total traded quantity in the base asset and describes the downloadable format as API-equivalent candlesticks. Kraken REST returns volume and count fields; use Kraken’s explicit OHLCVT unit statement when interpreting that documented spot-candle data. [9, `Candles` schema field `volume`] [10, opening definition and “About the data”] [7, `tickData` tuple]

Where individual eligible spot trades have base quantities `qᵢ` and prices `pᵢ` expressed as quote per base, a directly computed base aggregate is `Σqᵢ` (units of base), while a directly computed quote aggregate is `Σ(pᵢqᵢ)` (units of quote), subject to each feed’s trade and rounding rules. These are not interchangeable. A trade count is neither quantity nor notional. A derivative, contract, inverse product, or vendor-normalized feed may use a different unit; no unit is inferred here without that instrument’s specification.

### Conditions and counterexamples

The generic Coinbase Exchange REST candle description says only “volume of trading activity” and does not state the currency unit on that page. Do not transfer the base-unit definition from Coinbase’s separate Advanced Trade WebSocket schema to every Coinbase product or API without checking that product’s own spec. [1, “Response Items”] [9, `Candles` schema field `volume`]

Kraken documents no-trade intervals as zero volume and zero count in REST OHLC, whereas its downloadable files omit no-trade intervals. A missing bar therefore is not synonymous with measured volume zero, and zero is not synonymous with missing data. [7, endpoint description] [10, “About the data”]

Even within an exchange, provider documentation can qualify by API family: Binance says its Spot glossary definitions may differ for Futures, Options, and other APIs. A validator must not reuse a Spot volume-unit mapping for a derivative contract without checking its specific schema. [11, glossary disclaimer]

### Bounded falsifiable test protocol

For one documented spot pair and one one-hour period, retrieve trade-level records and one-minute candles from the same venue/API family. Preserve product metadata defining base and quote. Compute `Σqᵢ` and `Σ(pᵢqᵢ)` from the eligible trades using the provider’s documented filters; compare only with the explicitly documented base-volume and quote-volume fields, allowing only published rounding precision. Verify that the trade count is not mapped into either quantity field and that a unit label survives storage and export. The mapping hypothesis fails if a documented field differs beyond its precision/tolerance after scope and boundaries are reconciled, or if a volume number reaches downstream use without an attached unit. This is a proposed test, not a test already run.

## Atomic proposal register

| ID | Title | Suggested status | Why this is atomic |
| --- | --- | --- | --- |
| `OHLCV-01` | OHLC summarizes ordered observations and cannot identify a unique intrabar path | `DRAFT` | One statement about the information retained by the five-field price summary and the consequence of lossy aggregation. |
| `OHLCV-02` | Bar timestamps and completion are provider-defined | `DRAFT` | One statement about interval identity, alignment, provisional state, and provider finality metadata. |
| `OHLCV-03` | Volume must carry its venue-defined unit | `DRAFT` | One statement about volume as a typed field, distinct from trade count and other denominations. |

These are documentation-backed data constraints, not empirical trading hypotheses. `DRAFT` is appropriate because the project’s lifecycle/validator/retrieval process is proposed in unmerged PR #7; no repository governance decision has established these concepts as canonical. The protocols above can be run as bounded conformance tests before any later lifecycle decision. No repository was changed and no test described here was executed.

## Evidence strength and unresolved points

The exchange and vendor pages are primary specifications for their own API fields and response behavior. That is strong evidence for what those specific feeds say, but not a universal OHLCV standard. The core path non-identifiability is a direct mathematical consequence of retaining only first, last, minimum, and maximum; it does not depend on a market sample. The timing-feature result is a single empirical study using a named U.S. equity sample and VWAP prediction task; it supports only that bounded empirical claim. CME’s interpretive language is practitioner education, not causal validation.

Important gaps for later project work: (1) no single standard governs cross-venue boundary alignment, empty bars, correction handling, or completed-bar revisions; (2) Coinbase Exchange candle REST’s volume denomination is not identified in its cited endpoint doc; (3) the cited venue docs do not settle all selector endpoint inclusivity or event-time tie-break rules; (4) futures, derivatives, contract multipliers, and quote-notional conventions need API-family-specific sources before their volume units are standardized; and (5) the cited empirical timing paper does not test trading performance or establish generalizability beyond its stated universe and period.

## References

[1]: https://docs.cdp.coinbase.com/api-reference/exchange-api/rest-api/products/get-product-candles "Get product candles — Coinbase Exchange API"
[2]: https://databento.com/docs/schemas/ohlcv "Aggregate bars (OHLCV) — Databento schemas"
[3]: https://www.cmegroup.com/education/courses/technical-analysis/chart-types-candlestick-line-bar "Chart Types: candlestick, line, bar — CME Group"
[4]: https://arxiv.org/html/2509.16137v1 "Enhancing OHLC Data with Timing Features: A Machine Learning Evaluation — arXiv preprint"
[5]: https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market "Market — Binance Spot REST API"
[6]: https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/ws-streams/~ "Spot WebSocket Market Streams — Binance Developer Docs"
[7]: https://docs.kraken.com/api-reference/market-data/get-ohlc-data "Get OHLC Data — Kraken API"
[8]: https://docs.kraken.com/exchange/guides/general/historical-data "Historical data — Kraken Developers"
[9]: https://docs.cdp.coinbase.com/api-reference/advanced-trade-api/websocket/candles "Candles — Coinbase Advanced Trade WebSocket API"
[10]: https://support.kraken.com/articles/360047124832-downloadable-historical-ohlcvt-open-high-low-close-volume-trades-data "Downloadable historical OHLCVT market data — Kraken Support"
[11]: https://developers.binance.com/en/docs/products/spot/faqs/spot_glossary "SPOT API Glossary — Binance Developer Docs"

All listed sources were accessed on 2026-12-10 UTC.
