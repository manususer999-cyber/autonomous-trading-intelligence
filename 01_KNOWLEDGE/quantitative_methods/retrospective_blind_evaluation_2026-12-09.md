# Retrospective blind evaluation and timing status

**Record ID:** K-2026-1209-RETROBLIND. **Status:** `DRAFT`, proposed methodological clarification. **Scope:** single AAVEUSDT Bybit Spot case with a hidden post-cutoff window.

A chart may be evaluated blind in the limited sense that the analyst does not see the later data before freezing a written forecast. That condition does not make the case prospective out of sample when the calendar evaluation window ended before the forecast was registered or frozen. Preserve the actual timestamps and call that design a `retrospective blind case`; reserve `prospective OOS` for forecasts frozen before their future outcome windows begin.

A censor gap is part of the evidence record. Do not infer an earlier trigger, invalidation, target, or retest inside it. Filter candles by interval end so the unfinished boundary candle is excluded. Save the frozen forecast and its hash before requesting hidden data, then save the retrieval timestamp and hash of the archived eligible-bar dataset.

For scenario outcomes, store raw UTC milestones separately from the single status label: trigger, completed confirmation, invalidation, retest and target-range interaction. The status must follow the registered rule; if that rule does not define whether a target is reached by a cross from the adverse side, or whether a wick condition is local to one candle or applies to the full path, preserve the ambiguity instead of changing the rule. A directional target interaction is not simulated P&L. P&L requires preregistered entry, fill, fees, spread, slippage, position size, exits, and a suitable baseline.

In case `ATI-BLIND-CHART-AAVE-2026-12-04-v1`, the window ended at 2026-12-09T00:00Z, while the forecast freeze receipt was 01:08:01Z. Post-cutoff data remained hidden until 01:08:27Z. The case is therefore retrospective blind, not prospective OOS. It records one case and cannot establish general accuracy or profitability.

This record refines evaluation terminology and provenance. It does not change market triggers, portfolio rules, or the original forecast.
