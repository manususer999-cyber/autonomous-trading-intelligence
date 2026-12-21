# Batch 03 — Retrieved source passages

**Retrieved at:** 2026-12-15T12:04Z (UTC; tool response time converted from 14:04+02:00). These passages were returned by the public-source extraction tool from the already-registered URLs below. They are extracted text, not publisher-signed files or raw HTTP response bytes. A direct `curl` attempt to archive raw responses failed certificate verification; TLS verification was not disabled. No new source was introduced.

## S-P4-11 — Penn State STAT 414, “The Correlation Coefficient”

URL: https://online.stat.psu.edu/stat414/Lesson18.html

- Lesson 18.3 “Understanding Rho” and Example 18.5: the page states that independence implies zero correlation, while the converse does not hold; Example 18.5 is identified as a case with zero correlation but non-independence.
- The extraction does not expose some mathematical notation cleanly, so this review relies on the page's explicit prose summary and named example, not a reconstructed formula or numeric setup.

## S-P4-12 — White, “A Reality Check for Data Snooping”

URL: https://www.ssc.wisc.edu/~bhansen/718/White2000.pdf

- Abstract / §1: “Data snooping occurs when a given set of data is used more than once for purposes of inference or model selection.” The stated procedure tests whether the best model in a specification search has predictive superiority over a given benchmark.
- §2.a (printed pp. 1100–1101): defines the null over the maximum across candidate models relative to the benchmark.
- §2.b and §3: detail the max statistic and bootstrap implementation. The retrieved extraction supports the existing method-specific description; it does not justify recasting Reality Check as a general profitability test.

## S-P4-13 — Bailey et al., “The Probability of Backtest Overfitting”

URL: https://www.davidhbailey.com/dhbpapers/backtest-prob.pdf

- Definitions 2.1–2.2 (printed pp. 9–10): describe overfitting/PBO in relation to the in-sample selected strategy’s out-of-sample rank.
- Algorithm 2.3 (printed pp. 10–12): explicitly specifies a real-valued `T × N` performance matrix; each column is a trial, rows are synchronous across trials, and the metric must be estimable on subsamples. It then partitions rows into an even number `S` of equal-dimension submatrices and forms complementary IS/OOS sets.
- §3.1 (printed p. 13): describes estimating PBO through CSCV.
- §6 (printed p. 25): gives an application based on a random-walk-generated daily price series and a strategy-parameter search. Its reported figures are specific to that simulated setup.

## S-P4-14 — Federal Reserve Bank of St. Louis, ALFRED API

URL: https://fred.stlouisfed.org/docs/api/fred/alfred.html

The page states that ALFRED archives FRED data by adding the real-time period when values were originally released and later revised. It gives the exact example: on February 2, 1990, the January 1990 US unemployment rate was reported as 5.3 percent; on March 8, 1996, that same January 1990 value was revised to 5.4 percent. The example is about this economic series and does not establish a general market-data revision rule.
