# Approval Policy

## Approved baseline
`main` is the sole approved knowledge baseline. The bootstrap branch is a proposal and remains unapproved until the owner reviews and merges its PR.

## Change classes
- **Routine editorial:** typo, formatting, navigation. Still use a PR; describe the change.
- **Substantive knowledge:** new rule, changed thresholds, altered interpretation, new data source, or changed test protocol. Requires evidence, rationale, version impact, counterarguments, and explicit owner approval.
- **Sensitive/high-impact:** changes to portfolio records, account workflows, automation, credentials, or execution-related settings are excluded from normal knowledge PRs and require a separate explicit request and scope.

## Required PR contents
1. Purpose and change class.
2. Files changed and expected effect.
3. Source citations and provenance.
4. New/removed/changed claims, with conflicts and limitations.
5. Validation status, test data cutoff, and result.
6. Whether any approved knowledge is superseded; retain the old record and link it.
7. Explicit statement that no trading order or credential action was performed.

## No silent approval
A branch, successful test, or author recommendation is not approval. Do not merge automatically. If GitHub cannot enforce independent approval for a single-owner account, the PR workflow is still mandatory by policy; document the platform limitation rather than claiming enforcement.
