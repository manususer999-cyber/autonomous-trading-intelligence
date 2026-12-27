# Owner-edit authorization protocol — proposal only

Status: design and synthetic validation only. This is not a live authorization and does not authorize RC-02 or RC-03 execution.

## Decision boundary

Use a distinct event type, `OWNER_EDIT_AUTHORIZATION`, carried in a strict, owner-authored GitHub pull-request issue comment and verified from GitHub API metadata. It authorizes only a field-exact correction plan at one repository, PR, head SHA, record version, and canonical-row output. It never changes `knowledge_state`, `approval_state`, `knowledge_layer`, or `review_history`, and it is not an `OWNER_APPROVAL`.

The comment body is an untrusted authorization payload. It does not establish who authored it. The verifier must independently fetch the repository, PR, and comment from GitHub and establish identity using the API `repository.owner.id`, `comment.user.id`, `comment.user.type`, `comment.user.login`, and `comment.author_association`. The identity comparison is against trusted policy constants for repository ID `1488325950` and current owner account ID `342210640`, as well as the repository API response. A payload field claiming an owner ID is ignored.

Use the existing GitHub issue-comment API pattern because PR #22 was authored by the repository owner and its review API currently has no submitted reviews. The event marker and meaning must remain separate from `APPROVE_KNOWLEDGE`. Do not reuse the isolated native-review approval marker `PHASE4-KNOWLEDGE-APPROVAL-V1`; it is also a knowledge-approval mechanism.

## Proposed authorization event

The PR issue comment body must contain exactly two parts, with no prose before or after:

```text
PHASE4-OWNER-EDIT-AUTHORIZATION-V1
<one strict JSON object>
```

The JSON is parsed with duplicate-key rejection and `additionalProperties: false`. The verifier derives the event ID from the GitHub comment ID, for example `github-comment:<repository-id>:<comment-id>`. The payload supplies a random `nonce`, but it does not choose its own event ID or authenticated actor.

The payload must pin:

- Protocol version and unique nonce.
- UTC issue time and expiry no later than 72 hours after the GitHub comment `created_at`.
- Repository numeric ID and exact full name.
- PR number, head commit SHA, base branch, base SHA, and open/draft status.
- Each correction ID, record ID, record path, full record SHA-256 before editing, exact field selector or JSON Pointer, exact before value, and exact after value.
- Each affected canonical row ID, its before-row digest, expected after-row digest, and the pinned generator commit/blob digest used to produce it.
- The complete allowed changed-path set.
- Explicit prohibitions: no card edits, unrelated records, source registries, other canonical rows, lifecycle-state changes, review-history changes, or `OWNER_APPROVAL` event.

A future use must also pin the output of the canonical generator before asking the owner to authorize. Placeholder hashes, broad wildcards, ranges, “best effort” edits, unspecified fields, and mutable branch names are invalid. The authorization record is not itself placed in a knowledge record's `review_history`.

## Exact proposal scope for RC-02 and RC-03

These are the reviewed, unapplied values that a future authorization payload would have to repeat verbatim. Listing them here does not authorize them.

- **RC-02 / K-P4-001**: `/scope/timeframe` changes from `Claim-specific source intervals. For K-P4-001-C04 only, d counts trading days after pattern completion before detection in the paper-specific algorithm.` to `source-defined bars; for K-P4-001-C04 only, l=35 and d=3 in the Section III example, giving a 38-trading-day window; d is the paper-specific post-completion detection delay`.
- **RC-02 / K-P4-001**: `/scope/units/1` changes from `For K-P4-001-C04 only, d is counted in trading days as defined in the paper-specific procedure.` to `For K-P4-001-C04 only, d is measured in trading days in the named paper-specific procedure.`
- **RC-03 / K-P4-003**, `/retrieval/search_fields/5/value` (field selector `search_examples`): current value: `Positive: describe CME’s bounded higher-volume activity/interest wording without turning it into participant counts or net direction. Counterexample: infer buying versus selling, opening versus closing, unique participant count, or crypto/Bybit performance from the cited source statements.` Proposed value: `Positive: describe CME’s bounded higher-volume activity/interest wording without turning it into participant counts or net direction. Hypothetical, untested counterexample: infer buying versus selling, opening versus closing, unique participant count, or crypto/Bybit performance from the cited source statements.` This proposal changes only the label prefix; it does not alter the positive example, claim meaning, or support verdict. Neither value has been changed in the candidate record.
- Only the corresponding K-P4-001 and K-P4-003 canonical rows may be regenerated. Their after-row digests and the exact generator digest are not established by this design phase. They are mandatory live-payload fields, so a live authorization cannot pass with the information in this document alone.

The K-P4-001 and K-P4-003 card files are out of scope. No other record or canonical row is allowed to change.

## Verification and execution gates

1. Fetch the repository using its numeric ID and verify the returned ID, full name, owner ID, owner type, and current owner login against trusted configuration. Stop if the repository was transferred, renamed unexpectedly, or any identity field differs.
2. Fetch PR #22 and verify its repository, number, base branch/SHA, open state, draft state, and current head SHA exactly match the payload. PR #22 must remain a draft. Do not infer protection from a 403 response.
3. Fetch the exact issue comment by API ID. Verify it is on PR #22 in this repository, its `html_url` and `issue_url` match, the author is the current owner by numeric ID and `User` type, `author_association` is `OWNER`, and the comment's `created_at` equals the payload issue time. Reject edited comments (`updated_at != created_at`), deleted comments, malformed JSON, duplicate keys, unrecognized keys, or trailing text.
4. Check expiry and the revocation/consumption ledger. Any prior use, cancellation, replacement, or conflicting authorization event for the same target invalidates the request. A replacement must use a new GitHub comment ID and nonce and must explicitly supersede the old event in the separate audit ledger.
5. Verify all current record and canonical-row hashes against the authorized before hashes. Verify the exact target field values and their before values. Recompute the preview in an isolated copy using the pinned generator. Compare every resulting file and row digest to the authorized after hashes.
6. Before writing, confirm the diff contains only the allowed record files and the canonical file. Compare all 13 lifecycle tuples and `review_history` arrays byte-for-byte before and after. Reject any added, removed, or edited `OWNER_APPROVAL` event.
7. Apply the complete change as one commit whose first parent is exactly the authorized PR head. Push only as a non-force fast-forward with a compare-and-swap expectation on that head. Abort on any head movement, API snapshot change, conflict, extra file, changed unrelated canonical row, or mismatch. Re-read and validate the resulting GitHub PR state and commit after the push.
8. Record a separate execution receipt keyed by the GitHub comment ID and resulting commit SHA. Do not insert an authorization event into knowledge `review_history`. The receipt must show exact before/after hashes, allowed paths, unchanged lifecycle fields, test result, and whether the authorization was consumed, revoked, or expired.

GitHub API reads are not an atomic transaction. Re-reading and a compare-and-swap push reduce races but do not prove a zero-race transaction. Live execution therefore remains blocked until the implementation has a durable, non-reusable consumption ledger and its storage/enforcement is verified. The current repository branch-protection/ruleset state is not fully known.

## Cancellation, expiry, replacement, and one-time use

- **Expiry:** maximum lifetime is 72 hours from the trusted GitHub `created_at`; expired authorizations fail closed.
- **Cancellation:** edit the authorization comment so it no longer matches the exact protocol marker/body, or delete it. A changed `updated_at` or missing comment invalidates the event. Also write a separate owner-verified revocation receipt when an audit trail is available.
- **Replacement:** create a new comment with a new ID and nonce. The replacement must name the prior authorization ID and the separate ledger must mark the prior event `SUPERSEDED` or `REVOKED`. Never overwrite the old audit receipt.
- **Consumption:** bind authorization ID and nonce to the authorized PR/head and expected record hashes. Mark consumed in an append-only audit ledger in the same execution transaction. Reject any authorization ID already in that ledger. A changed head, changed record hash, or changed target PR independently invalidates reuse.
- **Availability gap:** GitHub issue comments and an unprotected Git branch are not, by themselves, an append-only consumption ledger. The current branch protection/ruleset API returned 403 for administrative details. Until a durable ledger and effective write protections are confirmed, validation may demonstrate the protocol contract only; it must not claim replay-resistant live authorization.

## Non-promotion invariant

Before and after records must all retain their original `knowledge_state`, `approval_state`, and `knowledge_layer`. For the 13 records at the verified PR #22 baseline, those values are `DRAFT`, `PENDING`, and `ORGANIZED_KNOWLEDGE`. `review_history` must be unchanged, and no `OWNER_APPROVAL` event may be added. No test result, edit authorization, successful PR check, or canonical regeneration changes these states. `APPROVE_KNOWLEDGE` retains its existing knowledge-approval meaning and exact behavior.

## References at the verified PR #22 head

- [PR #22](https://github.com/manususer999-cyber/autonomous-trading-intelligence/pull/22) is open/draft at head `ebaac8ee9dd7c125ddc5ef7f8106275e34fd934a`.
- [Canonical retrieval gate](https://github.com/manususer999-cyber/autonomous-trading-intelligence/blob/ebaac8ee9dd7c125ddc5ef7f8106275e34fd934a/scripts/knowledge_core.py) uses live owner-comment verification for `APPROVE_KNOWLEDGE` and requires approved lifecycle state.
- [Retrieval CLI](https://github.com/manususer999-cyber/autonomous-trading-intelligence/blob/ebaac8ee9dd7c125ddc5ef7f8106275e34fd934a/scripts/retrieve_knowledge.py) reads an exact pinned `origin/main` corpus.
- [Native-review approval candidate](https://github.com/manususer999-cyber/autonomous-trading-intelligence/blob/ebaac8ee9dd7c125ddc5ef7f8106275e34fd934a/phase4.2/provenance/phase4.2.4-r1/approval_trust_remediation_v2/phase4_github_approval_trust.py) is isolated, pinned to PR #15, and expects an approval state. It is not this edit protocol.
- [Semantic validator](https://github.com/manususer999-cyber/autonomous-trading-intelligence/blob/ebaac8ee9dd7c125ddc5ef7f8106275e34fd934a/phase4.2/migration/validate_phase4_2_semantics.py) contains a live approval helper, but its CLI does not supply live owner/comment evidence.
- [Migration validator](https://github.com/manususer999-cyber/autonomous-trading-intelligence/blob/ebaac8ee9dd7c125ddc5ef7f8106275e34fd934a/phase4.2/migration/validate_phase4_2_migration.py) and [migration contract tests](https://github.com/manususer999-cyber/autonomous-trading-intelligence/blob/ebaac8ee9dd7c125ddc5ef7f8106275e34fd934a/tests/test_migration_contract.py) preserve DRAFT/PENDING and reject unauthorized owner-approval events.
