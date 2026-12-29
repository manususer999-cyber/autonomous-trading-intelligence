# RQ-0002 preregistration addendum 01 — execution details

- **Frozen at:** 2026-12-21 06:04 UTC, before any historical OHLCV or aggregate-trade data request.
- **Binds to:** `RQ-0002_2026-12-21_preregistration.md` as committed at `8575c9668c43e0306510aa4e45bf632a8db5d909`.
- **No change to:** question, symbols, venue, interval, sample dates, split, measures, or hypotheses in version 1.

## Bootstrap implementation

Use non-circular moving blocks of 42 consecutive 4h observations. For each of 2,000 replicates, sample block-start indices uniformly from all valid starts `0..n−42`; concatenate sampled blocks until at least `n` observations are reached, then truncate to `n`. Keep the observation order inside each block. Compute Spearman rank correlation with average ranks for ties. The 95% interval is the 2.5th and 97.5th percentiles of replicate correlations. Use NumPy-compatible pseudo-random seed `20261221`. If fewer than 42 valid holdout rows remain for an asset, do not report a bootstrap interval for that asset; report the descriptive statistic and mark interval `INCOMPLETE`.

For sign agreement, omit rows where either normalized rolling flow measure equals zero; report the matched-sign count and eligible denominator separately. No threshold beyond the preregistered positive-association direction is used to declare a result successful.

## Point-in-time provenance limitation

The data will be requested from Binance's historical REST API on 2026-12-21, not from an immutable archive captured contemporaneously at each 2025 bar. The event timestamps and completed-bar cutoffs will be honored, and no post-2025 observations will enter the statistics, but historical endpoint records may not prove exactly what was available to a user at each original event time. Therefore, even if the temporal holdout is clean, the study must be described as a **time-ordered historical measurement holdout**, not a strict as-known-at-the-time point-in-time archive test, blind forecast, or predictive out-of-sample validation. Record retrieval time, response coverage, and SHA-256 checksums for retained inputs. If strict archive linkage is a required acceptance condition, mark that criterion `NOT MET` rather than upgrading the claim.

## Reporting constraint

The comparison concerns contemporaneous measurement agreement only. It does not estimate future returns, forecast direction, or trading performance. Raw-trade/Kline reconciliation and series completeness must be reported before interpreting the association statistics; failed or incomplete reconciliation does not authorize substituting OHLCV/OBV for trade-side CVD.
