# Phase 4 core application sequence

**Status:** proposed workflow only. The linked concepts remain `DRAFT`; this document does not make them operational.

## 1. Freeze the question and data cutoff

Record the asset, pair, venue, Spot or derivative market, timeframe, retrieval time in UTC, and last completed candle. Name the source schema and volume units. Keep incomplete bars marked as early-warning data.

## 2. Retrieve records with the correct authority

Start from a pinned `main` SHA. Operational use may return only records marked `APPROVED` and `OPERATIONAL_KNOWLEDGE` on that SHA. If the relevant record exists only on a PR branch, report that operational knowledge is unavailable. Diagnostic branch retrieval must be labeled separately and must not guide an actual portfolio decision.

## 3. Describe price before labeling structure

State observed OHLC, completed highs/lows/closes, and the pivot rule before assigning a trend, break, or reclaim label. Include the first time the classification was knowable. Keep alternative labels when definitions differ.

## 4. Separate the measurement families

Report bar volume with its unit and same-source baseline. Compute OBV only from consistent OHLCV and read it as its own cumulative path. Compute trade-level CVD only from executed trades with a verified aggressor-side field. If the provider documents aggregated taker-buy volume in a candle schema, a bar-level delta may be calculated as `2 × takerBuy − total` in the same unit and scope; label it candle-aggregated taker delta, not trade-level CVD, and do not infer intrabar sequence. Describe order-book depth separately from executions. Missing or undocumented fields make the corresponding inference unavailable.

## 5. Align timeframes and information availability

Document timezone, bar-boundary convention, and whether the higher-timeframe candle has closed. Lower and higher bars that share observations do not count as independent evidence. Reject historical inputs that include values unknown at the stated cutoff.

## 6. Audit evidence and data quality

Trace repeated signals to their shared source and window. Record revisions, missingness, delays, and transformations. If a claim depends on an unarchived or revised observation, state that limitation beside the claim.

## 7. Build falsifiable scenarios

For each scenario, record a price trigger, completed-candle confirmation, invalidation, relevant evidence source, alternative path, and reassessment time. Distinguish analytical invalidation from an order fill. Include fees, slippage, liquidity, and venue-specific order behavior when discussing execution.

## 8. Label evidence, not profit odds

Report whether support is strong, moderate, weak, or insufficient for the specific claim. Do not turn that label into a win probability. A trading-edge claim requires preregistered definitions, point-in-time data, a suitable sample, an untouched time split, costs, and a baseline.

## Concept references

The draft records are in [`phase4_knowledge_core_drafts.md`](../01_KNOWLEDGE/core_principles/phase4_knowledge_core_drafts.md). Status and source links are in [`knowledge_index.csv`](../01_KNOWLEDGE/knowledge_index.csv) and [`source_registry.csv`](../04_RESEARCH/source_registry.csv). The proposed candidate gate is in [`phase4_candidate_retrieval_boundary.md`](../11_LEARNING_SYSTEM/phase4_candidate_retrieval_boundary.md).
