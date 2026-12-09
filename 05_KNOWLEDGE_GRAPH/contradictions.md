# Contradictions and scope tensions

| ID | Claim A | Claim B | Why they may differ | Test / resolution | Status |
|---|---|---|---|---|---|
| X-0001 | A broad weighted regime score can summarize factors | A single score may hide data gaps and conflicting horizons | Composite weights may be arbitrary or regime-dependent | Test preregistered versions against simple baselines; keep vector of factors visible | OPEN |
| X-0002 | Lower-timeframe confirmation may improve entry timing | User's strategic horizon privileges weekly/monthly structure | Execution convenience differs from strategic signal quality | Separate strategic thesis from optional execution refinement; evaluate independently | OPEN |
| X-P4-01 | OBV can describe directional accumulation of bar volume | Trade-side CVD estimates aggressor-side signed executions | They use different inputs and neither is a universal substitute for the other | Compare only when OHLCV and trades align by venue/time; never infer CVD from OBV | DRAFT |
| X-P4-02 | Resting book depth may indicate displayed liquidity | Executed trade flow records transactions that occurred | Orders can be added/cancelled without execution; snapshots can lag | Keep order-book and trade data separate and compare timestamped observations | DRAFT |
| X-P4-03 | Higher-timeframe context may corroborate a lower-timeframe setup | Nested bars reuse the same underlying observations | Visual agreement can be dependent rather than independent evidence | Trace shared data and test incremental value beyond a single-timeframe baseline | DRAFT |
| X-P4-04 | Historical chart labels can be defined using future neighboring bars | Point-in-time decisions cannot use later bars | Confirmed pivots incur recognition delay; hindsight labels overstate real-time availability | Store pivot rule and first-knowable timestamp; replay only data available then | DRAFT |
| X-P4-05 | Volume is treated by some chart methods as confirmation | Aggregate volume has no signed direction by itself | Volume may show participation while price response or trade-side data show direction | Report volume and signed flow separately; test incremental predictive contribution | DRAFT |
| X-P4-06 | Stop price can express an analytical invalidation | A stop order's fill can differ from its trigger | Venue mechanics, gaps, liquidity and order type affect realized loss | Model venue-specific execution and slippage; do not equate invalidation with guaranteed fill | DRAFT |
| X-P4-07 | Multiple tested variants can reveal a better-fitting rule | Selection across many variants inflates in-sample performance | More trials increase data-snooping risk; correction depends on test design | Preserve trial count and use appropriate correction plus untouched temporal validation | DRAFT |

These rows describe tensions or scope differences, not necessarily logical contradictions. All Phase 4 entries remain candidate research notes and have not been owner-approved.
