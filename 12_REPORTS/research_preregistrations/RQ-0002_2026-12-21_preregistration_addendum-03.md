# RQ-0002 preregistration addendum 03 — first Kline-only attempt

- **Recorded at:** 2026-12-21 06:19 UTC, before a corrected rerun.
- **Binds to:** the original preregistration and addenda 01–02.
- **Event:** The first Kline-only calculation loaded the captured sample and executed the registered metric calculations, but failed while assembling the output because the sample-count field treated raw Kline arrays as parsed records. The exception occurred before writing or printing `results.json`; no correlation, sign-agreement, bootstrap, or RVOL association values were emitted or reviewed. The failure and process exit are retained as a validation event, not deleted.
- **Correction scope:** A code-only correction will count sample timestamps from the already parsed records. It does not change source data, metric definitions, sample, split, formulas, or inference rules. The same holdout has been processed once internally, so the corrected output will be labeled a rerun of an **inspected computation cohort**, not an untouched blind test. No value-informed tuning has occurred.
- **Re-run condition:** Use the exact captured Kline snapshot and registered seed `20261221`; do not query new market data or alter the frozen test.
