#!/usr/bin/env python3
"""Semantic integrity checks for Phase 4.2 canonical records.

This validator is intentionally separate from JSON Schema validation and the
migration round-trip validator. It checks cross-record meaning and provenance,
then runs synthetic negative/positive unit scenarios. Synthetic approval data is
created only in memory; it is never written as project knowledge.
"""
from __future__ import annotations

import copy
import csv
import json
import re
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlparse

from provenance_contract import load_reference_registry, reference_errors

ROOT = Path(__file__).resolve().parents[2]
PHASE = ROOT / "phase4.2"
MIGRATION = PHASE / "migration"
RECORDS_DIR = MIGRATION / "records"
JSONL_PATH = MIGRATION / "canonical_records.jsonl"
REGISTRY_PATH = MIGRATION / "fixtures" / "pr8_source_registry.csv"
REPO = "manususer999-cyber/autonomous-trading-intelligence"
COMMENT_REF = re.compile(
    r"^https://github\.com/([^/]+/[^/]+)/pull/(\d+)#issuecomment-(\d+)$"
)
SHA40 = re.compile(r"^[0-9a-fA-F]{40}$")

REGISTRY_FIELD_MAP = {
    "title": "title",
    "provider_or_author": "author_or_provider",
    "uri": "url",
    "source_type": "source_type",
    "published_at_utc": "published_at_utc",
    "registry_status": "status",
}

ALLOWED_KNOWLEDGE_TRANSITIONS = {
    "RAW_SOURCE": {"DRAFT"},
    "DRAFT": {"TESTABLE_HYPOTHESIS", "VALIDATED_CANDIDATE", "CONFLICTED", "REJECTED", "APPROVED"},
    "TESTABLE_HYPOTHESIS": {"DRAFT", "VALIDATED_CANDIDATE", "CONFLICTED", "REJECTED", "APPROVED"},
    "VALIDATED_CANDIDATE": {"DRAFT", "CONFLICTED", "REJECTED", "SUPERSEDED", "APPROVED"},
    "CONFLICTED": {"DRAFT", "TESTABLE_HYPOTHESIS", "VALIDATED_CANDIDATE", "REJECTED", "SUPERSEDED"},
    "APPROVED": {"CONFLICTED", "SUPERSEDED"},
    "REJECTED": set(),
    "SUPERSEDED": set(),
}


def nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def parse_timestamp(value: str) -> datetime | None:
    if not nonempty(value):
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def load_records() -> list[dict[str, Any]]:
    records = []
    for path in sorted(RECORDS_DIR.glob("K-P4-*.json")):
        records.append(json.loads(path.read_text(encoding="utf-8")))
    return records


def load_registry() -> list[dict[str, str]]:
    with REGISTRY_PATH.open("r", encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def source_field_errors(ref: dict[str, Any], registry_row: dict[str, str], where: str) -> list[str]:
    errors: list[str] = []
    for record_field, registry_field in REGISTRY_FIELD_MAP.items():
        if ref.get(record_field) != registry_row.get(registry_field):
            errors.append(
                f"{where}: attribution mismatch for {record_field} against registry {registry_field}"
            )
    return errors


def approved_transition_valid(event: dict[str, Any], record: dict[str, Any]) -> bool:
    match = re.fullmatch(
        r"STATE_TRANSITION:([A-Z_]+)->([A-Z_]+);APPROVAL:([A-Z_]+)->([A-Z_]+)",
        event.get("outcome", ""),
    )
    if not match:
        return False
    old_knowledge, new_knowledge, old_approval, new_approval = match.groups()
    return (
        old_knowledge in ALLOWED_KNOWLEDGE_TRANSITIONS
        and new_knowledge in ALLOWED_KNOWLEDGE_TRANSITIONS[old_knowledge]
        and new_knowledge == "APPROVED"
        and old_approval in {"NOT_REQUESTED", "PENDING"}
        and new_approval == "APPROVED"
        and record.get("knowledge_state") == new_knowledge
        and record.get("approval_state") == new_approval
    )


def verify_owner_approval(
    record: dict[str, Any],
    event: dict[str, Any],
    owner: dict[str, Any] | None,
    comment_fetcher: Callable[[str, int], dict[str, Any]] | None,
) -> list[str]:
    errors: list[str] = []
    match = COMMENT_REF.fullmatch(event.get("reference", ""))
    if not match:
        return [f"{record.get('knowledge_id')}: approval reference is not a canonical GitHub PR comment URL"]
    repo, pr_text, comment_text = match.groups()
    if repo.lower() != REPO.lower():
        errors.append(f"{record.get('knowledge_id')}: approval reference points to another repository")
    if not approved_transition_valid(event, record):
        errors.append(f"{record.get('knowledge_id')}: approval does not encode an allowed transition to APPROVED")
    if not SHA40.fullmatch(event.get("commit_sha") or ""):
        errors.append(f"{record.get('knowledge_id')}: approval lacks a 40-character commit SHA")
    expected_body = f"APPROVE_KNOWLEDGE {record.get('knowledge_id')}@{record.get('revision')}"
    if owner is None or comment_fetcher is None:
        errors.append(f"{record.get('knowledge_id')}: approval authenticity cannot be verified without live GitHub evidence")
        return errors

    try:
        comment = comment_fetcher(repo, int(comment_text))
    except Exception as exc:  # fail closed; exception text is retained for diagnosis
        errors.append(f"{record.get('knowledge_id')}: GitHub approval evidence retrieval failed: {exc}")
        return errors

    user = comment.get("user") or {}
    if user.get("login") != owner.get("login") or user.get("id") != owner.get("id"):
        errors.append(f"{record.get('knowledge_id')}: approval comment author is not the verified repository owner")
    expected_actor = f"github:{owner.get('login')}:{owner.get('id')}"
    if event.get("actor") != expected_actor:
        errors.append(f"{record.get('knowledge_id')}: approval event actor does not match the verified owner identity")
    if comment.get("body", "").strip() != expected_body:
        errors.append(f"{record.get('knowledge_id')}: approval comment does not authorize this exact ID and revision")
    if comment.get("html_url") != event.get("reference"):
        errors.append(f"{record.get('knowledge_id')}: approval URL does not match the fetched GitHub comment")
    if comment.get("created_at") != event.get("timestamp_utc"):
        errors.append(f"{record.get('knowledge_id')}: approval timestamp does not match GitHub")
    issue_url = comment.get("issue_url", "")
    if not re.search(rf"/issues/{pr_text}$", issue_url):
        errors.append(f"{record.get('knowledge_id')}: comment is not attached to the PR named in the reference")
    return errors


def collect_external_ids(records: list[dict[str, Any]]) -> set[str]:
    ids = {record.get("knowledge_id", "") for record in records}
    for record in records:
        for payload in record.get("legacy_payloads", []):
            fields = payload.get("fields", {})
            for key in ("related_ids", "contradiction_ids"):
                raw = fields.get(key, "")
                if isinstance(raw, str):
                    ids.update(token.strip() for token in re.split(r"[,;|]", raw) if token.strip())
    ids.discard("")
    return ids


def validate_records(
    records: list[dict[str, Any]],
    registry_rows: list[dict[str, str]],
    root: Path,
    owner: dict[str, Any] | None = None,
    comment_fetcher: Callable[[str, int], dict[str, Any]] | None = None,
    reference_registry: dict[str, dict[str, Any]] | None = None,
) -> list[str]:
    errors: list[str] = []
    if reference_registry is None:
        reference_registry, reference_registry_errors = load_reference_registry()
        errors.extend(reference_registry_errors)
    registry_by_id: dict[str, dict[str, str]] = {}
    for row in registry_rows:
        source_id = row.get("source_id", "")
        if source_id in registry_by_id:
            errors.append(f"duplicate source registry ID: {source_id}")
        registry_by_id[source_id] = row

    knowledge_ids = [record.get("knowledge_id", "") for record in records]
    if len(knowledge_ids) != len(set(knowledge_ids)):
        errors.append("duplicate knowledge IDs")
    known_link_ids = collect_external_ids(records)
    global_claim_ids: set[str] = set()
    global_event_ids: set[str] = set()
    allowed_knowledge_states = set(ALLOWED_KNOWLEDGE_TRANSITIONS)
    allowed_approval_states = {"NOT_REQUESTED", "PENDING", "APPROVED", "REVOKED"}

    for record in records:
        kid = record.get("knowledge_id", "<missing-id>")
        claims = record.get("claims", [])
        claim_ids = {claim.get("claim_id", "") for claim in claims}
        if len(claim_ids) != len(claims):
            errors.append(f"{kid}: duplicate claim IDs within record")
        for claim in claims:
            claim_id = claim.get("claim_id", "")
            if claim_id in global_claim_ids:
                errors.append(f"duplicate claim ID across records: {claim_id}")
            global_claim_ids.add(claim_id)

        knowledge_state = record.get("knowledge_state")
        approval_state = record.get("approval_state")
        if knowledge_state not in allowed_knowledge_states:
            errors.append(f"{kid}: invalid knowledge lifecycle state")
        if approval_state not in allowed_approval_states:
            errors.append(f"{kid}: invalid approval state")
        if (knowledge_state == "APPROVED") != (approval_state == "APPROVED"):
            errors.append(f"{kid}: knowledge and approval states disagree about APPROVED")

        record_source_ids: set[str] = set()
        for source in record.get("record_sources", []):
            source_id = source.get("source_id", "")
            if source_id in record_source_ids:
                errors.append(f"{kid}: duplicate record source {source_id}")
            record_source_ids.add(source_id)
            row = registry_by_id.get(source_id)
            if row is None:
                errors.append(f"{kid}: record source {source_id} missing from source registry")
                continue
            errors.extend(source_field_errors(source, row, f"{kid} record_sources/{source_id}"))
            errors.extend(reference_errors(source, kid, "", "record_source", row, reference_registry))
            for field in ("title", "provider_or_author", "uri", "source_type", "claim_locator", "support_verdict"):
                if not nonempty(source.get(field)):
                    errors.append(f"{kid}: record source {source_id} has empty attribution field {field}")

        cited_record_source_ids: set[str] = set()
        for claim in claims:
            cid = claim.get("claim_id", "<missing-claim-id>")
            for internal_ref in claim.get("internal_refs", []):
                ref_path = root / internal_ref
                if not ref_path.is_file():
                    errors.append(f"{kid}/{cid}: unresolved internal reference {internal_ref}")
            source_refs = claim.get("source_refs", [])
            if not source_refs:
                errors.append(f"{kid}/{cid}: no claim-level source attribution")
            seen_claim_sources: set[str] = set()
            for ref in source_refs:
                source_id = ref.get("source_id", "")
                if source_id in seen_claim_sources:
                    errors.append(f"{kid}/{cid}: duplicate source reference {source_id}")
                seen_claim_sources.add(source_id)
                cited_record_source_ids.add(source_id)
                row = registry_by_id.get(source_id)
                if row is None:
                    errors.append(f"{kid}/{cid}: source {source_id} missing from source registry")
                    continue
                errors.extend(source_field_errors(ref, row, f"{kid}/{cid} source_refs/{source_id}"))
                errors.extend(reference_errors(ref, kid, cid, "claim_source_ref", row, reference_registry))
                if source_id not in record_source_ids:
                    errors.append(f"{kid}/{cid}: cited source {source_id} absent from record_sources")
                for field in ("title", "provider_or_author", "uri", "source_type", "claim_locator", "support_verdict"):
                    if not nonempty(ref.get(field)):
                        errors.append(f"{kid}/{cid}: empty attribution field {field} for {source_id}")
                parsed = urlparse(ref.get("uri", ""))
                if parsed.scheme not in {"https", "http"} or not parsed.netloc:
                    errors.append(f"{kid}/{cid}: invalid source URI for {source_id}")
            for internal_ref in claim.get("internal_refs", []):
                if not nonempty(internal_ref):
                    errors.append(f"{kid}/{cid}: empty internal reference")
        for relation in record.get("relationships", []):
            target = relation.get("target_id", "")
            if target not in known_link_ids:
                errors.append(f"{kid}: unresolved relationship target {target}")
            if not nonempty(relation.get("rationale")):
                errors.append(f"{kid}: relationship {target} has empty rationale")
        for artifact in record.get("related_cases", []) + record.get("related_experiments", []):
            target = artifact.get("uri_or_path", "")
            if not nonempty(target):
                errors.append(f"{kid}: related artifact {artifact.get('artifact_id')} has empty URI/path")
            elif not urlparse(target).scheme and not (root / target).exists():
                errors.append(f"{kid}: unresolved related artifact {target}")

        owner_events = []
        for event in record.get("review_history", []):
            event_id = event.get("event_id", "")
            if event_id in global_event_ids:
                errors.append(f"duplicate review event ID: {event_id}")
            global_event_ids.add(event_id)
            for field in ("event_id", "event_type", "actor", "timestamp_utc", "reference", "outcome", "rationale"):
                if not nonempty(event.get(field)):
                    errors.append(f"{kid}: review event has empty {field}")
            if parse_timestamp(event.get("timestamp_utc", "")) is None:
                errors.append(f"{kid}: review event {event_id} has invalid timestamp")
            if event.get("event_type") == "OWNER_APPROVAL":
                owner_events.append(event)
                if approval_state != "APPROVED" or knowledge_state != "APPROVED":
                    errors.append(f"{kid}: OWNER_APPROVAL event conflicts with current status")
                errors.extend(verify_owner_approval(record, event, owner, comment_fetcher))
            elif event.get("event_type") == "REVOCATION" and approval_state != "REVOKED":
                errors.append(f"{kid}: REVOCATION event does not match approval_state")
            elif event.get("event_type") == "REJECTION" and knowledge_state != "REJECTED":
                errors.append(f"{kid}: REJECTION event does not match knowledge_state")
            elif event.get("event_type") == "SUPERSESSION" and knowledge_state != "SUPERSEDED":
                errors.append(f"{kid}: SUPERSESSION event does not match knowledge_state")

            outcome = event.get("outcome", "")
            transition_match = re.search(r"STATE_TRANSITION:([A-Z_]+)->([A-Z_]+)", outcome)
            if transition_match:
                old_state, new_state = transition_match.groups()
                if new_state not in ALLOWED_KNOWLEDGE_TRANSITIONS.get(old_state, set()):
                    errors.append(f"{kid}: illegal knowledge-state transition {old_state}->{new_state}")
                if new_state == "APPROVED" and event.get("event_type") != "OWNER_APPROVAL":
                    errors.append(f"{kid}: APPROVED transition lacks OWNER_APPROVAL event")
                if new_state == "REJECTED" and event.get("event_type") != "REJECTION":
                    errors.append(f"{kid}: REJECTED transition lacks REJECTION event")
                if new_state == "SUPERSEDED" and event.get("event_type") != "SUPERSESSION":
                    errors.append(f"{kid}: SUPERSEDED transition lacks SUPERSESSION event")

        if knowledge_state == "APPROVED" and len(owner_events) != 1:
            errors.append(f"{kid}: APPROVED status requires exactly one OWNER_APPROVAL event")
        if approval_state == "REVOKED" and not any(e.get("event_type") == "REVOCATION" for e in record.get("review_history", [])):
            errors.append(f"{kid}: REVOKED status lacks a REVOCATION event")
        if knowledge_state == "REJECTED" and not any(e.get("event_type") == "REJECTION" for e in record.get("review_history", [])):
            errors.append(f"{kid}: REJECTED status lacks a REJECTION event")
        if knowledge_state == "SUPERSEDED" and not any(e.get("event_type") == "SUPERSESSION" for e in record.get("review_history", [])):
            errors.append(f"{kid}: SUPERSEDED status lacks a SUPERSESSION event")

    return errors


def github_api_json(path: str) -> dict[str, Any]:
    result = subprocess.run(
        ["gh", "api", path], check=True, capture_output=True, text=True
    )
    return json.loads(result.stdout)


def live_approval_context() -> tuple[dict[str, Any], Callable[[str, int], dict[str, Any]]]:
    repo_data = github_api_json(f"repos/{REPO}")
    owner = repo_data.get("owner") or {}
    if not owner.get("login") or not isinstance(owner.get("id"), int):
        raise RuntimeError("GitHub repository owner identity unavailable")

    def fetch_comment(repo: str, comment_id: int) -> dict[str, Any]:
        return github_api_json(f"repos/{repo}/issues/comments/{comment_id}")

    return owner, fetch_comment


def make_synthetic_approval(record: dict[str, Any], actor: str = "github:trusted-owner:77") -> dict[str, Any]:
    item = copy.deepcopy(record)
    item["knowledge_state"] = "APPROVED"
    item["approval_state"] = "APPROVED"
    timestamp = "2026-12-14T00:00:00Z"
    reference = f"https://github.com/{REPO}/pull/10#issuecomment-123456"
    item["review_history"].append({
        "event_id": "SYNTHETIC-APPROVAL-ONLY-TEST",
        "event_type": "OWNER_APPROVAL",
        "actor": actor,
        "timestamp_utc": timestamp,
        "reference": reference,
        "commit_sha": "a" * 40,
        "outcome": "STATE_TRANSITION:DRAFT->APPROVED;APPROVAL:PENDING->APPROVED",
        "rationale": "Synthetic validator unit test only; not an actual owner approval.",
    })
    return item


def run_negative_tests(records: list[dict[str, Any]], registry: list[dict[str, str]]) -> dict[str, Any]:
    tests: list[dict[str, str]] = []
    base = copy.deepcopy(records)

    def expect_reject(name: str, modified: list[dict[str, Any]], needle: str, **ctx: Any) -> None:
        problems = validate_records(modified, registry, ROOT, **ctx)
        passed = any(needle in problem for problem in problems)
        tests.append({"name": name, "result": "PASS_REJECTED" if passed else "FAIL_ACCEPTED", "matching_error": next((p for p in problems if needle in p), "")})

    duplicated = copy.deepcopy(base)
    duplicated[1]["knowledge_id"] = duplicated[0]["knowledge_id"]
    expect_reject("duplicate_knowledge_id", duplicated, "duplicate knowledge IDs")

    dangling = copy.deepcopy(base)
    dangling[0]["relationships"].append({"relation_type":"RELATED_TO","target_id":"K-P4-999","rationale":"synthetic"})
    expect_reject("dangling_relationship_target", dangling, "unresolved relationship target K-P4-999")

    mismatch = copy.deepcopy(base)
    mismatch[0]["claims"][0]["source_refs"][0]["title"] = "Forged source title"
    expect_reject("source_registry_attribution_mismatch", mismatch, "attribution mismatch for title")

    forged_archive = copy.deepcopy(base)
    forged_archive[0]["claims"][0]["source_refs"][0]["archive_hash"] = "sha256:" + "f" * 64
    expect_reject("archive_hash_without_matching_reference_lineage", forged_archive, "reference_registry_mismatch")

    blank_locator = copy.deepcopy(base)
    blank_locator[0]["claims"][0]["source_refs"][0]["claim_locator"] = "   "
    expect_reject("empty_claim_locator", blank_locator, "empty attribution field claim_locator")

    illegal = copy.deepcopy(base)
    illegal[0]["knowledge_state"] = "APPROVED"
    illegal[0]["approval_state"] = "APPROVED"
    expect_reject("approval_without_owner_event", illegal, "requires exactly one OWNER_APPROVAL event")

    fake_owner = {"login":"trusted-owner", "id":77}
    fake_comment = {
        "user":{"login":"trusted-owner", "id":77},
        "body":f"APPROVE_KNOWLEDGE {base[0]['knowledge_id']}@{base[0]['revision']}",
        "html_url":f"https://github.com/{REPO}/pull/10#issuecomment-123456",
        "created_at":"2026-12-14T00:00:00Z",
        "issue_url":f"https://api.github.com/repos/{REPO}/issues/10",
    }
    resolver = lambda repo, comment_id: fake_comment
    unauthorized = make_synthetic_approval(base[0], actor="github:impostor:88")
    expect_reject("unauthorized_owner_actor", [unauthorized] + base[1:], "approval event actor does not match", owner=fake_owner, comment_fetcher=resolver)

    unauthenticated = make_synthetic_approval(base[0])
    expect_reject("approval_without_live_github_evidence", [unauthenticated] + base[1:], "authenticity cannot be verified")

    counterfeit = make_synthetic_approval(base[0])
    bad_comment = dict(fake_comment, body="APPROVE_KNOWLEDGE K-P4-999@9.9.9")
    expect_reject("approval_comment_for_different_record", [counterfeit] + base[1:], "does not authorize this exact ID and revision", owner=fake_owner, comment_fetcher=lambda repo, cid: bad_comment)

    authenticated = make_synthetic_approval(base[0])
    valid_errors = validate_records([authenticated] + base[1:], registry, ROOT, owner=fake_owner, comment_fetcher=resolver)
    tests.append({"name":"synthetic_valid_owner_approval_protocol","result":"PASS_ACCEPTED" if not valid_errors else "FAIL_REJECTED", "matching_error": "; ".join(valid_errors[:3])})

    failed = [test for test in tests if test["result"].startswith("FAIL")]
    return {"total": len(tests), "passed": len(tests) - len(failed), "failed": len(failed), "cases": tests}


def main() -> int:
    records = load_records()
    registry = load_registry()
    reference_registry, reference_registry_errors = load_reference_registry()
    errors = validate_records(records, registry, ROOT, reference_registry=reference_registry)
    errors.extend(reference_registry_errors)

    jsonl_records = [json.loads(line) for line in JSONL_PATH.read_text(encoding="utf-8").splitlines() if line.strip()]
    jsonl_by_id = {record.get("knowledge_id"): record for record in jsonl_records}
    if len(jsonl_by_id) != len(jsonl_records):
        errors.append("canonical JSONL contains duplicate knowledge IDs")
    file_by_id = {record.get("knowledge_id"): record for record in records}
    if jsonl_by_id != file_by_id:
        errors.append("canonical JSONL records do not exactly match per-record JSON files")

    negatives = run_negative_tests(records, registry)
    result = {
        "validator": "Phase 4.2 independent semantic integrity validator",
        "status": "PASS" if not errors and negatives["failed"] == 0 else "FAIL",
        "live_owner_approval_events_present": sum(
            1 for record in records for event in record.get("review_history", []) if event.get("event_type") == "OWNER_APPROVAL"
        ),
        "live_owner_approval_authenticity_checked": False,
        "actual_knowledge_state_counts": {
            state: sum(1 for record in records if record.get("knowledge_state") == state)
            for state in sorted({record.get("knowledge_state", "") for record in records})
        },
        "actual_approval_state_counts": {
            state: sum(1 for record in records if record.get("approval_state") == state)
            for state in sorted({record.get("approval_state", "") for record in records})
        },
        "semantic_checks": {
            "unique_record_claim_and_event_ids": "PASS" if not any("duplicate" in error for error in errors) else "FAIL",
            "claim_record_relationship_links": "PASS" if not any("unresolved" in error for error in errors) else "FAIL",
            "source_registry_attribution": "PASS" if not any("attribution mismatch" in error or "missing from source registry" in error for error in errors) else "FAIL",
            "reference_level_provenance_lineage": "PASS" if not any("reference_registry" in error or "archive_hash_" in error or "reference_missing_from_phase4_2_8" in error for error in errors) else "FAIL",
            "nonempty_claim_locators_and_attribution": "PASS" if not any("empty attribution" in error or "no claim-level" in error for error in errors) else "FAIL",
            "lifecycle_and_approval_state_consistency": "PASS" if not any("state" in error or "transition" in error or "OWNER_APPROVAL" in error or "REVOCATION" in error for error in errors) else "FAIL",
            "internal_reference_resolution": "PASS" if not any("internal reference" in error for error in errors) else "FAIL",
            "canonical_jsonl_matches_per_record_files": "PASS" if "canonical JSONL records do not exactly match per-record JSON files" not in errors and "canonical JSONL contains duplicate knowledge IDs" not in errors else "FAIL",
        },
        "negative_and_protocol_tests": negatives,
        "errors": errors,
        "limitations": [
            "Actual records contain no OWNER_APPROVAL events; therefore no real owner approval was authenticated or claimed.",
            "Approval authenticity is checked live against the repository owner's GitHub identity and exact PR comment only when an approval event exists; offline runs reject such events.",
            "The approval comment protocol used by synthetic unit tests is not an approval and is never persisted as project data.",
            "Schema validation and migration validation are separate test layers and are not run or inferred by this script.",
        ],
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
