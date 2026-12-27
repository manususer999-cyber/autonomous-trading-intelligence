# Phase 4.2.11.4 — synthetic authorization protocol

**Status: locally implemented and synthetically verified. Not live-ready.** This package contains a pure verifier and a disposable SQLite consumption ledger. It has no GitHub client, no correction executor, no production record access, and no connection to the knowledge-approval flow.

## Contents

- `owner_edit_authorization_v1.py` — strict synthetic-only verifier and transaction ledger.
- `static_isolation_guard.py` — AST preflight for exact test selection and dependencies.
- `security_test_matrix.md` — individual results for all 50 final synthetic tests.
- `threat_model_update.md` — controls and residual risks.
- `live_integration_readiness_checklist.md` — future integration gates; all remain unresolved or unimplemented.
- `validation_report.md` and `validation_results.json` — reproducible commands, run details, and results.
- `change_manifest_and_rollback.md` — exact path scope and rollback instructions.
- `static_isolation_results.json` and `test_run_output.txt` — captured preflight and final test output.

Synthetic fixtures are independently authored under `tests/owner_edit_authorization_synthetic/`. They contain only `SYNTH-*` identifiers and generic values. They are not copied from candidate records, cards, canonical data, registries, or prior correction proposals.

## Protocol behavior

The verifier rejects any non-synthetic repository, owner, record, correction, or path. It parses a two-line payload with duplicate-key rejection, checks repository and owner numeric identity, the authenticated actor, comment author and association, PR status and base/head SHAs, exact correction values and record hashes, canonical-row hashes, generator path/digest evidence, and exact changed-file scope.

The authorization event ID is derived from the synthetic comment ID. A nonce and a revision binding are checked against the ledger. `BEGIN IMMEDIATE`, unique event and nonce constraints, and one status transition make local consumption atomic among processes sharing this SQLite file. Expiry and revocation reject consumption. A partial update or process crash before commit leaves the event active for a safe retry.

The protocol preserves `knowledge_state`, `approval_state`, `knowledge_layer`, and `review_history`. It rejects an `OWNER_APPROVAL` event and accepts no unknown payload keys. It does not call or alter the existing `APPROVE_KNOWLEDGE` mechanism.

## Limits

SQLite here is disposable local test storage. It is not tamper-proof, append-only against its host administrator, replicated, or suitable for multiple machines. API evidence in the tests is synthetic and does not establish live GitHub identity. The verifier does not fetch or verify the bytes behind a generator path, execute a generator, apply a patch, write a canonical file, or push a commit. Passing tests does not grant authorization or change any lifecycle state.

See the readiness checklist before any later live-integration proposal.