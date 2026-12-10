# Phase 4 candidate retrieval boundary

This file proposes a boundary for the Phase 4 draft corpus. It does not change the authority of `main` and it does not revise the existing retrieval policy by itself.

## Two retrieval modes

**Operational retrieval** reads only records present on a pinned `main` commit with both `verification_status=APPROVED` and `knowledge_layer=OPERATIONAL_KNOWLEDGE`. It must record that commit SHA and each returned ID. A PR branch, local checkout, draft file, or candidate index cannot supply operational knowledge.

**Diagnostic retrieval** may inspect this branch's `DRAFT` records to test candidate matching and refusal behavior. Every result must be labeled “diagnostic on unapproved corpus.” It cannot be cited as a rule for a portfolio or market decision. It cannot establish precision/recall against `main` when `main` contains zero knowledge records.

## Gate conditions

1. Read status, layer, source IDs and record path before returning any result.
2. If no approved operational record exists, return `no_approved_knowledge` for operational retrieval; do not silently substitute a draft.
3. If a candidate matches but its source, market scope, unit, timestamp, or required observations are missing, return `insufficient_data` or `out_of_scope` and state the missing field.
4. Keep excluded records in the diagnostic log with their exclusion reason. Do not claim an excluded draft was an applicable operational rule.
5. Do not set `APPROVED` on a branch. Approval requires owner review and the record's presence on `main`.

## Relationship to PR #2 and PR #7

PR #2 supplies the proposed project tree and `knowledge_index.csv` schema used by this branch. Its retrieval text permits relevant candidate material to appear with a visible status, so it needs a separate operational gate. PR #7 supplies a stricter `APPROVED` plus operational-layer filter, but its index schema and state vocabulary are incompatible with PR #2 as currently written. This proposal adopts neither duplicate index nor unmodified PR #7 code. Before either base is merged, the owner should choose one unified schema and make the operational filter enforceable in one retrieval path.

## Current Phase 4 result

This branch contains only draft records. The diagnostic harness can test matching and gating on synthetic unlabeled packets. The run against pinned `main` returned no knowledge records; it therefore cannot report retrieval precision or recall. That result is evidence that the approved corpus is absent, not that a retrieval model succeeded.
