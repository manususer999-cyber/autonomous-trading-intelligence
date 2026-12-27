# Synthetic security test matrix

Final run: 50 tests passed, 0 failed, 0 errors. Every test used a fresh literal synthetic fixture and a disposable `owner-edit-synthetic-*` SQLite directory. Test names below match the unittest output. These are contract and ledger tests, not live identity, migration, retrieval, or trading-performance tests.

## Protocol, scope and lifecycle tests

| ID | Test | What it rejects or proves | Result |
|---|---|---|---|
| P01 | `test_01_exact_synthetic_authorization_is_consumed_once` | Exact synthetic authorization is accepted once; status and audit are recorded. | PASS |
| P02 | `test_02_invalid_numeric_owner_identity_is_rejected` | Numeric repository-owner mismatch. | PASS |
| P03 | `test_03_forged_owner_association_is_rejected` | Non-owner author association. | PASS |
| P04 | `test_04_comment_login_and_numeric_id_mismatch_is_rejected` | Comment author login/ID mismatch. | PASS |
| P05 | `test_05_authenticated_actor_must_match_owner_id_and_login` | Authenticated actor mismatch. | PASS |
| P06 | `test_06_wrong_repository_identity_is_rejected` | Repository numeric ID mismatch. | PASS |
| P07 | `test_07_wrong_pull_request_number_is_rejected` | Wrong PR number or non-open/non-draft PR state. | PASS |
| P08 | `test_08_changed_base_revision_is_rejected` | Base SHA mismatch. | PASS |
| P09 | `test_09_changed_pull_request_head_is_rejected_before_consumption` | Head SHA mismatch leaves the ledger active. | PASS |
| P10 | `test_10_changed_record_before_hash_is_rejected` | Record before-hash mismatch. | PASS |
| P11 | `test_11_changed_correction_value_is_rejected` | Exact before/after correction-value mismatch. | PASS |
| P12 | `test_12_candidate_record_path_is_rejected_without_access` | Non-synthetic candidate path is denied as an input string; no file is opened. | PASS |
| P13 | `test_13_production_canonical_filename_is_rejected` | Production canonical filename is denied as an input string; no file is opened. | PASS |
| P14 | `test_14_unauthorized_changed_path_set_is_rejected` | Undeclared changed path. | PASS |
| P15 | `test_15_generator_is_identity_pinned_not_a_changed_file` | Generator is pinned but is not incorrectly required to be a changed file. | PASS |
| P16 | `test_16_expired_authorization_is_rejected_and_marked_expired` | Expired authorization transitions to `EXPIRED` and is rejected. | PASS |
| P17 | `test_17_edited_comment_is_rejected` | Edited comment (`updated_at != created_at`). | PASS |
| P18 | `test_18_duplicate_json_keys_are_rejected` | Duplicate JSON member. | PASS |
| P19 | `test_19_approval_marker_or_extra_payload_field_is_rejected` | Unknown payload property carrying a synthetic promotion attempt. | PASS |
| P20 | `test_20_knowledge_state_promotion_is_rejected` | Knowledge-state mutation. | PASS |
| P21 | `test_21_approval_state_promotion_is_rejected` | Approval-state mutation. | PASS |
| P22 | `test_22_knowledge_layer_change_is_rejected` | Knowledge-layer mutation. | PASS |
| P23 | `test_23_review_history_mutation_is_rejected` | Review-history mutation. | PASS |
| P24 | `test_24_owner_approval_event_is_rejected` | Explicit `OWNER_APPROVAL` event. | PASS |
| P25 | `test_25_canonical_row_lifecycle_change_is_rejected` | Canonical-row lifecycle mutation. | PASS |
| P26 | `test_26_revision_reuse_on_another_head_is_rejected` | Consumed authorization cannot be reused; a different head also fails. | PASS |
| P27 | `test_27_malformed_policy_structure_fails_closed` | Malformed correction structure. | PASS |
| P28 | `test_28_path_traversal_is_rejected` | Traversal path. | PASS |
| P29 | `test_29_owner_approval_prohibition_is_exact` | Missing mandatory non-promotion prohibition. | PASS |
| P30 | `test_30_payload_correction_id_must_match_the_pinned_id` | Changed correction identifier in payload. | PASS |
| P31 | `test_31_record_object_identity_must_match_record_map_key` | Record body ID mismatch, even with a recomputed fixture hash. | PASS |
| P32 | `test_32_canonical_before_row_hash_is_enforced` | Canonical before-row hash mismatch. | PASS |
| P33 | `test_33_generator_evidence_must_match_pinned_generator_digest` | Independent synthetic generator evidence mismatch. | PASS |
| P34 | `test_34_canonical_output_must_be_in_the_exact_changed_path_set` | Canonical output outside authorized changed paths. | PASS |
| P35 | `test_35_comment_url_must_match_the_expected_synthetic_comment` | Comment URL mismatch. | PASS |
| P36 | `test_36_authenticated_actor_type_must_be_user` | Authenticated actor type mismatch. | PASS |
| P37 | `test_37_nonstandard_json_numeric_constant_is_rejected` | Non-standard `NaN` JSON constant. | PASS |
| P38 | `test_38_expiry_beyond_policy_window_is_rejected` | Expiry beyond configured lifetime. | PASS |
| P39 | `test_39_malformed_pull_request_base_repository_fails_closed` | Malformed nested PR base-repository object. | PASS |

## Transaction ledger tests

| ID | Test | What it rejects or proves | Result |
|---|---|---|---|
| L01 | `test_01_event_id_is_unique` | Duplicate authorization event ID. | PASS |
| L02 | `test_02_nonce_is_unique_across_event_ids` | Reused nonce under another event ID. | PASS |
| L03 | `test_03_revocation_is_transactional_and_audited` | Revoked event cannot be consumed; revocation is audited. | PASS |
| L04 | `test_04_repeated_consume_rejects_replay` | Second use of a consumed event is rejected. | PASS |
| L05 | `test_05_revision_binding_mismatch_fails_closed` | Wrong revision binding leaves the authorization active. | PASS |
| L06 | `test_06_two_concurrent_consumers_have_exactly_one_winner` | Exactly one of two simultaneous consumers succeeds. | PASS |
| L07 | `test_07_partial_transaction_failure_rolls_back_and_retries_safely` | Injected failure after status update rolls back status and audit; retry succeeds once. | PASS |
| L08 | `test_08_unavailable_ledger_storage_fails_closed` | Unreadable/unavailable local storage fails closed. | PASS |
| L09 | `test_09_unmarked_storage_root_is_rejected` | Non-synthetic temporary root is denied. | PASS |
| L10 | `test_10_storage_outside_exact_disposable_root_is_rejected` | Alternate database path outside the exact disposable filename is denied. | PASS |
| L11 | `test_11_process_crash_before_commit_rolls_back_and_retry_consumes_once` | Child process exits after an uncommitted update; SQLite rolls it back and retry consumes once. | PASS |

## Interpretation

The matrix verifies this implementation against its synthetic contract. It does not prove GitHub API authenticity, production ledger durability, branch-protection effectiveness, safe patch application, or correctness of any real correction. The first test attempt had 19 failures/errors because the fixture omitted prohibitions from the pinned policy. That fixture defect was corrected; the final run used the expanded 50-test suite and passed.