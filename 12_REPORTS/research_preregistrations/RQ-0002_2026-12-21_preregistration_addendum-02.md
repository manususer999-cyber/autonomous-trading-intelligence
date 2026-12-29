# RQ-0002 preregistration addendum 02 — raw-trade coverage limitation

- **Frozen at:** 2026-12-21 06:18 UTC, before calculating any OBV/CVD/RVOL association statistic.
- **Binds to:** the original preregistration and addendum 01 in this directory.
- **No change to:** symbols, venue, 4h timeframe, 2025 sample, chronological split, metric formulae, tests, bootstrap, or holdout.

## Execution failure and allowed fallback

The historical Kline snapshot completed. The first raw `/api/v3/aggTrades` pagination attempt failed with HTTP 400 because the endpoint rejected the submitted `fromId` plus `endTime` parameter combination. The code was corrected to paginate by `fromId` alone and discard records outside the preselected bar. The retry remained active for more than 10 minutes while retrieving the first preselected 4h validation interval; the terminal showed approximately 67.5 MB received on the API connection and no completed aggregate-trade sample file. The process was stopped to prevent an unbounded data transfer. No proxy association or holdout statistic had been computed at the time of stopping.

The original preregistration explicitly permits a documented-Kline-only result when raw trades cannot be shown complete, with trade-side validation marked incomplete. Therefore, the analysis may proceed only as a **Kline-field proxy comparison** using Binance Kline field `[9]` (taker-buy base volume) and `[5]` (total base volume), with `delta = 2 × field[9] − field[5]`. These documented fields are not relabeled as an independently reconstructed or raw-trade-verified CVD. The same frozen OBV20, RVOL20, symbols, interval, date window, and holdout metrics remain unchanged. Raw-trade validation will be reported as `INCOMPLETE` with zero completed validation windows; no alternative venue, pair, sample, or raw-trade subset will be substituted.

The process-control decision is based on acquisition burden and incomplete coverage only, not on the Kline-derived statistics. The study remains a time-ordered historical measurement holdout from data retrieved after the event dates, not a strict contemporaneous point-in-time archive test, blind forecast, or predictive/trading evaluation.
