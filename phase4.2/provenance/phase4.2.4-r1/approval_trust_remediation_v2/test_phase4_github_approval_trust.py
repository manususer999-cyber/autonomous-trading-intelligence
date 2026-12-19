from __future__ import annotations

import base64
from contextlib import redirect_stdout
import hashlib
from io import StringIO
import json
import os
import subprocess
import unittest
from unittest.mock import patch

from phase4_github_approval_trust import (
    APPROVAL_MARKER,
    ApprovalPolicy,
    ApprovalSnapshot,
    ApprovalDecision,
    GitHubCLIAPI,
    ApprovalTrustError,
    check_record_approval,
    evaluate_snapshot,
    fetch_snapshot,
    main,
)

REPOSITORY = "manususer999-cyber/autonomous-trading-intelligence"
OWNER_ID = 342210640  # Read-only GitHub API lookup during Batch 05; TEST_FIXTURE identity in synthetic tests.
PULL_NUMBER = 15
RECORD_ID = "K-P4-004"
RECORD_PATH = f"phase4.2/migration/records/{RECORD_ID}.json"
HEAD_SHA = "a" * 40
OLD_SHA = "c" * 40


def record_bytes(record_id: str = RECORD_ID) -> bytes:
    return json.dumps({
        "knowledge_id": record_id,
        "knowledge_state": "DRAFT",
        "approval_state": "PENDING",
        "knowledge_layer": "ORGANIZED_KNOWLEDGE",
        "TEST_FIXTURE": True,
    }, sort_keys=True, separators=(",", ":")).encode("utf-8")


def digest(raw: bytes | None = None) -> str:
    return hashlib.sha256(record_bytes() if raw is None else raw).hexdigest()


def review_body(record_id: str = RECORD_ID, content_sha: str | None = None) -> str:
    return "\n".join((
        APPROVAL_MARKER,
        f"record_id={record_id}",
        f"content_sha256={digest() if content_sha is None else content_sha}",
    ))


def review(
    review_id: int = 101,
    *,
    state: str = "APPROVED",
    at: str = "2026-12-19T10:00:00Z",
    commit: str = HEAD_SHA,
    actor_id: int = OWNER_ID,
    author_association: str = "OWNER",
    body: str | None = None,
) -> dict:
    return {
        "id": review_id,
        "state": state,
        "submitted_at": at,
        "commit_id": commit,
        "user": {"id": actor_id, "login": "TEST_FIXTURE_OWNER", "type": "User"},
        "author_association": author_association,
        "body": review_body() if body is None else body,
    }


def dismissal(review_id: int = 101, *, event_id: int = 701,
              at: str = "2026-12-19T10:05:00Z", state: str = "approved") -> dict:
    return {
        "id": event_id,
        "event": "review_dismissed",
        "created_at": at,
        "dismissed_review": {"review_id": str(review_id), "state": state,
                              "dismissal_message": "TEST_FIXTURE only"},
        "TEST_FIXTURE": True,
    }


def snapshot(
    *,
    reviews: list[dict] | None = None,
    timeline: list[dict] | None = None,
    raw: bytes | None = None,
    owner_id: int = OWNER_ID,
    owner_type: str = "User",
    repo_name: str = REPOSITORY,
    base_repo: str = REPOSITORY,
    head_repo: str = REPOSITORY,
    pull_number: int = PULL_NUMBER,
    head_sha: str = HEAD_SHA,
    pull_state: str = "open",
    pull_draft: bool = True,
) -> ApprovalSnapshot:
    return ApprovalSnapshot(
        repository={"full_name": repo_name, "owner": {"id": owner_id, "type": owner_type}},
        pull_request={
            "number": pull_number,
            "state": pull_state,
            "draft": pull_draft,
            "base": {"repo": {"full_name": base_repo}},
            "head": {"repo": {"full_name": head_repo}, "sha": head_sha},
        },
        record_bytes=record_bytes() if raw is None else raw,
        reviews=[] if reviews is None else reviews,
        timeline_events=[] if timeline is None else timeline,
    )


def policy() -> ApprovalPolicy:
    return ApprovalPolicy(REPOSITORY, PULL_NUMBER, OWNER_ID)


class FakeAPI:
    def __init__(self, objects: dict[str, dict], pages: dict[str, list[dict]]):
        self.objects = objects
        self.pages = pages
        self.calls: list[tuple[str, str]] = []

    def get_object(self, endpoint: str) -> dict:
        self.calls.append(("object", endpoint))
        if endpoint not in self.objects:
            raise AssertionError(f"unexpected endpoint {endpoint}")
        return self.objects[endpoint]

    def get_all(self, endpoint: str) -> list[dict]:
        self.calls.append(("all", endpoint))
        if endpoint not in self.pages:
            raise AssertionError(f"unexpected endpoint {endpoint}")
        return self.pages[endpoint]


class ChangingAPI(FakeAPI):
    def __init__(self, objects: dict[str, dict], pages: dict[str, list[dict]], *, change: str):
        super().__init__(objects, pages)
        self.change = change
        self.pull_reads = 0
        self.review_reads = 0

    def get_object(self, endpoint: str) -> dict:
        value = super().get_object(endpoint)
        if endpoint.endswith(f"/pulls/{PULL_NUMBER}"):
            self.pull_reads += 1
            if self.change == "head" and self.pull_reads == 2:
                return {**value, "head": {**value.get("head", {}), "sha": OLD_SHA}}
        return value

    def get_all(self, endpoint: str) -> list[dict]:
        value = super().get_all(endpoint)
        if endpoint.endswith("/reviews?per_page=100"):
            self.review_reads += 1
            if self.change == "reviews" and self.review_reads == 2:
                return [*value, review(review_id=202, at="2026-12-19T10:01:00Z")]
        return value


class GitHubOwnerApprovalTests(unittest.TestCase):
    def test_exact_owner_approval_binds_record_hash_and_current_head(self):
        result = evaluate_snapshot(snapshot(reviews=[review()]), policy(), RECORD_ID, RECORD_PATH)
        self.assertTrue(result.approval_evidence_active, result.reasons)
        self.assertEqual(result.record_id, RECORD_ID)
        self.assertEqual(result.content_sha256, digest())
        self.assertEqual(result.commit_sha, HEAD_SHA)
        self.assertEqual(result.latest_event_id, "101")
        # Approval evidence alone is not operational lifecycle acceptance.
        self.assertFalse(result.candidate_record_lifecycle_ready)
        self.assertFalse(result.candidate_approval_evidence_complete)
        self.assertIn("candidate_record_lifecycle_not_ready", result.reasons)
        serialized = result.to_dict()
        self.assertTrue(serialized["approval_evidence_active"])
        self.assertFalse(serialized["candidate_approval_evidence_complete"])
        self.assertNotIn("approval_active", serialized)

    def test_missing_reviews_fails_closed(self):
        result = evaluate_snapshot(snapshot(), policy(), RECORD_ID, RECORD_PATH)
        self.assertFalse(result.approval_evidence_active)
        self.assertIn("no_matching_owner_approval_for_record_hash_and_head_commit", result.reasons)

    def test_approval_requires_exact_configured_repository_owner_id(self):
        result = evaluate_snapshot(snapshot(reviews=[review()], owner_id=OWNER_ID + 1),
                                   policy(), RECORD_ID, RECORD_PATH)
        self.assertFalse(result.approval_evidence_active)
        self.assertIn("repository_owner_id_mismatch", result.reasons)

    def test_approval_requires_owner_association_and_matching_user_id(self):
        cases = [
            review(actor_id=OWNER_ID + 1),
            review(author_association="COLLABORATOR"),
            review(actor_id=OWNER_ID, author_association="MEMBER"),
        ]
        for candidate in cases:
            with self.subTest(actor=candidate["user"]["id"], association=candidate["author_association"]):
                result = evaluate_snapshot(snapshot(reviews=[candidate]), policy(), RECORD_ID, RECORD_PATH)
                self.assertFalse(result.approval_evidence_active)

    def test_repository_and_pr_identity_are_pinned(self):
        cases = [
            snapshot(reviews=[review()], repo_name="fork/other"),
            snapshot(reviews=[review()], pull_number=14),
            snapshot(reviews=[review()], base_repo="fork/other"),
            snapshot(reviews=[review()], head_repo="fork/other"),
            snapshot(reviews=[review()], owner_type="Organization"),
        ]
        expected_reasons = [
            "repository_identity_mismatch",
            "pull_request_number_mismatch",
            "pull_request_base_repository_mismatch",
            "pull_request_head_repository_mismatch",
            "unsupported_repository_owner_type",
        ]
        for candidate, reason in zip(cases, expected_reasons):
            with self.subTest(reason=reason):
                result = evaluate_snapshot(candidate, policy(), RECORD_ID, RECORD_PATH)
                self.assertFalse(result.approval_evidence_active)
                self.assertIn(reason, result.reasons)

    def test_closed_pull_request_is_not_authorization_but_open_draft_is_allowed(self):
        closed = evaluate_snapshot(snapshot(reviews=[review()], pull_state="closed"),
                                   policy(), RECORD_ID, RECORD_PATH)
        self.assertFalse(closed.approval_evidence_active)
        self.assertIn("pull_request_not_open", closed.reasons)
        draft = evaluate_snapshot(snapshot(reviews=[review()], pull_draft=True),
                                  policy(), RECORD_ID, RECORD_PATH)
        self.assertTrue(draft.approval_evidence_active, draft.reasons)

    def test_plain_approval_without_structured_record_marker_is_not_enough(self):
        result = evaluate_snapshot(snapshot(reviews=[review(body="Approved" )]),
                                   policy(), RECORD_ID, RECORD_PATH)
        self.assertFalse(result.approval_evidence_active)

    def test_wrong_record_id_or_content_hash_is_not_authorization(self):
        candidates = [
            review(body=review_body(record_id="K-P4-999")),
            review(body=review_body(content_sha="f" * 64)),
        ]
        for candidate in candidates:
            with self.subTest(body=candidate["body"]):
                result = evaluate_snapshot(snapshot(reviews=[candidate]), policy(), RECORD_ID, RECORD_PATH)
                self.assertFalse(result.approval_evidence_active)

    def test_changed_record_bytes_invalidate_prior_hash(self):
        changed = record_bytes().replace(b"DRAFT", b"CONFLICTED")
        result = evaluate_snapshot(snapshot(reviews=[review()], raw=changed), policy(), RECORD_ID, RECORD_PATH)
        self.assertFalse(result.approval_evidence_active)
        self.assertIn("owner_approval_content_hash_mismatch", result.reasons)

    def test_record_identity_and_path_are_checked(self):
        mismatch = evaluate_snapshot(snapshot(raw=record_bytes("K-P4-999")), policy(), RECORD_ID, RECORD_PATH)
        self.assertFalse(mismatch.approval_evidence_active)
        self.assertIn("record_identity_mismatch", mismatch.reasons)
        traversal = evaluate_snapshot(snapshot(reviews=[review()]), policy(), RECORD_ID,
                                      "phase4.2/migration/records/../K-P4-004.json")
        self.assertFalse(traversal.approval_evidence_active)
        self.assertIn("record_path_outside_canonical_records", traversal.reasons)

    def test_stale_review_commit_does_not_authorize_current_head(self):
        result = evaluate_snapshot(snapshot(reviews=[review(commit=OLD_SHA)]), policy(), RECORD_ID, RECORD_PATH)
        self.assertFalse(result.approval_evidence_active)

    def test_changes_requested_after_approval_revokes_it(self):
        reviews = [
            review(review_id=101, at="2026-12-19T10:00:00Z"),
            review(review_id=102, state="CHANGES_REQUESTED", at="2026-12-19T10:03:00Z",
                   body="TEST_FIXTURE general change request"),
        ]
        result = evaluate_snapshot(snapshot(reviews=reviews), policy(), RECORD_ID, RECORD_PATH)
        self.assertFalse(result.approval_evidence_active)
        self.assertIn("latest_trusted_event_revokes_approval", result.reasons)

    def test_later_matching_owner_approval_restores_after_change_request(self):
        reviews = [
            review(review_id=101, at="2026-12-19T10:00:00Z"),
            review(review_id=102, state="CHANGES_REQUESTED", at="2026-12-19T10:03:00Z",
                   body="TEST_FIXTURE general change request"),
            review(review_id=103, at="2026-12-19T10:06:00Z"),
        ]
        result = evaluate_snapshot(snapshot(reviews=reviews), policy(), RECORD_ID, RECORD_PATH)
        self.assertTrue(result.approval_evidence_active, result.reasons)
        self.assertEqual(result.latest_event_id, "103")

    def test_dismissal_event_time_revokes_matching_approval(self):
        dismissed_review = review(state="DISMISSED")
        result = evaluate_snapshot(snapshot(reviews=[dismissed_review], timeline=[dismissal()]),
                                   policy(), RECORD_ID, RECORD_PATH)
        self.assertFalse(result.approval_evidence_active)
        self.assertIn("latest_trusted_event_revokes_approval", result.reasons)
        dismissal_event = next(event for event in result.effective_events if event.event_id == "dismissal:701")
        self.assertIsNone(dismissal_event.actor_id)
        self.assertEqual(dismissal_event.source, "review_dismissed_timeline_actor_unverified")

    def test_malformed_matching_dismissal_fails_closed_instead_of_ignoring_it(self):
        malformed = {**dismissal(), "dismissed_review": {"state": "approved"}}
        result = evaluate_snapshot(snapshot(reviews=[review()], timeline=[malformed]),
                                   policy(), RECORD_ID, RECORD_PATH)
        self.assertFalse(result.approval_evidence_active)
        self.assertIn("review_dismissal_review_id_invalid", result.reasons)

    def test_missing_dismissal_payload_fails_closed(self):
        malformed = {"id": 702, "event": "review_dismissed", "created_at": "2026-12-19T10:05:00Z"}
        result = evaluate_snapshot(snapshot(reviews=[review()], timeline=[malformed]),
                                   policy(), RECORD_ID, RECORD_PATH)
        self.assertFalse(result.approval_evidence_active)
        self.assertIn("review_dismissal_payload_missing_or_invalid", result.reasons)

    def test_missing_timeline_discriminator_fails_closed(self):
        malformed = {key: value for key, value in dismissal().items() if key != "event"}
        result = evaluate_snapshot(snapshot(reviews=[review()], timeline=[malformed]),
                                   policy(), RECORD_ID, RECORD_PATH)
        self.assertFalse(result.approval_evidence_active)
        self.assertIn("timeline_event_type_missing_or_invalid", result.reasons)

    def test_blank_or_whitespace_timeline_discriminator_fails_closed(self):
        for event_type in ("", "   ", " review_dismissed "):
            malformed = {**dismissal(), "event": event_type}
            with self.subTest(event_type=repr(event_type)):
                result = evaluate_snapshot(snapshot(reviews=[review()], timeline=[malformed]),
                                           policy(), RECORD_ID, RECORD_PATH)
                self.assertFalse(result.approval_evidence_active)
                self.assertIn("timeline_event_type_missing_or_invalid", result.reasons)

    def test_non_dismissal_timeline_type_with_dismissal_payload_fails_closed(self):
        malformed = {**dismissal(), "event": "commented"}
        result = evaluate_snapshot(snapshot(reviews=[review()], timeline=[malformed]),
                                   policy(), RECORD_ID, RECORD_PATH)
        self.assertFalse(result.approval_evidence_active)
        self.assertIn("timeline_event_type_payload_mismatch", result.reasons)

    def test_later_reapproval_after_dismissal_is_effective(self):
        reviews = [
            review(review_id=101, state="DISMISSED", at="2026-12-19T10:00:00Z"),
            review(review_id=103, at="2026-12-19T10:06:00Z"),
        ]
        result = evaluate_snapshot(snapshot(reviews=reviews,
                                            timeline=[dismissal(review_id=101, at="2026-12-19T10:04:00Z")]),
                                   policy(), RECORD_ID, RECORD_PATH)
        self.assertTrue(result.approval_evidence_active, result.reasons)
        self.assertEqual(result.latest_event_id, "103")

    def test_unrelated_or_nonapproval_dismissal_does_not_create_approval(self):
        result = evaluate_snapshot(snapshot(reviews=[review()],
                                            timeline=[dismissal(review_id=999)]),
                                   policy(), RECORD_ID, RECORD_PATH)
        self.assertTrue(result.approval_evidence_active, result.reasons)
        wrong_state = evaluate_snapshot(snapshot(reviews=[review(state="DISMISSED")],
                                                 timeline=[dismissal(state="changes_requested")]),
                                        policy(), RECORD_ID, RECORD_PATH)
        self.assertFalse(wrong_state.approval_evidence_active)

    def test_same_timestamp_approval_and_revocation_fails_closed(self):
        reviews = [
            review(review_id=101, at="2026-12-19T10:00:00Z"),
            review(review_id=102, state="CHANGES_REQUESTED", at="2026-12-19T10:00:00Z"),
        ]
        result = evaluate_snapshot(snapshot(reviews=reviews), policy(), RECORD_ID, RECORD_PATH)
        self.assertFalse(result.approval_evidence_active)
        self.assertIn("ambiguous_same_timestamp_approval_and_revocation", result.reasons)

    def test_malformed_timestamp_on_trusted_owner_review_fails_closed(self):
        candidate = review(at="not-a-timestamp")
        result = evaluate_snapshot(snapshot(reviews=[candidate]), policy(), RECORD_ID, RECORD_PATH)
        self.assertFalse(result.approval_evidence_active)
        self.assertIn("owner_review_missing_valid_submitted_at", result.reasons)

    def test_malformed_matching_dismissal_timestamp_fails_closed(self):
        result = evaluate_snapshot(snapshot(reviews=[review(state="DISMISSED")],
                                            timeline=[dismissal(at="bad-time")]),
                                   policy(), RECORD_ID, RECORD_PATH)
        self.assertFalse(result.approval_evidence_active)
        self.assertIn("review_dismissal_missing_valid_created_at", result.reasons)

    def test_duplicate_review_ids_fail_closed(self):
        result = evaluate_snapshot(snapshot(reviews=[review(), review()]), policy(), RECORD_ID, RECORD_PATH)
        self.assertFalse(result.approval_evidence_active)
        self.assertIn("duplicate_review_id", result.reasons)

    def test_env_policy_requires_all_external_trust_inputs(self):
        for env in (
            {},
            {"PHASE4_GITHUB_REPOSITORY": REPOSITORY},
            {"PHASE4_GITHUB_REPOSITORY": REPOSITORY,
             "PHASE4_GITHUB_PULL_REQUEST": str(PULL_NUMBER)},
        ):
            with self.subTest(env=env), self.assertRaises(ApprovalTrustError):
                ApprovalPolicy.from_environment(env)
        configured = ApprovalPolicy.from_environment({
            "PHASE4_GITHUB_REPOSITORY": REPOSITORY,
            "PHASE4_GITHUB_PULL_REQUEST": str(PULL_NUMBER),
            "PHASE4_TRUSTED_REPOSITORY_OWNER_ID": str(OWNER_ID),
        })
        self.assertEqual(configured.expected_repository_owner_id, OWNER_ID)

    def test_env_policy_cannot_redirect_isolated_candidate_to_another_target(self):
        base = {
            "PHASE4_GITHUB_REPOSITORY": REPOSITORY,
            "PHASE4_GITHUB_PULL_REQUEST": str(PULL_NUMBER),
            "PHASE4_TRUSTED_REPOSITORY_OWNER_ID": str(OWNER_ID),
        }
        alternatives = [
            {**base, "PHASE4_GITHUB_REPOSITORY": "attacker/other"},
            {**base, "PHASE4_GITHUB_PULL_REQUEST": "14"},
            {**base, "PHASE4_TRUSTED_REPOSITORY_OWNER_ID": str(OWNER_ID + 1)},
        ]
        for env in alternatives:
            with self.subTest(env=env), self.assertRaisesRegex(
                ApprovalTrustError, "policy_target_not_permitted_for_isolated_candidate"
            ):
                ApprovalPolicy.from_environment(env)

    def test_readonly_adapter_uses_paginated_endpoints_and_commit_pinned_content(self):
        encoded = base64.b64encode(record_bytes()).decode("ascii")
        repo_ep = f"repos/{REPOSITORY}"
        pull_ep = f"repos/{REPOSITORY}/pulls/{PULL_NUMBER}"
        content_ep = f"repos/{REPOSITORY}/contents/{RECORD_PATH}?ref={HEAD_SHA}"
        review_ep = f"repos/{REPOSITORY}/pulls/{PULL_NUMBER}/reviews?per_page=100"
        timeline_ep = f"repos/{REPOSITORY}/issues/{PULL_NUMBER}/timeline?per_page=100"
        objects = {
            repo_ep: {"full_name": REPOSITORY, "owner": {"id": OWNER_ID, "type": "User"}},
            pull_ep: {"number": PULL_NUMBER,
                      "head": {"sha": HEAD_SHA}},
            content_ep: {"type": "file", "encoding": "base64", "path": RECORD_PATH,
                        "content": encoded},
        }
        pages = {review_ep: [review()], timeline_ep: []}
        api = FakeAPI(objects, pages)
        snap = fetch_snapshot(api, policy(), RECORD_ID, RECORD_PATH)
        self.assertEqual(snap.record_bytes, record_bytes())
        self.assertEqual([kind for kind, _ in api.calls], [
            "object", "object", "object", "all", "all", "all", "all", "object", "object",
        ])

    def test_readonly_adapter_rejects_pull_request_head_change_during_snapshot(self):
        repo_ep = f"repos/{REPOSITORY}"
        pull_ep = f"repos/{REPOSITORY}/pulls/{PULL_NUMBER}"
        content_ep = f"repos/{REPOSITORY}/contents/{RECORD_PATH}?ref={HEAD_SHA}"
        review_ep = f"repos/{REPOSITORY}/pulls/{PULL_NUMBER}/reviews?per_page=100"
        timeline_ep = f"repos/{REPOSITORY}/issues/{PULL_NUMBER}/timeline?per_page=100"
        objects = {
            repo_ep: {"full_name": REPOSITORY, "owner": {"id": OWNER_ID, "type": "User"}},
            pull_ep: {"number": PULL_NUMBER, "state": "open", "draft": True,
                      "base": {"repo": {"full_name": REPOSITORY}},
                      "head": {"sha": HEAD_SHA, "repo": {"full_name": REPOSITORY}}},
            content_ep: {"type": "file", "encoding": "base64", "path": RECORD_PATH,
                         "content": base64.b64encode(record_bytes()).decode("ascii")},
        }
        api = ChangingAPI(objects, {review_ep: [], timeline_ep: []}, change="head")
        with self.assertRaisesRegex(ApprovalTrustError, "pull_request_changed_during_snapshot"):
            fetch_snapshot(api, policy(), RECORD_ID, RECORD_PATH)

    def test_readonly_adapter_rejects_review_change_during_snapshot(self):
        repo_ep = f"repos/{REPOSITORY}"
        pull_ep = f"repos/{REPOSITORY}/pulls/{PULL_NUMBER}"
        content_ep = f"repos/{REPOSITORY}/contents/{RECORD_PATH}?ref={HEAD_SHA}"
        review_ep = f"repos/{REPOSITORY}/pulls/{PULL_NUMBER}/reviews?per_page=100"
        timeline_ep = f"repos/{REPOSITORY}/issues/{PULL_NUMBER}/timeline?per_page=100"
        objects = {
            repo_ep: {"full_name": REPOSITORY, "owner": {"id": OWNER_ID, "type": "User"}},
            pull_ep: {"number": PULL_NUMBER, "state": "open", "draft": True,
                      "base": {"repo": {"full_name": REPOSITORY}},
                      "head": {"sha": HEAD_SHA, "repo": {"full_name": REPOSITORY}}},
            content_ep: {"type": "file", "encoding": "base64", "path": RECORD_PATH,
                         "content": base64.b64encode(record_bytes()).decode("ascii")},
        }
        api = ChangingAPI(objects, {review_ep: [review()], timeline_ep: []}, change="reviews")
        with self.assertRaisesRegex(ApprovalTrustError, "approval_evidence_changed_during_snapshot"):
            fetch_snapshot(api, policy(), RECORD_ID, RECORD_PATH)

    def test_readonly_adapter_rejects_invalid_base64(self):
        repo_ep = f"repos/{REPOSITORY}"
        pull_ep = f"repos/{REPOSITORY}/pulls/{PULL_NUMBER}"
        content_ep = f"repos/{REPOSITORY}/contents/{RECORD_PATH}?ref={HEAD_SHA}"
        review_ep = f"repos/{REPOSITORY}/pulls/{PULL_NUMBER}/reviews?per_page=100"
        timeline_ep = f"repos/{REPOSITORY}/issues/{PULL_NUMBER}/timeline?per_page=100"
        api = FakeAPI({
            repo_ep: {"full_name": REPOSITORY, "owner": {"id": OWNER_ID, "type": "User"}},
            pull_ep: {"number": PULL_NUMBER, "head": {"sha": HEAD_SHA}},
            content_ep: {"type": "file", "encoding": "base64", "path": RECORD_PATH,
                         "content": "%%%not-base64%%%"},
        }, {review_ep: [], timeline_ep: []})
        with self.assertRaisesRegex(ApprovalTrustError, "record_content_invalid_base64"):
            fetch_snapshot(api, policy(), RECORD_ID, RECORD_PATH)

    def test_git_cli_paginated_parser_flattens_all_pages(self):
        completed = subprocess.CompletedProcess(
            args=["gh", "api"], returncode=0,
            stdout=json.dumps([[{"id": 1}], [{"id": 2}]]), stderr="",
        )
        with patch("phase4_github_approval_trust.subprocess.run", return_value=completed) as mocked:
            result = GitHubCLIAPI().get_all("repos/x/y/pulls/1/reviews?per_page=100")
        self.assertEqual([item["id"] for item in result], [1, 2])
        command = mocked.call_args.args[0]
        self.assertIn("--paginate", command)
        self.assertIn("--slurp", command)
        hostname_index = command.index("--hostname")
        self.assertEqual(command[hostname_index + 1], "github.com")
        self.assertNotIn("--method", command)

    def test_cli_success_requires_candidate_record_lifecycle_ready(self):
        evidence_only = ApprovalDecision(
            approval_evidence_active=True, record_id=RECORD_ID, content_sha256=digest(),
            commit_sha=HEAD_SHA, latest_event_id="101", effective_events=(),
            reasons=("candidate_record_lifecycle_not_ready",), candidate_record_lifecycle_ready=False,
        )
        operational = ApprovalDecision(
            approval_evidence_active=True, record_id=RECORD_ID, content_sha256=digest(),
            commit_sha=HEAD_SHA, latest_event_id="101", effective_events=(),
            reasons=(), candidate_record_lifecycle_ready=True,
        )
        for decision, expected_exit in ((evidence_only, 2), (operational, 0)):
            with self.subTest(expected_exit=expected_exit), \
                    patch("phase4_github_approval_trust.check_record_approval", return_value=decision), \
                    redirect_stdout(StringIO()):
                self.assertEqual(main([RECORD_ID, RECORD_PATH]), expected_exit)

    def test_git_cli_api_failure_fails_closed_without_echoing_stderr(self):
        completed = subprocess.CompletedProcess(
            args=["gh", "api"], returncode=1, stdout="", stderr="TEST_FIXTURE secret-looking stderr",
        )
        with patch.dict(os.environ, {}, clear=True):
            with patch("phase4_github_approval_trust.subprocess.run", return_value=completed):
                result = check_record_approval(RECORD_ID, RECORD_PATH)
        self.assertFalse(result.approval_evidence_active)
        self.assertIn("missing_or_invalid:PHASE4_GITHUB_REPOSITORY", result.reasons)
        # No actual environment secrets or API stderr are part of the result.
        self.assertNotIn("secret-looking", json.dumps(result.to_dict()))


if __name__ == "__main__":
    unittest.main(verbosity=2)
