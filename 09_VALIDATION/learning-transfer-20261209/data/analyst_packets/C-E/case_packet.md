# Chart packet C-E

This packet contains completed Bybit V5 Spot OHLCV candles only through a hidden UTC cutoff. It contains 180 displayed 4H bars, 365 displayed daily bars, and 120 displayed weekly bars for the subject, plus a daily Bitcoin reference series. Dates and original symbols are withheld. Each timeframe and each series is rebased independently so its first displayed close equals 100. OHLC fields are relative indices, not USD/USDT prices. `bar_index` increases from oldest to newest.

`volume_base` is base-asset volume as returned by Bybit Spot. RVOL is candle volume divided by the median volume of up to 20 preceding completed candles on the same source/timeframe; the current candle is excluded from its baseline. OBV adds base volume when close rises versus the previous close, subtracts it when close falls, and is unchanged at equality; the displayed OBV is rebased to zero at the first displayed bar. OBV values across timeframes are not comparable.

The Bitcoin daily reference is a context series. Relative performance is computed over matched completed daily closes as `(1 + target return)/(1 + BTC return) - 1`, shown for 30/90/180 prior days in `relative_context.csv`. The provider returns no executed-trade aggressor field in this packet; CVD is not supplied.

Only data at or before the hidden cutoff are present. The upper cutoff filter is `bar_start + interval <= cutoff`. The analyst should not infer post-cutoff prices or look up the asset/date.
