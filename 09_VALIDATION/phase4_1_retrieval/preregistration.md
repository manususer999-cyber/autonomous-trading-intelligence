# Phase 4.1 retrieval test preregistration

- **Run date:** 2026-12-12 UTC.
- **Purpose:** evaluate retrieval quality on unapproved Phase 4 draft records only; separately verify that the canonical path reads the pinned `main` commit and returns no draft knowledge.
- **Canonical baseline:** `main` commit `7cd2c09840a898d75aa5b3da7550eba292be50a7`; PR #7 head `b7ecace3bba9f14663bbfbfd5292349d29a2c593`.
- **Candidate diagnostic corpus:** PR #8 head `bc535e5423c62adb9fef80670efe436cbbcee426`, containing 13 `DRAFT` records. It is not approved knowledge.
- **Frozen artifacts (SHA-256 from that PR #8 checkout):**
  - `scripts/phase4_search_config.json`: `6ebd403b4bb0fb6b7cecdcd259a43c85ece8ee9ff95c55ca4affeb756417b29f`
  - `scripts/phase4_draft_retrieval_diagnostic.py`: `ec13b093512d3a0c593b8b3ad30e3348352eafb7595d1b0969621ac8530c3b62`
  - `01_KNOWLEDGE/knowledge_index.csv`: `71884ebca16e7eac5b66aefda836c4d8bc6162478e762b0a1b300d8b41b8f9f5`
  - `01_KNOWLEDGE/search_aliases.csv`: `eaa6081de55cadb25084e7a3c74fb0f6ade77715bcb9b2b6acc0e766e0d739c4`
- **Development data excluded from the final test:** the 16 synthetic cases `Q01–Q16` already in PR #8, and their labels. They may be cited only as the previous development-set result.
- **New holdout:** 20 newly authored unlabeled prompts, prepared by a query author who does not see the retrieval code, weights, or old questions. A separate annotator will map the prompts against the 13 draft records without seeing retrieval outputs. The prompts and gold key remain separate files. The code receives prompts only.
- **Methods to compare, without changing their settings:**
  1. Existing combined-text cosine baseline with its PR #8 threshold `0.06`.
  2. Existing six-field weighted BM25 with the frozen PR #8 weights (`5.0, 3.0, 2.0, 1.5, 1.0, 0.5`), `k1=1.2`, `b=0.75`, and positive-score candidate rule.
  3. Exact controlled-alias retrieval over the frozen bilingual alias table; score by number of matched aliases and break ties by concept ID.
  4. A fixed hybrid ranking: exact alias match first, then weighted BM25 score, then alias-match count, then concept ID; return at most three candidates.
- **Semantic retrieval:** not run. The PR #8 repository has no embedding model, vector index, or configured semantic-retrieval endpoint. No substitute model call will be improvised for this holdout.
- **Evaluation:** report gate accuracy separately; for top-3 eligible queries report Precision@3, Recall@3, MRR, and pooled FPR@3 over the 13-record corpus. For blocked/out-of-scope cases report surfaced candidates as wrong-application events, separately from normal retrieval precision. Report incorrect candidate IDs and missed relevant IDs per case.
- **No tuning:** the holdout will be run once with the frozen methods above. Do not adjust field weights, stemming, aliases, thresholds, tokenizer, gate logic, or K using these results. Any subsequent change requires a separate development set and a new untouched test set.
- **Scope limit:** even favorable results measure retrieval over one synthetic set and 13 unapproved records. They do not validate source content, semantic understanding in general, or market/trading performance.
