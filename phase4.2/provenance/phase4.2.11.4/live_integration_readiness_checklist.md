# Live integration readiness checklist

**Status: BLOCKED.** No live authorization was created, and the synthetic implementation must not be connected to a real repository or correction. Every item below remains a gate for a separately authorized future phase.

## GitHub identity and event retrieval

- [ ] Use a secret-managed GitHub credential with the smallest read scope needed for verification. Keep repository mutation disabled until a separate owner-approved execution phase.
- [ ] Fetch the authenticated user independently and verify numeric user ID, account type, and login against a trusted owner identity anchor.
- [ ] Fetch the repository independently. Verify numeric repository ID, exact full name, owner numeric ID, owner type, and current owner login. Stop on transfer, rename, or mismatch.
- [ ] Fetch the PR from the verified repository. Check numeric PR number, repository ID, open/draft status, base ref and SHA, head ref and SHA, and current head again immediately before any future write.
- [ ] Fetch the exact issue comment by API ID. Check repository/PR linkage, URL, user numeric ID, user type, login, owner association, exact body, `created_at`, `updated_at`, and deletion status.
- [ ] Retrieve review and issue-comment events needed to detect conflicting, superseding, edited, deleted, or revoked authorization events. Do not infer approval from comment text alone.
- [ ] Pin and independently verify the real correction record and canonical-row before hashes, exact field values, pinned generator commit/blob digest, and expected after hashes. Do not let the verifier apply or broaden the correction.

## Branch protections and permissions

- [ ] Obtain authoritative visibility into classic branch protection and all repository/organization rulesets that affect the target branch.
- [ ] Verify effective push permissions for the exact credential and target branch. The token's reported `admin` or `push` permission alone does not establish that all effective rules permit or block a specific write.
- [ ] Treat a GitHub API 403 for protection/ruleset detail as unresolved visibility. It does not prove that protections are disabled.
- [ ] Require a non-force fast-forward compare-and-swap push against the exact authorized head. Stop if the head, base, comment, identity, or file hashes change.

## Production consumption ledger

- [ ] Select an owner-approved shared ledger service with ACID transactions or equivalent linearizable compare-and-set semantics.
- [ ] Enforce unique event IDs and nonces, revision binding, one-way status transitions, expiry, revocation, and idempotent retry keys in the same transaction as consumption.
- [ ] Use synchronous durable commits or an explicitly documented durability level. Test failover, backup restore, split-brain prevention, corruption detection, and recovery.
- [ ] Store append-only audit receipts outside the authority of the worker credential. Use restricted write-only append, immutable retention, or cryptographic chaining with independently held verification keys.
- [ ] Define reconciliation for an interrupted push after ledger consumption and a push that succeeds before a receipt is written. Fail closed until the exact result is reconciled.
- [ ] Protect the ledger with service authentication, encryption at rest/in transit, monitored access, retention policy, alerting, and incident-response owners.

## Revocation, approval separation and execution gate

- [ ] Define how comment edits/deletes, expiry, owner-account changes, replacement events, and conflicting authorization events revoke or supersede a request.
- [ ] Ensure revocation and consumption race through the same atomic state machine; only one transition can win.
- [ ] Keep `OWNER_EDIT_AUTHORIZATION` separate from `APPROVE_KNOWLEDGE`. This verifier cannot set knowledge state, approval state, knowledge layer, or review-history events.
- [ ] Review a separate, minimal patch planner/writer only if explicitly authorized. It must recheck all before hashes, enforce an exact file allowlist, keep all lifecycle tuples unchanged, and compare-and-swap the PR head.
- [ ] Require independent code review, staging tests with disposable repositories, security review of the ledger/provider, and a rollback and incident plan.
- [ ] Request explicit owner authorization for each exact future correction. This package is not an authorization event.

## Current unresolved facts

The current phase performed no live GitHub authorization or mutation. Earlier repository inspection reported `main.protected=false`, while protection/ruleset detail requests returned 403 because of visibility limits. Effective rules remain unresolved. The local SQLite backend and synthetic tests do not close that gap.