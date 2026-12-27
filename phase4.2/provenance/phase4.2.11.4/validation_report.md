# Phase 4.2.11.4 validation report

**Result: the synthetic protocol and disposable ledger passed the final isolated test run. Live integration remains blocked.** The source base was commit `59b764bd73e876c459f97f22e4c59683b01cc807` on the dedicated branch `phase4.2.11.4/authorization-protocol-implementation-20261227`.

## Static isolation inspection

Before each suite execution, `static_isolation_guard.py` parsed the exact test collection and Python import graph. It inspected only the two dedicated `test_*.py` files, their fixture helper, package marker, and the new verifier. It found no import of the prohibited historical test, no project-tree copy helper, no candidate-file I/O, and no validator subprocess path. The captured result is in `static_isolation_results.json`.

The selected test command was:

```sh
PYTHONPATH="$PWD/phase4.2/provenance/phase4.2.11.4" \
  python3 -m unittest discover \
  -s tests/owner_edit_authorization_synthetic \
  -p 'test_*.py' -v
```

The suite did not discover repository-wide tests. It did not execute RC-02, RC-03, or the prohibited historical test.

## Final synthetic test result

The final run completed on 2026-12-27 at 10:21:37 UTC. It ran 50 tests: 50 passed, 0 failed, and 0 errors. Individual outcomes appear in `security_test_matrix.md`; exact captured output is in `test_run_output.txt`.

Coverage includes synthetic owner and actor identity, author association, repository and PR identity, base/head revisions, record IDs and hashes, correction values, logical paths, canonical row hashes, generator evidence and output scope, expiry, revocation, nonce/event uniqueness, replay, revision binding, concurrent consumption, unavailable storage, injected partial failure, abrupt pre-commit process exit and retry, and lifecycle/approval separation.

## Initial fixture failure and correction

The first isolated attempt ran 40 tests. Nineteen failed or errored because the independently authored fixture omitted the required prohibitions from the pinned policy object. The verifier rejected the payload-policy mismatch before the intended assertions. The fixture was corrected to bind those prohibitions in the policy, payload, and ledger revision digest. The protocol suite was expanded to 39 cases, and the final combined run passed all 50 tests. The initial failures are retained here rather than presented as successful results.

## What the result establishes

The final run establishes expected behavior for the synthetic contract and local single-host SQLite transactions under the tested cases. The crash test confirms SQLite rollback when a worker process exits after an uncommitted update; the partial-failure test confirms rollback and retry after an injected exception.

It does not establish live GitHub authentication, real owner identity, production generator bytes, safe application of an edit, compare-and-swap behavior against GitHub, branch/ruleset controls, effective token permissions, multi-host ledger consistency, durable production deployment, or authorization to make any correction. The readiness checklist records these open gates.

## Reproduction sequence

Run these commands from the repository root and stop if the static guard fails:

```sh
python3 phase4.2/provenance/phase4.2.11.4/static_isolation_guard.py
PYTHONPATH="$PWD/phase4.2/provenance/phase4.2.11.4" \
  python3 -m unittest discover \
  -s tests/owner_edit_authorization_synthetic \
  -p 'test_*.py' -v
```

The static guard must be rerun after any change to the verifier, fixtures, test files, or test dependencies. Only the dedicated synthetic test directory is in scope.