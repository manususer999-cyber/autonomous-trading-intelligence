# Concepts

| Concept ID | Name | Definition | Operationalization | Sources | Status |
|---|---|---|---|---|---|
| C-0001 | Completed-candle confirmation | A condition verified only after the selected candle closes | Store venue, timeframe, close timestamp, and threshold rule | Governance evidence standards | DRAFT |
| C-0002 | Spot participation proxy | Venue-specific evidence from spot volume/OBV; not taker CVD | Maintain OBV separate; no side attribution from OHLCV | Volume analysis | DRAFT |
| C-0003 | Liquidity-trap hypothesis | Alternative path that may invalidate a superficial breakout/breakdown reading | Specify both-side confirmation/invalidation; no motive attribution | Liquidity | DRAFT |

| C-0004 | Planetary longitude convention | A numeric planetary longitude is incomplete without centre, reference plane/epoch, apparent/geometric convention, ephemeris and UTC event time | Store the full coordinate configuration; treat unlabeled settings as unknown | JPL Horizons; USNO glossary | DRAFT |
| C-0005 | Retrospective blind case | Outcome data are withheld during analysis, but the declared outcome window ended before forecast freeze | Record preregistration, forecast freeze, horizon end, and data retrieval times separately; do not call prospective OOS | ATI-BLIND-CHART-AAVE-2026-12-04-v1 | DRAFT |
| C-0006 | Scenario status versus target attainment | A price-trigger status and invalidation sequence are distinct from a directional target result or strategy P&L | Store UTC milestones and target-side interaction separately; require preregistered fill rules for P&L | ATI-BLIND-CHART-AAVE-2026-12-04-v1 | DRAFT |
