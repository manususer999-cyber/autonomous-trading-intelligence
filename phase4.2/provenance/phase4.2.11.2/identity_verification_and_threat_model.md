# Identity verification and threat model

## Trust anchors

At the 2026-12-27 check, GitHub repository metadata identified `manususer999-cyber` as a `User` account with numeric ID `342210640`. The repository numeric ID was `1488325950`. The authenticated `/user` result matched the repository owner login and numeric ID. These are live GitHub API observations, not values inferred from a payload, commit, review-history string, or local Git author.

The verifier should keep the expected repository ID and current owner ID in reviewed policy configuration. At authorization time, it must fetch repository metadata and compare the API-reported repository ID, full name, owner ID, owner type, and current owner login to that configuration. It must then fetch the target pull request and comment. The actual comment author is established from `comment.user.id` and `comment.user.type`. Require `comment.author_association == OWNER` and require the comment's user login to match the live repository owner login as additional consistency checks. The numeric GitHub ID is the primary actor identity; a claimed actor string in the payload is ignored and not accepted by the schema.

The expected full name, pull number, base ref/SHA, head SHA, record paths, record hashes, field paths, values, and canonical row hashes all come from reviewed policy and live repository state. The payload must match them exactly. No event is accepted solely because its JSON is well-formed.

## Threats and required controls

| Threat | Required control | Synthetic check |
|---|---|---|
| A comment claims an owner login or owner ID | Ignore actor claims; verify the comment `user.id` and `type` against the live repository owner response | Unknown ID, wrong ID, and owner-like text are rejected |
| A non-owner has `author_association=OWNER` or the body says “owner” | Require both matching API user ID/type and owner association; do not treat association alone as authentication | Owner association with wrong user ID is rejected |
| Payload targets another repository, PR, base, head, record, correction, or field | Compare every payload field with the pinned policy and current API/tree hashes | Wrong repository, PR, base/head, ID, path, value and hash cases are rejected |
| An edit payload is replayed | Derive event ID from repository ID plus GitHub comment ID; consume it once; bind to PR head and before hashes; require a durable used-ID/nonce ledger | Used event, used nonce, changed head and changed record hash are rejected |
| Authorization is expired or canceled | Limit expiry to 72 hours; require an unedited comment; fail if deleted/edited; check revocation and replacement ledger | Expiry boundary, edited comment and revocation cases are rejected |
| Duplicate JSON keys hide an alternate value | Use a strict duplicate-key rejecting parser; reject unknown keys and trailing data | Duplicate-key and unknown-field cases are rejected |
| An edit attempts to approve or promote knowledge | Permit only listed field-level replacements; compare state, layer and review-history fields before/after; explicitly reject `OWNER_APPROVAL` | Promotion and approval-event attempts are rejected |
| A canonical rebuild changes unrelated rows or files | Bind generator digest and expected target-row digests; compare changed paths and all row hashes | Extra files and extra/mismatched canonical effects are rejected |
| Head or authorization changes during API reads | Read twice immediately before execution, compare exact snapshots, and use a non-force compare-and-swap push; abort on any movement | Reference tests reject mismatched snapshots but do not emulate concurrent GitHub transactions |
| Repository owner account is compromised or repository ownership changes | Pin numeric account/repository IDs, fail on transfer, require independent recovery and credential controls | Not tested; this is outside payload validation |
| GitHub API or transport is unavailable or inconsistent | Fail closed; do not use cached or user-supplied identity data | Live API outage is not simulated |

## What GitHub identity proves

The API proves which GitHub account authored the comment under GitHub's account model. It does not prove the account holder's device was uncompromised, that the person understood a malformed request, or that the GitHub API reads formed an atomic snapshot. Account compromise, GitHub compromise, and administrator override are outside the synthetic test model.

The PR review endpoint is not selected as the authorization channel for this case. PR #22 is authored by the repository owner, and the current PR has no submitted reviews. The distinct comment channel matches the existing runtime's GitHub identity pattern while retaining a different marker, payload type, and event meaning. It still must not be confused with knowledge approval.

## Branch-policy limits

The GitHub branch API reported `main.protected=false` at the check. The branch-protection/rulesets detail endpoints returned 403 for this private repository, so effective ruleset enforcement could not be established. A 403 is not evidence that rules are absent. No replay-resistant live use should proceed until the owner verifies effective repository rules and approves a durable consumption-ledger design.

## Limits of the synthetic validator

The reference validator accepts synthetic GitHub-shaped dictionaries. It makes no HTTP request and authenticates no live person. The positive test proves that the proposed decision logic accepts a self-consistent synthetic owner fixture. It does not prove that GitHub accepted a real comment, that the account holder wrote it, that current API permissions are sufficient, or that future code will be deployed. No real authorization event was created.
