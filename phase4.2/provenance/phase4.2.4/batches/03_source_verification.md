# Batch 03 source verification

**Retrieval time:** 2026-12-15T12:04Z. Sources were already in the Phase 4 source registry; no new topic or source was introduced.

- **S-P4-11:** Penn State STAT 414 Lesson 18.3 and Example 18.5 support the distinction that independence implies zero correlation under the lesson’s conditions, but the converse fails. The extraction did not render all formulas cleanly; no numeric example was reconstructed.
- **S-P4-12:** White abstract/§1 and §§2.a–2.b support data snooping definition, benchmark comparison, maximum statistic, and bootstrap method within the paper’s assumptions. The paper is not evidence of future profitability.
- **S-P4-13:** Definitions 2.1–2.2, Algorithm 2.3, §3.1, and §6 were reviewed. Algorithm 2.3 directly specifies synchronous rows in a T×N matrix, a subsample-estimable metric, and an even number of equal-dimension row blocks. §6’s figures are tied to the stated simulated/strategy setup.
- **S-P4-14:** The ALFRED documentation directly states the January 1990 US unemployment example: 5.3% reported on 1990-02-02, revised to 5.4% on 1996-03-08. It remains explicitly an economic-data example.

## Capture limitations

The extraction tool returned public-page text and a PDF text extraction; those outputs and a transparent excerpt file are retained in `source_captures/batch03/`. A separate direct `curl` attempt failed TLS certificate validation. Verification was not disabled, so no raw upstream response bytes were archived. The batch manifest hashes the local extraction artifacts only; it is not an upstream-source hash.

## Corrections associated with findings

K-P4-009-C03 is now worded as a general inferential point and no longer says “market variables.” The historical prior payload is preserved in the batch before snapshot and the batch finding ledger. The K-P4-009 source-byte limitation remains `NEEDS SOURCE`. K-P4-010 now separates the input requirements of White and CSCV; the counterexample anchor cites S-P4-12/S-P4-13 rather than PR #9 notes. K-P4-011 retains the exact ALFRED values only with the verified primary-page locator.
