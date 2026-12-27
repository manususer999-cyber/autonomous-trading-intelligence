# Compatibility, migration, and rollback plan

## Compatibility decision

The proposed edit authorization is an external governance event, not a knowledge lifecycle event. It must not be added to `review_history`, the `OWNER_APPROVAL` enum, the canonical record schema, retrieval eligibility, or the `APPROVE_KNOWLEDGE` comment parser. A future audit receipt may use a separate authorization ledger with its own schema and event types.

No current consumer should accept `OWNER_EDIT_AUTHORIZATION` as permission to retrieve or promote knowledge. The existing `APPROVE_KNOWLEDGE` protocol remains exact and unchanged. The schema, migration validator, semantic validator, candidate approval verifier, lifecycle gate, record builder, alignment writer, retrieval core, retrieval CLI, and their existing tests are not modified by this proposal.

Current `main` contains only `README.md`. The candidate consumers reviewed here exist at PR #22 head, not in current `main`. A Draft PR based on PR #22 therefore proposes a design alongside candidate code; it does not deploy it or make it an operational repository rule.

## Staged implementation gates

1. **Design review:** review the protocol, payload schema, threat model, compatibility plan, and synthetic tests. No GitHub authorization event, candidate record change, or lifecycle transition occurs.
2. **Implementation proposal:** only after the design is accepted, add an isolated verifier and durable consumption ledger behind an explicit non-production boundary. The verifier must perform read-only GitHub API calls and fail closed. Existing `APPROVE_KNOWLEDGE` code must remain byte-identical unless a separately reviewed change is authorized.
3. **Synthetic integration:** exercise API-shaped fixtures for identity, scope, expiry, revocation, replay, race detection, path allowlisting, and lifecycle invariants. Run existing retrieval and migration tests. No actual owner event or project record may be used as a positive fixture.
4. **Owner-system check:** before any real edit authorization, verify effective branch/ruleset enforcement and ledger durability with repository-admin access. A 403 or a branch `protected` flag alone is not enough. Produce exact canonical after-row hashes in an isolated copy and have the owner review the complete payload.
5. **Execution:** requires a separate, new explicit owner action on the exact PR head. Execute only the authorized diff as one fast-forward commit. Keep PR draft and do not merge or alter `main` absent separate authorization.
6. **Post-execution verification:** independently inspect the commit diff, all 13 lifecycle tuples, review history, affected canonical rows, unrelated row hashes, and the consumed-event receipt. Any mismatch blocks further action.

## Migration requirements

No migration is needed for existing records because the protocol does not add fields to them. A future implementation needs a separate authorization ledger schema with unique event IDs, nonce, authenticated owner ID, repository ID, PR/head, exact patches, before/after digests, issue/expiry/revocation/consumption timestamps, and resulting commit SHA. It must reject duplicate event IDs/nonces and must not map any edit authorization to `OWNER_APPROVAL`.

The durable ledger's storage and append-only properties are currently unresolved. That is a blocking prerequisite for live use, not something this proposal claims to have solved. The current review-history schema is unsuitable as the ledger because it represents knowledge review/lifecycle and is ordinary mutable record data.

## Rollback

For this design-only branch, rollback is a normal revert or closure of the separate Draft PR. PR #22, `main`, candidate records, cards, canonical rows, and lifecycle fields remain untouched.

If a later isolated verifier is implemented, disable its invocation first, revoke outstanding edit grants, and retain the audit ledger. Revert the verifier through a separate reviewed change. Never roll back candidate record data or canonical rows automatically; any record correction rollback is itself a new field-level change requiring a fresh explicit owner authorization.
