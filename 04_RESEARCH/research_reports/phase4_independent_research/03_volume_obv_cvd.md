# Volume, OBV, CVD, and order flow

**Research note for the knowledge-core proposal — 2026-12-10**

This note proposes three atomic concepts for review. All statuses are **DRAFT**; none is approved or canonical. The project context supplied for this phase says GitHub `main` contains only `README.md` and PR #7 is open and unmerged. This research does not modify GitHub or treat PR #7 as authoritative.

## Core distinction

Volume records traded quantity or notional over a defined product, venue, and interval. Price records transaction prices; OHLC compresses those prices to four interval statistics. In futures, CME defines volume as the number of contracts bought and sold over a period, and explicitly says total volume does not reveal whether traders are buying or selling, or opening or closing positions. A contract purchase to close a short still adds one contract of volume. Those are data-definition facts, not a directional signal. [1]

A cryptocurrency spot candle may expose multiple volume units. Binance's Spot glossary defines the symbol's base asset as the asset whose quantity is traded, and the quote asset as the asset in which price is quoted. For `BTCUSDT`, quantity is BTC and price is quoted in USDT. Its spot market API presents kline fields for total volume, quote-asset volume, trade count, and taker-buy base- and quote-asset volumes. These are not interchangeable units. A calculation must retain the provider's product-specific field semantics. [2] [3]

At the trade level, base quantity is `q_i`; quote notional is `p_i × q_i`, assuming a linear spot pair and no contract multiplier. Over a candle, base volume is `Σq_i`, while quote volume is `Σ(p_i × q_i)`. They differ when trade prices differ and have different units. Derivative contract volume, inverse contracts, and provider-specific volume conventions require their own documented conversion; do not assume the spot identity applies unchanged. [2] [3]

OHLCV does not preserve intrabar sequence, individual trades, or initiator side. Multiple distinct trade streams can share the same open, high, low, close, and total volume. CME's stated limitation—that volume does not identify buy/sell or open/close status—matches that information-loss point. [1] OBV adds a price-close direction rule, but that rule still is not an observed aggressor-side label.

## Atomic concept 1 — volume is an interval aggregate, not signed trade direction

**Definition and claim type.** Data-defined fact: volume is the market-data provider's aggregate of executed quantity, contract count, or notional for an instrument and interval. The exact unit is instrument/API-specific. Price is measured separately. Futures contract volume counts the contracts traded, not the number of participants or a net of buyers and sellers. [1] [2]

**What the measure supports.** If the field and product convention are verified, it supports statements about quantity/notional traded in the covered market over the covered interval and comparison across intervals in the same consistent unit and coverage. It does not, by itself, identify the aggressor, participant intent, position opening/closing, net inventory change, or future price direction. CME explicitly cautions that volume does not show whether traders are buying or selling or opening or closing. [1]

**Synthetic unit check (logic only; not a market example or trading-edge test).** For two synthetic BTCUSDT fills at 60,000 and 61,000 USDT/BTC, each for 1 BTC, base volume is 2 BTC and quote notional is 121,000 USDT. The different numbers express different units, not conflicting measurements. This calculation tests dimensional logic only.

**Counterexample to a directional reading.** In futures, one contract bought to close a short contributes one contract to volume under CME's example. The same volume field could also result from a new long opening against a seller, or a liquidation against a newly opened short; the aggregate count alone cannot distinguish those cases. [1]

**Bounded validation protocol.** On one named venue, instrument, and documented spot pair, take 20 finalized candles and their complete constituent trade records. For each candle, independently sum base quantity and `price × quantity`; reconcile them to the API's base-volume and quote-volume fields within documented rounding precision, and check that the reported OHLC is the extrema/open/close of the included records. Record the symbol's base/quote assets and the interval boundary convention. Any mismatch outside documented precision falsifies that field mapping or aggregation assumption. This is a data-integrity test, not an empirical trading test.

## Atomic concept 2 — OBV signs interval volume by close-to-close price change

**Definition and claim type.** Mathematical indicator definition: for periods `t`, prior OBV `O_(t−1)`, close `C_t`, prior close `C_(t−1)`, and nonnegative period volume `V_t`,

`O_t = O_(t−1) + V_t`, when `C_t > C_(t−1)`;

`O_t = O_(t−1) − V_t`, when `C_t < C_(t−1)`;

`O_t = O_(t−1)`, when `C_t = C_(t−1)`.

TradingView and StockCharts document these three branches, including no change on an equal close. StockCharts describes the first plotted value as the signed first-period volume; implementations may use different initial baselines, which shift the absolute level but not subsequent increments when all other inputs/rules match. [4] [5]

**Data fact versus interpretation.** The recurrence is the data/algorithm definition. Calling positive OBV “buying pressure,” “accumulation,” or a leading signal is a practitioner interpretation of an indicator built from total bar volume and the close-to-prior-close sign. TradingView and StockCharts describe such uses as a theory or possible interpretation; these statements do not establish that OBV records actual buyer-initiated executions or predicts future returns. [4] [5]

**What it permits and forbids.** OBV permits reconstructing the cumulative sum of each bar's total reported volume multiplied by `+1`, `−1`, or `0` according to close comparison. It permits comparing the OBV path or its increments on a consistently defined instrument, volume unit, interval, and initialization. It forbids inferring that each bar's volume was executed by buyers on up closes or sellers on down closes. It cannot recover trade-by-trade aggressor side, time order within a bar, participant identity, opening/closing intent, or an execution-level buy/sell imbalance. [1] [4] [5]

**Synthetic example and counterexample (logic only; no trading edge).** Let two synthetic bars each have total volume 10. If bar 2 closes above bar 1, its OBV increment is `+10`, even if its constituent trade records contain 8 units of seller-initiated executions and 2 units buyer-initiated. Conversely, a down close produces `−10` regardless of whether the constituent trades are mostly buyer-initiated. The close sign is a bar classification rule, not an execution-side observation.

**Bounded validation protocol.** Implement the recurrence independently and compare it to the selected platform's OBV output on a deterministic fixture of 100 bars, including higher, lower, and equal closes, zero volume, and the documented seed. Require exact agreement for all 100 increments and agreement in level after applying the same seed. Separately construct two synthetic fills with identical timestamps, prices, and quantities but opposite aggressor labels; confirm their OHLCV and OBV are identical while their signed trade deltas differ. These tests validate logic and non-substitutability only; they do not test trading edge.

## Atomic concept 3 — CVD needs signed executions; order flow may include more than trades

**Definition and claim type.** Data/algorithm definition: given individual executed trades `i`, quantity `q_i` in a specified unit, price `p_i`, and an aggressor sign `s_i` (`+1` buyer-initiated, `−1` seller-initiated), signed trade delta for interval `t` is `Δ_t = Σ_(i∈t) s_i q_i`, and cumulative volume delta is `CVD_t = CVD_(t−1) + Δ_t`, subject to a stated reset/anchor. If quote notional is the intended unit, use `Σ s_i p_i q_i` consistently instead. Do not mix base quantity, quote notional, contract counts, or venue units in the same sum.

Sierra Chart documents its Cumulative Delta Bars – Volume as the cumulative sum over the chart or trading day of Ask Volume minus Bid Volume, and says the study requires historical bid/ask volume data to render complete history. It distinguishes a separate tick-count version from the volume version. This supports the delta construction and shows that coverage and reset choices are part of the operational definition. [6]

**Aggressor-side requirement.** A signed trade-volume delta requires a side label for each included execution (or a sufficient aggregate of signed buy and sell quantities). Suitable inputs include a venue-provided taker/aggressor field or a trade record with documented maker/taker semantics. Binance defines `isBuyerMaker` as whether the buyer was maker and describes an aggregate trade as trades from the same taker order at the same time and price. For that documented Spot API, a true buyer-maker flag indicates the buyer was maker, so the seller was the taker for that aggregate; a false value means buyer was not maker. This inference is limited to that API's documented field semantics and should not be ported blindly to other venues/products. [3]

When an authoritative aggressor label is absent, bid/ask quote comparison or tick rules are classification estimates, not ground truth. Lee and Ready's Journal of Finance study discusses why quote-based signing can fail: quote updates can be recorded before the trades that triggered them, and trades inside the spread are difficult to classify; they examined quote timing and tick tests in NYSE/AMEX data. The paper's institutional setting and historical data limit direct generalization to modern crypto venues, but its documented measurement problem remains relevant to any classification method that infers direction from proxies. [7]

**CVD versus broader order flow.** CVD is a cumulative measure of signed executions under a specified classifier and unit. “Order flow” is used inconsistently in practice. In market microstructure research, order-flow imbalance can include changes in best-bid/best-ask queues caused by market orders, limit orders, and cancellations, not only executed trade volume. Cont, Kukanov, and Stoikov define OFI from these order-book events and report an empirical short-horizon relation to price changes for 50 U.S. stocks in NYSE TAQ data; they report that OFI explains price changes better than traded volume in their study. This is an empirical result for their sample and construction, not a general law, nor proof that CVD or a trading rule predicts returns. [8]

**What it permits and forbids.** With complete, correctly signed executions, CVD permits a cumulative accounting of buyer- versus seller-initiated executed quantity (or notional) over the selected instrument, venue, interval, and anchor. It may be compared across time only with unit, coverage, aggregation, classifier, and reset held consistent. It forbids equating positive CVD with net ownership accumulation, net cash flow, the number of buyers, informed trading, or guaranteed upward price pressure. Each executed trade has a buyer and a seller; the sign identifies which side initiated/took liquidity under the chosen convention, not the absence of the passive counterparty. CVD alone does not record unexecuted limit orders or cancellations, and thus is not interchangeable with queue-based OFI. [3] [6] [7] [8]

**Synthetic counterexample (logic only; not an observed market case or a trading-edge claim).** Two synthetic trades occur in one bar, both at price 100 and both for quantity 1. Their OHLC is `100/100/100/100`, and total volume is 2 in either stream. In stream A both trades are buyer-initiated, giving base-quantity delta `+2`; in stream B both are seller-initiated, giving delta `−2`. OHLCV and OBV are identical. This demonstrates why OHLCV or OBV cannot substitute for executed-trade signing: aggregation discarded the side labels.

**Bounded validation protocol.** For one venue/product/API and one complete trading session, ingest up to 1,000 trade records with documented aggressor-side fields. Hand-audit 20 randomly selected records against the provider's field definition; calculate per-bar buyer-initiated and seller-initiated quantities separately, compute `Δ_t`, and cumulate with a declared reset. Check that bar-side totals reconcile to total volume and that an independent implementation matches every interval. If quote-unit CVD is also wanted, separately calculate `p_i × q_i` and label it quote notional. Mark missing or inferred sides rather than silently filling them. Falsification includes side-sign inversion, non-reconciling totals beyond documented aggregation/rounding, or mismatches in the independently computed cumulative series. This is a data/implementation validation, not a test of predictive value.

## Evidence boundaries, exclusions, and open choices

The strongest evidence here concerns definitions in provider documentation and the OBV recurrence stated by multiple indicator references. The recurrence is deterministic once the volume field, period, close, and seed are fixed. Volume's interpretation as interest, pressure, accumulation, or a forecast is not part of that arithmetic definition.

CVD has no single fully specified definition unless the implementation states its signed-side source, quantity unit, venue coverage, trade aggregation rules, bar boundaries, reset, and treatment of missing/ambiguous records. The sources support ask-minus-bid cumulative volume in Sierra and a venue-specific maker/taker field in Binance; they do not establish one universal cross-venue CVD convention. For a crypto market, venue-level executed flow also does not equal consolidated market flow unless the data scope covers all relevant venues and products.

The Lee–Ready results support treating inferred direction as potentially misclassified, but its equity setting is not a direct estimate of error rates for crypto or any current venue. Cont et al. provide empirical evidence about queue-based OFI and high-frequency price changes for the study's U.S. equity sample. Neither source validates a general OBV/CVD profit edge. No market example or new empirical test was run for this note. The synthetic examples test arithmetic and information loss only.

The unresolved implementation choices are: base versus quote versus contract units; which venues/products are covered; whether a trade's aggressor is exchange-reported or estimated; how vendor trade aggregation treats multiple fills; whether CVD resets by session or continues across sessions; and whether “order flow” means signed executions or quote/order-book events. A knowledge-core entry should state these choices rather than collapse them under one label.

## Source record

Every source below was accessed on **2026-12-10 UTC**. Locators identify the relevant section or page-level location. A source locator is not a claim that its practitioner interpretation has been empirically validated.

1. **“What is Volume?”** — CME Group educational course, exchange education. URL: https://www.cmegroup.com/education/courses/introduction-to-futures/what-is-volume.html. Locator: “What is Volume?”, “Summary,” and “Price Levels” sections. Supports futures volume as contracts bought and sold per period, a purchase to close a short counting in volume, and the limitation that volume alone does not reveal buy/sell direction or opening/closing status. Accessed 2026-12-10 UTC.
2. **“Market” — Spot REST API** — Binance Developer Documentation, official exchange API docs. URL: https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market. Locator: “Kline/Candlestick data” response tuple and example; “Compressed/Aggregate trades list” response fields. Supports kline OHLCV-related and taker-buy base/quote volume fields, and trade-level price, quantity, timestamp, and buyer-maker flag. Accessed 2026-12-10 UTC.
3. **“SPOT API Glossary”** — Binance Developer Documentation, official exchange API glossary. URL: https://developers.binance.com/en/docs/products/spot/faqs/spot_glossary. Locator: entries `aggTrade`, `baseAsset`, `isBuyerMaker`, `kline`, `MARKET`, `Notional value`, `quantity`, and `quoteAsset`. Supports specific Spot definitions for taker-group aggregation, base/quote assets, maker flag, market-order behavior, and price-times-quantity notional; the page warns its glossary applies to the Spot API and can differ for Futures/Options. Accessed 2026-12-10 UTC.
4. **“On Balance Volume (OBV)”** — TradingView Help Center, charting-platform indicator documentation. URL: https://www.tradingview.com/support/solutions/43000502593-on-balance-volume-obv/. Locator: “Calculation” and “The basics” sections. Supports the three-branch close-to-prior-close recurrence and labels trend/divergence uses as indicator interpretations. Accessed 2026-12-10 UTC.
5. **“On Balance Volume (OBV)”** — StockCharts ChartSchool, practitioner indicator reference. URL: https://chartschool.stockcharts.com/table-of-contents/technical-indicators-and-overlays/technical-indicators/on-balance-volume-obv. Locator: “Calculating OBV,” “Interpreting OBV,” and the final formula block. Supports the recurrence, initial value convention, and explicit practitioner theory that volume can precede price; not proof of predictive efficacy. Accessed 2026-12-10 UTC.
6. **“Cumulative AskVolume and BidVolume Difference Bars (Cumulative Delta)”** — Sierra Chart documentation, trading-platform study documentation. URL: https://www.sierrachart.com/index.php?page=doc%2Fhelpdetails71.html. Locator: “Introduction” and Instructions items 4–6. Supports cumulative Ask Volume minus Bid Volume construction, chart/day scope and reset choice, and the requirement for historical bid/ask volume coverage. Accessed 2026-12-10 UTC.
7. **Charles M. C. Lee and Mark J. Ready, “Inferring Trade Direction from Intraday Data,” The Journal of Finance 46(2), 1991, pp. 733–746.** Peer-reviewed journal article; full text copy hosted by University at Buffalo. URL: https://www.acsu.buffalo.edu/~keechung/MGF743/Readings/Inferring%20trade%20direction%20from%20intraday%20data.pdf. Locator: abstract; Section I and p. 734; Section III, p. 739. Supports that intraday trade/quote data may require buy/sell inference, quote timing can precede trades, and inside-spread executions complicate quote signing; discusses lagged quotes and tick tests in its NYSE/AMEX setting. Accessed 2026-12-10 UTC.
8. **Rama Cont, Arseniy Kukanov, and Sasha Stoikov, “The Price Impact of Order Book Events,” Journal of Financial Econometrics 12(1), 2014, pp. 47–88.** Peer-reviewed empirical research; full text on arXiv. URL: https://arxiv.org/pdf/1011.6402. Locator: abstract; §1.1 “Summary”; §5 “Conclusion.” Supports the paper's definition of OFI from best-quote queue changes and its study-specific NYSE TAQ evidence for 50 U.S. stocks, including the short-horizon price-change relation. Accessed 2026-12-10 UTC.

## Proposed atomic concepts

### DRAFT — VC-01: Interval volume is unit-specific and unsigned

A volume field is an interval aggregate in a documented unit; by itself it does not identify trade initiator, intent, or position lifecycle. Permits volume comparisons under matched definitions; forbids reading raw volume as net buying/selling or direction. Apply only when provider, instrument, interval, and unit are known. Exclude unknown-volume semantics or undocumented cross-product comparisons. Bounded test: reconcile 20 candles to constituent records and documented aggregation. Sources [1]–[3].

### DRAFT — VC-02: OBV applies a close-direction sign to total period volume

OBV adds, subtracts, or carries forward the current period's total volume according only to whether the current close is above, below, or equal to the preceding close. Permits describing that cumulative arithmetic; forbids treating OBV as observed aggressor-side flow. Apply to consistently defined bars and volume units; exclude claims about trades or signals as facts. Bounded test: 100-bar recurrence parity and synthetic opposite-aggressor streams with identical OHLCV. Sources [4]–[5].

### DRAFT — VC-03: CVD requires signed executed volume; broader OFI includes book events

CVD is a cumulative total of explicitly signed execution quantity (or quote notional) under a declared side classifier, unit, scope, and reset. Broader queue-based order-flow imbalance may include limit additions, market orders, and cancellations. Permits accounting of classified initiated executions; forbids equating CVD with net ownership change, unexecuted liquidity, or broader OFI. Apply only where side labels/estimator and coverage are defined; exclude unsigned OHLCV/OBV inputs as a replacement. Bounded test: validate up to 1,000 documented venue-side records, hand-audit 20, and reconcile per-bar and cumulative sums. Sources [2]–[3], [6]–[8].

## References

[1]: https://www.cmegroup.com/education/courses/introduction-to-futures/what-is-volume.html "What is Volume?"
[2]: https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market "Market — Spot REST API"
[3]: https://developers.binance.com/en/docs/products/spot/faqs/spot_glossary "SPOT API Glossary"
[4]: https://www.tradingview.com/support/solutions/43000502593-on-balance-volume-obv/ "On Balance Volume (OBV)"
[5]: https://chartschool.stockcharts.com/table-of-contents/technical-indicators-and-overlays/technical-indicators/on-balance-volume-obv "On Balance Volume (OBV)"
[6]: https://www.sierrachart.com/index.php?page=doc%2Fhelpdetails71.html "Cumulative AskVolume and BidVolume Difference Bars (Cumulative Delta)"
[7]: https://www.acsu.buffalo.edu/~keechung/MGF743/Readings/Inferring%20trade%20direction%20from%20intraday%20data.pdf "Inferring Trade Direction from Intraday Data"
[8]: https://arxiv.org/pdf/1011.6402 "The Price Impact of Order Book Events"
