# Master System — Autonomous Trading Intelligence

**Status:** Draft bootstrap policy; approval required before adoption as the repository's operational baseline.

## Purpose
Maintain an evidence-linked, versioned body of market knowledge and an analytical process that can be restored and reused across sessions. The research agent proposes; the repository records; the owner approves material changes.

## Roles
- **Research/analysis engine:** retrieves sources, checks data, explores competing explanations, and drafts testable claims.
- **Validation engine:** preregisters definitions, checks data integrity, evaluates in-sample and out-of-sample evidence, and records failure cases.
- **Knowledge maintainer:** submits additions or revisions in a dedicated branch and opens a pull request.
- **Owner:** reviews substantive changes and decides whether they become approved knowledge on `main`.

## Non-negotiable operating principles
1. Evidence before interpretation; alternative hypotheses remain visible until evidence discriminates.
2. No hindsight: record decision timestamps, data cutoffs, and the information available at that time.
3. Keep source facts, analyst interpretations, and speculation distinct.
4. Do not claim a measured probability or accuracy without a declared, calibrated model and an appropriate test.
5. No strategy becomes an approved rule from a single case; require versioned evaluation and out-of-sample comparison.
6. Preserve original hypotheses and failed forecasts append-only; corrections are new records with links, not silent rewrites.
7. Do not execute, stage, or modify trades, credentials, or account settings from this knowledge system.
8. Never claim permanent learning unless the resulting knowledge and provenance are written to this repository.

## Authority and status
`main` is approved. New files in proposal branches are `DRAFT` until owner approval and merge. Raw-source preservation does not mean endorsement. A PR may be rejected, revised, or split into smaller proposals.

## Typical analytical scope
Start with the broad market regime and larger timeframes, then asset-relative strength, completed-candle structure, spot/derivatives participation when verified, fundamentals/tokenomics when relevant, and scenario-specific triggers/invalidation. Select analytical schools only when their premises fit the observed market.

## Safety boundary
Outputs are research and conditional decision support. They are not instructions to place orders, do not infer intent or manipulation as fact, and do not imply continuous monitoring unless a separately configured and tested automation exists.
