# Test-boundary safeguard proposal

**Status: proposed only.** No guard, CI rule, validator, or historical test was changed in this phase.

## Static dependency guard

Add a dedicated check for protocol-only tests that parses their Python AST and rejects repository-copy or production-data access patterns. Deny calls to `shutil.copytree` from the test package, `Path(__file__).resolve().parents[...]` used to locate the project root, references to `phase4.2/migration/records`, `phase4.2/cards`, `canonical_records.jsonl`, production registries, and subprocess calls to migration validators. Deny imports from migration/production modules outside a reviewed allowlist.

The guard should run on the protocol-test package itself and report the exact file, node, and path. It must not scan or modify production behavior. Keep the existing integration suite in a separate selection; never include it in the protocol-only command.

## Synthetic fixture and filesystem guard

Make the protocol job use a minimal checkout containing only the protocol package, schema, and synthetic fixtures. If a full repository checkout is unavoidable, run in a read-only mount and enforce a denylist for candidate data paths. The synthetic test job should have no GitHub write token and no access to a production correction command.

Validate fixture provenance with an explicit `fixture_kind: synthetic` marker and a test-only identifier prefix. Reject fixture contents containing actual record IDs, card markers, candidate paths, known production hashes, or source IDs. Use a separate synthetic hash namespace. These checks prevent accidental fixture copy-in; they do not authenticate real authorization.

## Mutation and correction boundary

Keep the authorization evaluator pure: it checks a proposed scope and returns a decision; it does not apply edits or regenerate canonical data. The protocol-only dependency graph must not include patch application, record writers, canonical generators, or validator CLIs.

A future application command must be a separate, explicitly authorized implementation phase. It must require live identity evidence, exact hash binding, a durable one-time consumption ledger, a reviewed allowed-path manifest, and a compare-and-swap push. Test jobs must not import or invoke that command. No such application command is proposed as part of this phase.

## CI command separation

Use explicit test selection such as a dedicated `owner_edit_authorization_synthetic` job rather than running the whole test directory. Add a CI assertion that the selected test list contains only the synthetic package. Archive the test selection and artifact hashes. Do not rerun the historical RC test as a guard check.

## Non-goals and compatibility

These safeguards do not alter the semantics of production consistency, semantic, migration, retrieval, or knowledge-approval validators. They isolate test execution and dependencies. The old RC-specific test remains historical evidence until a separate owner-reviewed test-maintenance change addresses it.
