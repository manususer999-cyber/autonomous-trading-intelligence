# autonomous-trading-intelligence
Semi-autonomous, evidence-first trading intelligence: versioned knowledge, research, validation, and PR-reviewed changes.

## Phase 3: canonical knowledge and retrieval

The Phase 3 proposal defines the knowledge lifecycle and a fail-closed retrieval path. `main` at a pinned commit is the only source of operational knowledge. A branch, pull request, local file, passing test, or author recommendation does not confer approval.

Read `00_GOVERNANCE/knowledge_lifecycle.md`, `01_KNOWLEDGE/knowledge_record_schema.md`, and `11_LEARNING_SYSTEM/retrieval_protocol.md`. The canonical index and decision log are under `01_KNOWLEDGE/`; both contain headers only until the owner approves and merges records.

Validate proposed records with:

```bash
python3 scripts/validate_knowledge.py
python3 -m unittest discover -s tests
```

Run retrieval from the pinned `origin/main` index with:

```bash
python3 scripts/retrieve_knowledge.py \
  --main-commit "$(git rev-parse origin/main)" \
  --packets tests/fixtures/unlabeled_packets.json \
  --output retrieval_receipts.json
```

The current retrieval matcher is exact-tag and scope based. It is intentionally fail-closed and does not claim semantic completeness. A zero-record `main` yields no operational knowledge; precision and recall are not calculable when the gold denominator is zero.

Before retrieving an approved operational record, the runner checks that its source snapshot and record are present at the pinned `main` commit, verifies the source SHA-256 and line range, and requires approval metadata. Human reviewer identity and the GitHub decision still require manual review.
