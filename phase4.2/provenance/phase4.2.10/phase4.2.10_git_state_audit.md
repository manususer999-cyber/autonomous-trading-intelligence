# Phase 4.2.10 — Phase 4.2.9 Git State Audit

**Observed:** 2026-12-26 10:06 UTC (GitHub API and `git ls-remote`).
**Audited target:** `a36598c8d21bdddbf1cef43a33b90ad2ef3c4dbd` on `phase4.2.9/final-consistency-20261226`.
**Scope:** state verification only; no Phase 4.2.9 candidate changes.

## Live branch and PR state

| Ref / PR | Live state | Details |
|---|---|---|
| `main` | unchanged at `7cd2c09840a898d75aa5b3da7550eba292be50a7` | Confirmed using `git ls-remote origin refs/heads/main`. |
| Phase 4.2.8 base | `a4074495dfe2d2e225a09384084e3f2ab04c7d31` | `phase4.2.8/semantic-consistency-20261225`. |
| Phase 4.2.9 head | `a36598c8d21bdddbf1cef43a33b90ad2ef3c4dbd` | `phase4.2.9/final-consistency-20261226`; its parent is `a4074495dfe2d2e225a09384084e3f2ab04c7d31`. |
| PR #21 | OPEN / DRAFT | [PR #21](https://github.com/manususer999-cyber/autonomous-trading-intelligence/pull/21); base `phase4.2.8/semantic-consistency-20261225` at `a4074495dfe2d2e225a09384084e3f2ab04c7d31`, head Phase 4.2.9 at `a36598c8d21bdddbf1cef43a33b90ad2ef3c4dbd`. |
| PR #19 | OPEN / DRAFT | [PR #19](https://github.com/manususer999-cyber/autonomous-trading-intelligence/pull/19); base `phase4.2.6/evidence-recovery-20261224` at `28ffeb1d2ca69d11f306f995697af418ebbf9d0c`, head `phase4.2.7/migration-contract-20261224` at `0d4d59a989e854f78f0e2233ad09c85bf55f7e69`. |
| PR #20 | OPEN / DRAFT | [PR #20](https://github.com/manususer999-cyber/autonomous-trading-intelligence/pull/20); base Phase 4.2.7 at `0d4d59a989e854f78f0e2233ad09c85bf55f7e69`, head Phase 4.2.8 at `a4074495dfe2d2e225a09384084e3f2ab04c7d31`. |

The remote refs and PR API payloads were freshly queried. This Phase 4.2.10 work has not modified `main`, PR #19, PR #20, or PR #21.

## Committed validation and trust-anchor artifacts

At `a36598c8d21bdddbf1cef43a33b90ad2ef3c4dbd`, the following are present in the committed tree: the Phase 4.2.9 integration test file (11 test methods), the Phase 4.2.9 validation-results report, the trust-anchor implementation, and its regression tests. [1][2][3]

The trust-anchor implementation pins `phase4.2/provenance/phase4.2.8/reference_provenance_registry.json` to SHA-256 `cc3edd61b1a9db98d0de7f3f33a36e71a81462b7f4d7b844f62d9624c51567bf`. The bytes of the committed registry match that digest. The 11-test Phase 4.2.9 file passed **11/11** when rerun at the audited checkout; the full applicable suite passed **84 tests plus 66 subtests**. The provenance-specific class passed **9/9** in each isolated proposal copy.

## Current checkout validation snapshot

The full results and reproduction distinctions are in [`phase4.2.10_validation_results.json`](phase4.2.10_validation_results.json). In brief: schema PASS; semantic PASS; migration PASS with DRAFT/PENDING preserved; Phase 4.2.6 manifest/evidence integrity PASS (33 evidence files); provenance regression PASS. The current uncorrected consistency validator returns two expected baseline findings corresponding to RC-02 and RC-03, while all 8/8 negative checks pass. In isolated copies with both exact proposals, consistency returns PASS with 0 errors and all 8 negative checks passing. The baseline finding is not hidden or represented as a passing result.

The committed Phase 4.2.9 correction manifest contains a duplicate JSON object member named `expected_validator_effect` in the RC-03 entry. A pair-preserving parse confirms two distinct strings; Python's ordinary JSON parser keeps the latter, which is the parser behavior used by the reproduction harness. This is recorded as an audit defect only. **No Phase 4.2.9 manifest or candidate file was changed.**

## References

[1] [Phase 4.2.9 validator integrity tests](https://github.com/manususer999-cyber/autonomous-trading-intelligence/blob/a36598c8d21bdddbf1cef43a33b90ad2ef3c4dbd/tests/test_phase4_2_9_validator_integrity.py)
[2] [Provenance trust-anchor implementation](https://github.com/manususer999-cyber/autonomous-trading-intelligence/blob/a36598c8d21bdddbf1cef43a33b90ad2ef3c4dbd/phase4.2/migration/provenance_contract.py)
[3] [Phase 4.2.9 validation report](https://github.com/manususer999-cyber/autonomous-trading-intelligence/blob/a36598c8d21bdddbf1cef43a33b90ad2ef3c4dbd/phase4.2/provenance/phase4.2.9/validation_results.json)
[4] [Phase 4.2.9 committed report directory](https://github.com/manususer999-cyber/autonomous-trading-intelligence/tree/phase4.2.9/final-consistency-20261226/phase4.2/provenance/phase4.2.9)
[5] [Phase 4.2.6 evidence-integrity validator](https://github.com/manususer999-cyber/autonomous-trading-intelligence/blob/a36598c8d21bdddbf1cef43a33b90ad2ef3c4dbd/phase4.2/provenance/phase4.2.6/validation/validate_phase4_2_6_manifest.py)
