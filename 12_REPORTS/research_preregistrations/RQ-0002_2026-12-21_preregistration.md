# RQ-0002 — preregistration (2026-12-21)

- **Run ID:** `LE-RQ0002-PREREG-2026-12-21-01`
- **Frozen at:** 2026-12-21 06:03 UTC
- **Repository:** `manususer999-cyber/autonomous-trading-intelligence`
- **Approved-knowledge baseline:** `main` at `7cd2c09840a898d75aa5b3da7550eba292be50a7` (read-only; contains `README.md` only)
- **Proposal context:** RQ-0002 appears as `Open`/`Pending` in PR #2, not in `main`. The owner separately and explicitly approved this study for Monday 2026-12-21, limited to Spot participation proxies versus CVD on the same venue and timeframe. This report does not promote the proposal or any result to approved knowledge.

## Question and scope

On Binance Spot BTCUSDT and ETHUSDT 4-hour UTC candles, how closely do a candle-volume-derived OBV flow proxy and total-volume RVOL co-vary with taker-side trade flow (CVD) when venue, symbol, interval, and observation windows are aligned?

This is a **measurement/convergent-validity pilot**, not a current-market view, directional forecast, trade strategy, or profitability test. No next-candle returns, portfolio, chart setup, or trading recommendation will be analyzed. Results will not be generalized beyond the tested symbols, venue, interval, and period.

## Sources and definitions frozen before retrieval

1. **Binance Spot market-data endpoints** — `https://developers.binance.com/docs/binance-spot-api-docs/rest-api/market-data-endpoints` (accessed 2026-12-21 UTC). The documentation defines `/api/v3/aggTrades` records with price `p`, base quantity `q`, event time `T`, and `m` (whether buyer was maker); the endpoint aggregates fills at the same price/time from one taker order. Klines support 4h, UTC by default, and expose total base volume `[5]`, close `[4]`, close time `[6]`, and taker-buy base volume `[9]`.
2. **Binance Spot glossary** — `https://developers.binance.com/docs/binance-spot-api-docs/faqs/spot_glossary` (accessed 2026-12-21 UTC). `isBuyerMaker` indicates whether the buyer was maker. For trade-side reconstruction: `m=false` means buyer was not maker (buyer taker; positive delta), while `m=true` means buyer maker (seller taker; negative delta). This sign mapping is a derived interpretation of the documented field, not a ready-made CVD field.
3. **Silantyev (2019), “Order flow analysis of cryptocurrency markets”** — `https://link.springer.com/article/10.1007/s42521-019-00007-w` (accessed 2026-12-21 UTC). The publisher abstract describes BitMEX XBTUSD perpetual-contract trade/quote data and contemporaneous price-change relationships. This is prior literature context only: it does not establish that the result transfers to exchange Spot volume proxies, this 4h design, or out-of-sample prediction. The article page exposes an abstract/preview; no claim about inaccessible full-text details will be made.

## Frozen sample and split

- **Venue / product:** Binance Spot only; no cross-venue pooling.
- **Symbols:** BTCUSDT and ETHUSDT, selected before retrieval as a two-symbol pilot; each will be reported separately.
- **Interval / timezone:** 4h candles, UTC (`timeZone=0` or omitted default); use completed bars only.
- **Observation range:** candles opening from `2025-01-01 00:00 UTC` through `2025-12-31 20:00 UTC` inclusive. Retrieve sufficient pre-period bars for the lagged OBV and RVOL calculations, but include no pre-period observations in reported test statistics.
- **Development segment:** 2025-01-01 through 2025-08-31. Used only to test parsing, completeness, and calculation code; no thresholds or definitions may be tuned from results.
- **Temporal holdout:** 2025-09-01 through 2025-12-31. All preregistered association statistics are reported here. No random shuffle. The holdout is not a forecast test because no future-price outcome is used.
- Exclude any incomplete bar, duplicate open time, missing bar, invalid volume, or endpoint error. Do not fill or interpolate. Report actual sample counts and gaps. If the specified history is unavailable, label the corresponding result `INCOMPLETE`; do not substitute a different period or venue.

## Measures frozen before retrieval

All volume quantities are in **base asset units** and are computed independently per symbol.

1. **Trade-side delta and rolling CVD imbalance:** For each 4h bar, sum Binance aggregate-trade `q` with sign `+` when `m=false` and `−` when `m=true`. The per-bar signed delta is `ΔCVD_t`. Define the trailing-20-bar normalized CVD measure as `CVD20_t = sum(ΔCVD[t-19:t]) / sum(volume[t-19:t])`. This is a rolling, normalized measure, not an absolute all-history cumulative CVD level.
2. **Kline cross-check for raw trade-side coverage:** Kline-implied delta is `2 × taker_buy_base_volume − total_base_volume`. Reconstruct the same delta directly from `/api/v3/aggTrades` for the first Monday of each calendar month in 2025, using the 4h bar opening at 00:00 UTC, for both symbols (up to 24 preselected bars). Paginate to the bar end and verify coverage; do not accept a truncated 1,000-row page as complete. Report per-bar absolute and relative differences. No arbitrary pass threshold will be chosen after seeing the values. If raw trades cannot be shown complete or material unexplained differences appear, do not describe the full kline-derived series as verified raw-trade CVD; limit conclusions to documented Kline fields and mark RQ-0002’s trade-side validation incomplete.
3. **Spot volume/OBV proxy:** OBV increment is `+volume_t` if `close_t > close_(t-1)`, `−volume_t` if `close_t < close_(t-1)`, and `0` if equal. Define normalized trailing-20-bar OBV flow as `OBV20_t = sum(OBV_increment[t-19:t]) / sum(volume[t-19:t])`.
4. **Spot volume participation proxy:** `RVOL20_t = volume_t / median(volume[t-20:t-1])`; the baseline uses only the 20 prior completed bars and excludes the current bar. If the denominator is zero, the value is missing.

## Preregistered tests

- **Primary construct-convergence test:** On the temporal holdout, compute per-symbol Spearman correlation between `OBV20_t` and `CVD20_t`, the number of valid observations, and sign agreement among observations where neither measure is zero. Report a 95% moving-block-bootstrap interval using fixed 7-day (42-candle) blocks and 2,000 resamples; preserve time order within each sampled block. This tests contemporaneous proxy agreement only.
- **Secondary descriptive test:** On the same holdout, report Spearman correlation between `RVOL20_t` and `abs(ΔCVD_t / volume_t)`. This asks whether higher volume participation coincides with larger absolute taker imbalance; it does not test direction.
- Report each asset separately; no pooled claim, multiple-model selection, threshold optimization, significance-driven subgroup search, or post-hoc window change. The two association hypotheses are directional expectations only; if estimates are null, negative, unstable, or data-limited, report that without changing definitions.

## Leakage controls and stop rules

- Commit/push this preregistration to the existing open PR #3 before requesting historical data or computing outcome statistics.
- Keep `main` read-only. The only data used in metrics is the frozen calendar-2025 sample; all metrics are formed from completed bars and their prior history. Holdout starts on 2025-09-01; development-period results cannot alter the frozen measures.
- Reconcile selected raw aggregate-trade intervals to Kline taker-buy/total-volume fields before claiming verified trade-side coverage. If API pagination, time alignment, or coverage is uncertain, report the gap and stop the affected test.
- Any changed symbols, dates, definitions, exclusions, statistics, or thresholds require a new versioned preregistration before using the revised design; the original remains intact.
- The study does not test predictive accuracy, trading performance, fees/slippage, or profitability. No `APPROVED` status is created.

## Prior-knowledge comparison to test

The prior daily report proposed Binance aggregate trades and Klines as candidate sources but explicitly left CVD construction and window definition unresolved. This preregistration resolves those definitions for a bounded pilot. The cited 2019 study is about a BitMEX perpetual instrument and contemporaneous microstructure; it motivates why trade-side flow may differ from price/volume proxies, but is not evidence that this Spot proxy comparison will hold. Bybit’s documented taker-side field and 60-trade Spot page limit were reviewed as a coverage contrast, but Bybit is excluded from the sample to preserve venue matching.
