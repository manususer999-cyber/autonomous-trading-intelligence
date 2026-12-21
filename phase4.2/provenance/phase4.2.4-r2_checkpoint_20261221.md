# Phase 4.2.4-R2 — Checkpoint 1 (2026-12-21)

## State at checkpoint

- Branch: `phase4.2.4-r1/targeted-remediation-20261216`
- Baseline HEAD: `62f4b67d70bf2697c9473b3c93aa75da20b09a2c`
- `origin/main`: `7cd2c09840a898d75aa5b3da7550eba292be50a7`
- PR #14: OPEN, draft; PR #15: OPEN, draft, still based on PR #14.
- No R2 commit or push has occurred at this checkpoint. No PR was merged and `main` was not modified.
- The pre-existing untracked `phase4.2/provenance/phase4.2.4-r1/lifecycle_gate_candidate/__pycache__/` was left untouched; new test caches were removed.

## Batch 1 implementation

Added a canonical consumer at `scripts/retrieve_knowledge.py` and core at `scripts/knowledge_core.py`, preserving the real PR #7 CLI contract (`--main-commit`, `--packets`, optional `--output`) while changing the data source to the pinned `origin/main` JSONL and per-record canonical files. The consumer checks the current local `origin/main` reference against the supplied SHA, schema-validates every record, requires the JSONL row and per-record JSON to agree, validates provenance against the pinned source registry and evidence-note headings, gates canonical lifecycle states and owner-approval evidence, checks historical approved content against the approval commit, performs explicit scope and condition checks, and returns approved claim text and source references. There is no CSV/adapter/fallback option. Natural-language applicability/exclusion/invalidation text is not executable and fails closed; the supported fixture grammar is explicit and deliberately small.

Added `requirements-runtime.txt` for `jsonschema>=4.18,<5` and `tests/test_canonical_retrieval_runtime.py`. Tests create disposable Git repositories with `TEST_FIXTURE` data and a mock `gh` executable; they do not run Retrieval against the real `main`.

## Tests

Commands:

```text
python3 -m py_compile scripts/knowledge_core.py scripts/retrieve_knowledge.py tests/test_canonical_retrieval_runtime.py
python3 -m unittest -v tests.test_canonical_retrieval_runtime
```

Results: compile exit code `0`; unit/E2E exit code `0`; **9 tests passed**. Covered cases include eligible synthetic approval, pending state, legacy-field mutation, stale content after approval, incorrect comment/PR merge status, revoked state, source-registry hash mismatch, bad SHA pin, JSONL/per-record disagreement, missing packet scope, and unparseable applicability text. The only positive approval is explicitly a mocked `TEST_FIXTURE`; it is not a real owner approval or operational acceptance.

## Independent findings retained

- There is no canonical Retrieval consumer or canonical JSONL data in `origin/main` at the pinned main SHA. No Retrieval command was run against it. The R2 candidate is therefore implemented/tested in isolation only.
- PR #7 is the only actual CLI consumer found, but it is unmerged and CSV-based; PR #8 has an operational-labeled diagnostic mode that can be authorized by mutated legacy fields and is not integrated. Neither was represented as operationally safe.
- Semantic baseline remains `255` errors: `166 archive_hash`, `68 quality_notes`, `21 retrieved_at_utc`. Consistency baseline remains `50` archive-hash mismatches. R2 did not modify validators or claim these findings resolved. Independent audit verified `572ce9…` hashes the historical PR8 note at PR8 SHA, while `6d6f13…` hashes the current evidence-note file; these are distinct local files, not publisher-byte hashes. No broad field rewrite was made.
- PR #2 and PR #7 original knowledge CSVs at their cited SHAs contain headers only; migration remains `INCOMPLETE`, with no synthetic records created to fill the gap.
- All canonical records remain `DRAFT/PENDING`; no lifecycle, approval, or knowledge content was changed.

## Provisional status

`IMPLEMENTED` and `TESTED` in an isolated synthetic repository. `NOT INTEGRATED` into `main`; no live owner approval was tested; no operational retrieval or acceptance is established. Further work is required for R2 report, manifest, independent final checks, PR #15 update, and push after another GitHub-state check.

## Candidate file SHA-256 at checkpoint

- `scripts/knowledge_core.py`: `752a851c3213565731d99675e0a768da47030387f0ac91243afd640c4048cf09`
- `scripts/retrieve_knowledge.py`: `ecbc941be3ac2b791e710b2f82e97dbf94a1d21a3a1b9620730d9bb1547826f6`
- `tests/test_canonical_retrieval_runtime.py`: `cffadfe040170a061493c4fb456c3c8686be78596c052cc853a870c13cc2df7b`
- `requirements-runtime.txt`: `bc195740d1e136d168c3aa33fca36cc6a661703427a56954e55f627ac900d5d9`
