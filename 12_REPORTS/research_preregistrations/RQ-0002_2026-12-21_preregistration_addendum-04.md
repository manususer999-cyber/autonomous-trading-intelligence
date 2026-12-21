# RQ-0002 preregistration addendum 04 — holdout timestamp metadata correction

- **Recorded at:** 2026-12-21 06:20 UTC, before the metadata-corrected rerun.
- **Binds to:** the original preregistration and addenda 01–03.
- **First output:** The Kline-only rerun emitted the preregistered statistics for both assets, but the displayed `holdout_last_open_utc` metadata was wrong (`2025-07-18T08:00Z`) because the code subtracted a millisecond interval after converting the endpoint timestamp to seconds. The sample filtering itself used milliseconds; the reported holdout row count was 732 for each asset, and the frozen input covers 2025-09-01 through the 2025-12-31 20:00 UTC open. The first JSON result will be preserved unchanged as an output with a metadata defect.
- **Inspection status:** The values were emitted and reviewed. This cohort is therefore `INSPECTED`; it must not be described as an untouched or blind test. No rule, feature, data, sample, or metric was changed after seeing the values.
- **Correction scope:** Fix only the timestamp-unit expression and emit a second results filename, preserving the first. Recompute the exact same metrics from the same SHA-256-identified Kline snapshot using seed `20261221`; make no new data request. Any numerical discrepancy beyond deterministic reproduction will be reported, not tuned away.
