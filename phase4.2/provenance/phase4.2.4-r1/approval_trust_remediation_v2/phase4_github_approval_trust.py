"""Isolated GitHub-backed approval evidence verifier for Phase 4.2.4-R1.

Candidate only: this module is not integrated into the Phase 4 retrieval runtime.
It pins this isolated test to one repository, PR #15, and owner ID, and requires
matching environment values. This does not prove that the code, executable, or
runtime environment is protected. An active review binds the exact record ID,
raw-file SHA-256, and current PR head SHA. Lifecycle fields are read from that
PR candidate file only; this module does not establish canonical or runtime authorization.

The exported check_record_approval() obtains its evidence directly from GitHub via
`gh api`; it does not accept caller-supplied review events or approver IDs. Unit
tests call the lower-level pure evaluator with synthetic TEST_FIXTURE snapshots.
"""
from __future__ import annotations

import base64
import binascii
import hashlib
import json
import os
import re
import subprocess
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import PurePosixPath
from typing import Any, Protocol
from urllib.parse import quote

APPROVAL_MARKER = "PHASE4-KNOWLEDGE-APPROVAL-V1"
RECORDS_PREFIX = "phase4.2/migration/records/"
ISOLATED_TARGET_REPOSITORY = "manususer999-cyber/autonomous-trading-intelligence"
ISOLATED_TARGET_PULL_REQUEST = 15
ISOLATED_TRUSTED_OWNER_ID = 342210640
GITHUB_HOST = "github.com"
FULL_SHA_RE = re.compile(r"^[0-9a-f]{40}$")
CONTENT_SHA_RE = re.compile(r"^[0-9a-f]{64}$")
RECORD_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,99}$")
REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")


class ApprovalTrustError(RuntimeError):
    """Evidence, policy, or GitHub API failure; callers must fail closed."""


@dataclass(frozen=True)
class ApprovalPolicy:
    repository: str
    pull_request_number: int
    expected_repository_owner_id: int

    @classmethod
    def from_environment(cls, env: dict[str, str] | None = None) -> "ApprovalPolicy":
        values = os.environ if env is None else env
        repo = values.get("PHASE4_GITHUB_REPOSITORY", "").strip()
        pr_raw = values.get("PHASE4_GITHUB_PULL_REQUEST", "").strip()
        owner_raw = values.get("PHASE4_TRUSTED_REPOSITORY_OWNER_ID", "").strip()
        if not REPO_RE.fullmatch(repo):
            raise ApprovalTrustError("missing_or_invalid:PHASE4_GITHUB_REPOSITORY")
        if not pr_raw.isdigit() or int(pr_raw) <= 0:
            raise ApprovalTrustError("missing_or_invalid:PHASE4_GITHUB_PULL_REQUEST")
        if not owner_raw.isdigit() or int(owner_raw) <= 0:
            raise ApprovalTrustError("missing_or_invalid:PHASE4_TRUSTED_REPOSITORY_OWNER_ID")
        if (
            repo.casefold() != ISOLATED_TARGET_REPOSITORY.casefold()
            or int(pr_raw) != ISOLATED_TARGET_PULL_REQUEST
            or int(owner_raw) != ISOLATED_TRUSTED_OWNER_ID
        ):
            raise ApprovalTrustError("policy_target_not_permitted_for_isolated_candidate")
        return cls(ISOLATED_TARGET_REPOSITORY, ISOLATED_TARGET_PULL_REQUEST,
                   ISOLATED_TRUSTED_OWNER_ID)


@dataclass(frozen=True)
class ApprovalSnapshot:
    repository: dict[str, Any]
    pull_request: dict[str, Any]
    record_bytes: bytes
    reviews: list[dict[str, Any]]
    timeline_events: list[dict[str, Any]]


@dataclass(frozen=True)
class ApprovalEvent:
    event_id: str
    timestamp_utc: str
    action: str
    actor_id: int | None
    source: str


@dataclass(frozen=True)
class ApprovalDecision:
    approval_evidence_active: bool
    record_id: str
    content_sha256: str | None
    commit_sha: str | None
    latest_event_id: str | None
    effective_events: tuple[ApprovalEvent, ...]
    reasons: tuple[str, ...]
    candidate_record_lifecycle_ready: bool = False

    @property
    def candidate_approval_evidence_complete(self) -> bool:
        return self.approval_evidence_active and self.candidate_record_lifecycle_ready

    def to_dict(self) -> dict[str, Any]:
        result = asdict(self)
        result["effective_events"] = [asdict(event) for event in self.effective_events]
        result["candidate_approval_evidence_complete"] = self.candidate_approval_evidence_complete
        return result


class ReadOnlyGitHubAPI(Protocol):
    def get_object(self, endpoint: str) -> dict[str, Any]: ...
    def get_all(self, endpoint: str) -> list[dict[str, Any]]: ...


class GitHubCLIAPI:
    """Read-only GitHub REST adapter using the existing authenticated `gh` CLI."""

    def _request(self, endpoint: str, paginate: bool = False) -> Any:
        if not endpoint.startswith("repos/") or ".." in endpoint.split("/"):
            raise ApprovalTrustError("invalid_api_endpoint")
        command = ["gh", "api", "--hostname", GITHUB_HOST]
        if paginate:
            command.extend(["--paginate", "--slurp"])
        command.append(endpoint)
        try:
            completed = subprocess.run(
                command,
                text=True,
                capture_output=True,
                check=False,
                timeout=30,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise ApprovalTrustError("github_cli_unavailable_or_timeout") from exc
        if completed.returncode != 0:
            # Do not include arbitrary stderr, environment values, or credentials.
            raise ApprovalTrustError("github_api_read_failed")
        try:
            return json.loads(completed.stdout)
        except json.JSONDecodeError as exc:
            raise ApprovalTrustError("github_api_invalid_json") from exc

    def get_object(self, endpoint: str) -> dict[str, Any]:
        value = self._request(endpoint)
        if not isinstance(value, dict):
            raise ApprovalTrustError("github_api_expected_object")
        return value

    def get_all(self, endpoint: str) -> list[dict[str, Any]]:
        pages = self._request(endpoint, paginate=True)
        if not isinstance(pages, list):
            raise ApprovalTrustError("github_api_expected_paginated_arrays")
        flattened: list[dict[str, Any]] = []
        for page in pages:
            if not isinstance(page, list) or not all(isinstance(item, dict) for item in page):
                raise ApprovalTrustError("github_api_invalid_page_shape")
            flattened.extend(page)
        return flattened


def _safe_record_path(record_path: str, record_id: str) -> str:
    if not isinstance(record_path, str) or "\\" in record_path:
        raise ApprovalTrustError("invalid_record_path")
    path = PurePosixPath(record_path)
    if path.is_absolute() or ".." in path.parts or not record_path.startswith(RECORDS_PREFIX):
        raise ApprovalTrustError("record_path_outside_canonical_records")
    if path.name != f"{record_id}.json":
        raise ApprovalTrustError("record_path_id_mismatch")
    return path.as_posix()


def fetch_snapshot(
    api: ReadOnlyGitHubAPI,
    policy: ApprovalPolicy,
    record_id: str,
    record_path: str,
) -> ApprovalSnapshot:
    """Fetch repository, PR head, raw record bytes, all reviews and timeline events."""
    if not RECORD_ID_RE.fullmatch(record_id):
        raise ApprovalTrustError("invalid_record_id")
    safe_path = _safe_record_path(record_path, record_id)
    repo_encoded = quote(policy.repository, safe="/")
    repository = api.get_object(f"repos/{repo_encoded}")
    pull = api.get_object(f"repos/{repo_encoded}/pulls/{policy.pull_request_number}")
    head = pull.get("head")
    if not isinstance(head, dict) or not isinstance(head.get("sha"), str):
        raise ApprovalTrustError("pull_request_head_missing")
    commit_sha = head["sha"]
    if not FULL_SHA_RE.fullmatch(commit_sha):
        raise ApprovalTrustError("pull_request_head_invalid_sha")
    encoded_path = "/".join(quote(part, safe="") for part in PurePosixPath(safe_path).parts)
    ref = quote(commit_sha, safe="")
    content = api.get_object(f"repos/{repo_encoded}/contents/{encoded_path}?ref={ref}")
    if content.get("type") != "file" or content.get("encoding") != "base64":
        raise ApprovalTrustError("record_api_response_not_base64_file")
    if content.get("path") != safe_path or not isinstance(content.get("content"), str):
        raise ApprovalTrustError("record_api_path_or_content_mismatch")
    try:
        normalized_base64 = re.sub(r"\s+", "", content["content"])
        record_bytes = base64.b64decode(normalized_base64, validate=True)
    except (ValueError, binascii.Error) as exc:
        raise ApprovalTrustError("record_content_invalid_base64") from exc
    reviews_endpoint = f"repos/{repo_encoded}/pulls/{policy.pull_request_number}/reviews?per_page=100"
    timeline_endpoint = f"repos/{repo_encoded}/issues/{policy.pull_request_number}/timeline?per_page=100"
    reviews = api.get_all(reviews_endpoint)
    timeline = api.get_all(timeline_endpoint)

    # GitHub exposes these records through separate GET requests, not an
    # atomic snapshot. Re-read them and fail closed if any relevant state moved.
    reviews_confirm = api.get_all(reviews_endpoint)
    timeline_confirm = api.get_all(timeline_endpoint)
    pull_confirm = api.get_object(f"repos/{repo_encoded}/pulls/{policy.pull_request_number}")
    repository_confirm = api.get_object(f"repos/{repo_encoded}")

    def pull_identity(value: dict[str, Any]) -> tuple[Any, ...]:
        base_obj = value.get("base")
        head_obj = value.get("head")
        base_repo_obj = base_obj.get("repo") if isinstance(base_obj, dict) else None
        head_repo_obj = head_obj.get("repo") if isinstance(head_obj, dict) else None
        return (
            value.get("number"), value.get("state"), value.get("draft"),
            base_repo_obj.get("full_name") if isinstance(base_repo_obj, dict) else None,
            head_repo_obj.get("full_name") if isinstance(head_repo_obj, dict) else None,
            head_obj.get("sha") if isinstance(head_obj, dict) else None,
        )

    def repository_identity(value: dict[str, Any]) -> tuple[Any, ...]:
        owner_obj = value.get("owner")
        return (
            value.get("full_name"),
            owner_obj.get("id") if isinstance(owner_obj, dict) else None,
            owner_obj.get("type") if isinstance(owner_obj, dict) else None,
        )

    if pull_identity(pull_confirm) != pull_identity(pull):
        raise ApprovalTrustError("pull_request_changed_during_snapshot")
    if repository_identity(repository_confirm) != repository_identity(repository):
        raise ApprovalTrustError("repository_identity_changed_during_snapshot")
    if reviews_confirm != reviews or timeline_confirm != timeline:
        raise ApprovalTrustError("approval_evidence_changed_during_snapshot")
    return ApprovalSnapshot(repository, pull, record_bytes, reviews, timeline)


def _parse_timestamp(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    raw = value.strip()
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(raw)
    except ValueError:
        return None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None
    return parsed.astimezone(timezone.utc)


def _parse_approval_marker(body: Any) -> tuple[str, str] | None:
    if not isinstance(body, str):
        return None
    normalized = body.replace("\r\n", "\n").strip()
    lines = normalized.split("\n")
    if len(lines) != 3 or lines[0] != APPROVAL_MARKER:
        return None
    if not lines[1].startswith("record_id=") or not lines[2].startswith("content_sha256="):
        return None
    record_id = lines[1][len("record_id="):]
    digest = lines[2][len("content_sha256="):]
    if not RECORD_ID_RE.fullmatch(record_id) or not CONTENT_SHA_RE.fullmatch(digest):
        return None
    return record_id, digest


def _denied(record_id: str, reasons: list[str], digest: str | None = None,
            commit_sha: str | None = None, events: list[ApprovalEvent] | None = None,
            latest: str | None = None) -> ApprovalDecision:
    return ApprovalDecision(False, record_id, digest, commit_sha, latest,
                            tuple(events or ()), tuple(sorted(set(reasons))))


def evaluate_snapshot(
    snapshot: ApprovalSnapshot,
    policy: ApprovalPolicy,
    record_id: str,
    record_path: str,
) -> ApprovalDecision:
    """Pure, fail-closed evaluation of an authenticated GitHub API snapshot.

    This function is intended for tests and review. Production callers must use
    check_record_approval(), which obtains the snapshot directly from `gh api`.
    """
    reasons: list[str] = []
    try:
        safe_path = _safe_record_path(record_path, record_id)
    except ApprovalTrustError as exc:
        return _denied(record_id, [str(exc)])

    if not REPO_RE.fullmatch(policy.repository) or policy.pull_request_number <= 0:
        return _denied(record_id, ["invalid_trust_policy"])
    repo_name = snapshot.repository.get("full_name")
    owner = snapshot.repository.get("owner")
    if not isinstance(owner, dict):
        return _denied(record_id, ["repository_owner_missing"])
    if not isinstance(repo_name, str) or repo_name.casefold() != policy.repository.casefold():
        return _denied(record_id, ["repository_identity_mismatch"])
    if owner.get("type") != "User":
        return _denied(record_id, ["unsupported_repository_owner_type"])
    if owner.get("id") != policy.expected_repository_owner_id:
        return _denied(record_id, ["repository_owner_id_mismatch"])

    pull = snapshot.pull_request
    if pull.get("number") != policy.pull_request_number:
        return _denied(record_id, ["pull_request_number_mismatch"])
    if pull.get("state") != "open":
        return _denied(record_id, ["pull_request_not_open"])
    if not isinstance(pull.get("draft"), bool):
        return _denied(record_id, ["pull_request_draft_state_missing_or_invalid"])
    base = pull.get("base")
    head = pull.get("head")
    if not isinstance(base, dict) or not isinstance(head, dict):
        return _denied(record_id, ["pull_request_base_or_head_missing"])
    base_repo = base.get("repo")
    head_repo = head.get("repo")
    if not isinstance(base_repo, dict) or not isinstance(head_repo, dict):
        return _denied(record_id, ["pull_request_repository_missing"])
    for label, repo_obj in (("base", base_repo), ("head", head_repo)):
        full_name = repo_obj.get("full_name")
        if not isinstance(full_name, str) or full_name.casefold() != policy.repository.casefold():
            return _denied(record_id, [f"pull_request_{label}_repository_mismatch"])
    commit_sha = head.get("sha")
    if not isinstance(commit_sha, str) or not FULL_SHA_RE.fullmatch(commit_sha):
        return _denied(record_id, ["pull_request_head_invalid_sha"])

    try:
        record = json.loads(snapshot.record_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError, TypeError):
        return _denied(record_id, ["record_content_not_valid_utf8_json"], commit_sha=commit_sha)
    if not isinstance(record, dict) or record.get("knowledge_id") != record_id:
        return _denied(record_id, ["record_identity_mismatch"], commit_sha=commit_sha)
    digest = hashlib.sha256(snapshot.record_bytes).hexdigest()
    if not CONTENT_SHA_RE.fullmatch(digest):
        return _denied(record_id, ["record_content_hash_invalid"], commit_sha=commit_sha)
    if PurePosixPath(safe_path).name != f"{record.get('knowledge_id')}.json":
        return _denied(record_id, ["record_path_id_mismatch"], digest, commit_sha)

    reviews_by_id: dict[str, dict[str, Any]] = {}
    approval_review_ids: dict[str, dict[str, Any]] = {}
    events: list[ApprovalEvent] = []
    for review in snapshot.reviews:
        if not isinstance(review, dict):
            return _denied(record_id, ["invalid_review_object"], digest, commit_sha)
        review_id = review.get("id")
        if isinstance(review_id, bool) or not isinstance(review_id, (int, str)) or not str(review_id).isdigit():
            return _denied(record_id, ["review_id_missing_or_invalid"], digest, commit_sha)
        review_key = str(review_id)
        if review_key in reviews_by_id:
            return _denied(record_id, ["duplicate_review_id"], digest, commit_sha)
        reviews_by_id[review_key] = review
        user = review.get("user")
        if not isinstance(user, dict):
            continue
        actor_id = user.get("id")
        if isinstance(actor_id, bool) or not isinstance(actor_id, int):
            continue
        is_owner = (
            actor_id == policy.expected_repository_owner_id
            and user.get("type") == "User"
            and review.get("author_association") == "OWNER"
        )
        if not is_owner:
            continue
        state = str(review.get("state", "")).upper()
        review_commit = review.get("commit_id")
        if review_commit != commit_sha:
            continue  # stale review does not authorize or revoke the current commit
        submitted = _parse_timestamp(review.get("submitted_at"))
        if state in {"APPROVED", "CHANGES_REQUESTED"} and submitted is None:
            return _denied(record_id, ["owner_review_missing_valid_submitted_at"], digest, commit_sha)
        marker = _parse_approval_marker(review.get("body"))
        if state == "APPROVED" and marker == (record_id, digest):
            approval_review_ids[review_key] = review
            events.append(ApprovalEvent(review_key, submitted.isoformat(), "APPROVE", actor_id, "pull_request_review"))
        elif state == "APPROVED" and marker is not None and marker[0] == record_id and marker[1] != digest:
            reasons.append("owner_approval_content_hash_mismatch")
        elif state == "APPROVED" and marker is not None and marker[0] != record_id:
            continue
        elif state == "APPROVED" and marker is None:
            continue  # plain PR approval cannot approve a specific record
        elif state == "CHANGES_REQUESTED":
            # Conservative: any trusted-owner changes-requested review on the
            # exact head commit is a PR-level veto for this record.
            events.append(ApprovalEvent(review_key, submitted.isoformat(), "REVOKE", actor_id, "changes_requested"))
        elif state == "DISMISSED" and marker == (record_id, digest):
            # A dismissed review is never active; timeline evidence below must
            # provide the later revocation timestamp to order it correctly.
            approval_review_ids[review_key] = review

    seen_timeline_ids: dict[str, dict[str, Any]] = {}
    for event in snapshot.timeline_events:
        if not isinstance(event, dict):
            return _denied(record_id, ["invalid_timeline_event"], digest, commit_sha)
        event_type = event.get("event")
        if not isinstance(event_type, str) or not event_type.strip() or event_type != event_type.strip():
            return _denied(record_id, ["timeline_event_type_missing_or_invalid"], digest, commit_sha)
        if event_type != "review_dismissed":
            if "dismissed_review" in event:
                return _denied(record_id, ["timeline_event_type_payload_mismatch"], digest, commit_sha)
            continue
        timeline_id = event.get("id")
        if isinstance(timeline_id, bool) or not isinstance(timeline_id, (int, str)) or not str(timeline_id).isdigit():
            return _denied(record_id, ["review_dismissal_event_id_invalid"], digest, commit_sha)
        timeline_key = str(timeline_id)
        if timeline_key in seen_timeline_ids:
            if seen_timeline_ids[timeline_key] != event:
                return _denied(record_id, ["conflicting_duplicate_timeline_event"], digest, commit_sha)
            continue
        seen_timeline_ids[timeline_key] = event
        dismissed = event.get("dismissed_review")
        if not isinstance(dismissed, dict):
            return _denied(record_id, ["review_dismissal_payload_missing_or_invalid"], digest, commit_sha)
        review_id = dismissed.get("review_id")
        if isinstance(review_id, bool) or not isinstance(review_id, (int, str)) or not str(review_id).isdigit():
            return _denied(record_id, ["review_dismissal_review_id_invalid"], digest, commit_sha)
        dismissal_state = str(dismissed.get("state", "")).lower()
        if dismissal_state not in {"approved", "changes_requested", "commented"}:
            return _denied(record_id, ["review_dismissal_state_invalid"], digest, commit_sha)
        review_key = str(review_id)
        original = approval_review_ids.get(review_key)
        if original is None or dismissal_state != "approved":
            continue
        event_time = _parse_timestamp(event.get("created_at"))
        if event_time is None:
            return _denied(record_id, ["review_dismissal_missing_valid_created_at"], digest, commit_sha)
        # The review author is not necessarily the actor who dismissed it.
        # Leave actor attribution unknown rather than inventing an identity.
        events.append(ApprovalEvent(f"dismissal:{timeline_key}", event_time.isoformat(),
                                    "REVOKE", None, "review_dismissed_timeline_actor_unverified"))

    if not events:
        if "owner_approval_content_hash_mismatch" in reasons:
            return _denied(record_id, reasons, digest, commit_sha)
        return _denied(record_id, ["no_matching_owner_approval_for_record_hash_and_head_commit"], digest, commit_sha)

    decorated: list[tuple[datetime, ApprovalEvent]] = []
    for item in events:
        parsed = _parse_timestamp(item.timestamp_utc)
        if parsed is None:
            return _denied(record_id, ["effective_event_timestamp_invalid"], digest, commit_sha)
        decorated.append((parsed, item))
    latest_time = max(point for point, _ in decorated)
    latest_events = [item for point, item in decorated if point == latest_time]
    latest_actions = {item.action for item in latest_events}
    if len(latest_actions) > 1:
        return _denied(record_id, ["ambiguous_same_timestamp_approval_and_revocation"], digest, commit_sha,
                       events, latest="|".join(sorted(item.event_id for item in latest_events)))
    ordered_events = sorted(events, key=lambda item: (_parse_timestamp(item.timestamp_utc), item.event_id, item.source))
    latest_event = sorted(latest_events, key=lambda item: (item.event_id, item.source))[-1]
    if latest_event.action != "APPROVE":
        return _denied(record_id, ["latest_trusted_event_revokes_approval"], digest, commit_sha,
                       ordered_events, latest_event.event_id)
    lifecycle_ready = (
        record.get("knowledge_state") == "APPROVED"
        and record.get("approval_state") == "APPROVED"
        and record.get("knowledge_layer") == "OPERATIONAL_KNOWLEDGE"
    )
    if not lifecycle_ready:
        reasons.append("candidate_record_lifecycle_not_ready")
    return ApprovalDecision(True, record_id, digest, commit_sha, latest_event.event_id,
                            tuple(ordered_events), tuple(sorted(set(reasons))), lifecycle_ready)


def check_record_approval(record_id: str, record_path: str) -> ApprovalDecision:
    """Fetch current evidence directly from GitHub and verify exact owner approval."""
    try:
        policy = ApprovalPolicy.from_environment()
        api = GitHubCLIAPI()
        snapshot = fetch_snapshot(api, policy, record_id, record_path)
        return evaluate_snapshot(snapshot, policy, record_id, record_path)
    except ApprovalTrustError as exc:
        return _denied(record_id, [str(exc)])


def main(argv: list[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Read-only, fail-closed Phase 4 approval evidence check")
    parser.add_argument("record_id")
    parser.add_argument("record_path")
    args = parser.parse_args(argv)
    result = check_record_approval(args.record_id, args.record_path)
    print(json.dumps(result.to_dict(), ensure_ascii=False, sort_keys=True, indent=2))
    # Success means only that this isolated PR candidate has matching review
    # evidence and its own lifecycle fields; it is not runtime authorization.
    return 0 if result.candidate_approval_evidence_complete else 2


if __name__ == "__main__":
    raise SystemExit(main())
