# Synthetic fixture isolation specification

**Status: proposed; no new test implementation or execution is included in this phase.** The protocol-only suite must test authorization decisions, not record-correction transformations.

## Fixture origin and contents

Create each fixture from literal, independently authored test data in a dedicated `tests/owner_edit_authorization_fixtures/` package. It must not copy, import, deserialize, or derive values from repository candidate records, cards, canonical JSONL, migration fixtures, or provenance registries.

Use identifiers such as `SYNTH-REPO-01`, `SYNTH-PR-01`, `SYNTH-REC-01`, and `SYNTH-CORR-01`. Use generic values such as `before-note` and `after-note`, synthetic commit IDs, synthetic hashes, and a generic pointer such as `/metadata/note`. Do not include K-P4 identifiers, RC-02/RC-03 IDs, actual record text, actual source claims, or production hashes in fixtures.

The fixture may include GitHub-shaped repository, pull request, comment, identity, expiry, revocation, and consumed-event objects. All account IDs, comment IDs, names, timestamps, and URLs must be synthetic. Hashes must be computed from the synthetic object at fixture-build time or use unmistakable test-only digest strings; they must not equal production record or canonical hashes.

## Test boundary

The protocol evaluator should accept synthetic API snapshots and before/after synthetic object values, validate the authorization contract, and return an allow/deny result. It must not write records, create canonical rows, invoke a generator, call the consistency CLI, call the semantic validator, or construct/apply an RC patch.

The test package must not import the migration tree or the proposed correction values. Protocol tests should not contain helpers equivalent to `_copy_project`, `_load_record`, `_write_record`, or a subprocess wrapper around project validators. The prohibited test is excluded; its role is not recreated through a differently named fixture helper. [1]

## Cases to cover

- Accept one exact synthetic owner-authenticated authorization bound to one repository, PR, head, record digest, field pointer, values, and allowed paths.
- Reject missing or mismatched owner ID, user type, login, or owner association.
- Reject wrong repository, PR, base, head, comment URL, record ID, correction ID, pointer, before/after value, hash, or path.
- Reject expired, edited, revoked, already consumed, or replayed nonce/event fixtures.
- Reject changed lifecycle fields, review history, or a proposed `OWNER_APPROVAL` event.
- Reject a payload attempting to use the knowledge-approval marker or add undeclared fields.

These are contract tests only. The allowed synthetic example must be a generic one-field authorization, not either Phase 4.2.10 proposal.

## Execution environment

Run the suite from a minimal package checkout or isolated workspace containing only the evaluator, schema, and synthetic fixtures. CI should deny reads from candidate record/card/canonical paths. The job should not receive credentials capable of pushing or mutating repository state. A passing suite certifies only synthetic contract behavior.

## References

[1]: https://github.com/manususer999-cyber/autonomous-trading-intelligence/blob/ebaac8ee9dd7c125ddc5ef7f8106275e34fd934a/tests/test_phase4_2_9_validator_integrity.py "Existing test with actual project copy dependency"
