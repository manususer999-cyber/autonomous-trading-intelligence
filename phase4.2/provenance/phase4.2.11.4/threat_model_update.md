# Threat model update: owner-edit authorization

## Scope and assets

This implementation evaluates a synthetic owner-edit authorization request. The protected assets in a future system would be candidate knowledge records, canonical rows, lifecycle state, approval history, and the authorization-consumption ledger. The current implementation has no access to those production assets and cannot apply changes.

## Threats covered by the local verifier

| Threat | Implemented response |
|---|---|
| Forged or mismatched owner/comment/actor identity | Compare numeric ID, login, user type, and `OWNER` association across independently supplied synthetic API objects and pinned policy. |
| Authorization replay | Derive event ID from comment metadata; enforce unique event and nonce keys; consume only from `ACTIVE`. |
| Authorization reused for a changed PR revision | Bind repository, PR, base SHA, head SHA, correction details, canonical effects, output scope, and prohibitions into a revision digest. |
| Broad or altered correction | Require exact correction IDs, record IDs, paths, JSON pointers, before/after values, and content hashes. |
| Production path or traversal supplied as scope | Accept only logical paths below `fixtures/synthetic/`; reject traversal and production canonical names. |
| Generator substitution or output expansion | Compare pinned generator path/digest with independent synthetic API evidence; require canonical output in the exact changed-path set. |
| Expiry or revocation | Reject expired/revoked states and append local audit actions. |
| Concurrent duplicate consumption | Use SQLite `BEGIN IMMEDIATE`, unique constraints, and a conditional `ACTIVE` to `CONSUMED` update. |
| Partial write or crash before commit | Close the connection without commit; the transaction rolls back. Synthetic tests cover injected failure and process termination. |
| Unauthorized knowledge promotion | Reject changes to lifecycle fields, review history, or an `OWNER_APPROVAL` event; reject undeclared payload properties. |

## Trust boundaries

The API-shaped fixture is not a live API response. The local policy and generator evidence are also synthetic. Hash comparisons establish consistency among fixture objects, not authenticity of real GitHub metadata or production file bytes. The ledger's unique constraints operate only inside one local SQLite database.

The evaluator returns an event identifier after consumption. It does not write a record, generate canonical data, invoke an approval routine, or push a commit. The verifier's synthetic path restriction is a test boundary, not a production path-authorization strategy.

## Residual risks

- A process with host-level access can alter or replace the SQLite database, remove audit rows, or restore an old copy. The audit table is append-style by application convention, not tamper-proof.
- The local database is neither replicated nor a multi-host consistency service. Its crash-recovery result does not establish durable storage behavior under hardware loss or failover.
- GitHub reads and repository writes are not part of one atomic transaction. A live implementation would face races between identity/revision checks, ledger consumption, and any future push.
- The synthetic generator-evidence field is supplied as fixture data. No real Git blob, release signature, or reproducible generation is verified.
- No live revocation reader checks edited, deleted, superseded, or conflicting comments.
- Effective branch/ruleset protections and credential write permissions remain unresolved for live operation. A GitHub 403 is an information-visibility gap, not evidence that protections are disabled.

## Required threat-model gates before live use

Complete the checklist in `live_integration_readiness_checklist.md`. A separate implementation and explicit authorization would be required before any live event, correction, canonical generation, or repository write.