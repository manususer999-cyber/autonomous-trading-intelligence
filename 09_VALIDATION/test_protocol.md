# Test Protocol

1. Write the hypothesis and decision rule before examining outcomes.
2. Define asset universe, venue, timeframe, signal timestamp, forecast horizon, entry/exit convention, invalidation, missing data, and exclusions.
3. Preserve immutable source data/version and configuration hashes. Avoid leakage, survivorship bias, and future revisions.
4. Separate development, validation, and untouched out-of-sample periods chronologically. Use appropriate dependence-aware methods (e.g., block bootstrap) when justified.
5. Compare with simple, relevant baselines including buy-and-hold where applicable. Include fees, spread, slippage, funding/borrow if modeled.
6. Report sample/event count, hit/false-alarm/miss rates, return distribution, drawdown, calibration if probabilities are forecast, uncertainty, and sensitivity.
7. Publish failures and multiple-testing risks. One case cannot promote a rule.
8. The owner approves any rule adoption through PR; tests do not auto-merge knowledge.
