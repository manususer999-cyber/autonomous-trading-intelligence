"""Fail-closed operational lifecycle gate for canonical Phase 4 knowledge records.

Candidate integration for isolated review only. The authoritative state is the
canonical knowledge_state/approval_state/knowledge_layer tuple; legacy fields are
never used to grant eligibility. A non-empty trusted-approver allowlist must be
provided by the caller. This module creates no approvals and performs no I/O.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timedelta
from typing import Any

APPROVED = "APPROVED"
OPERATIONAL_LAYER = "OPERATIONAL_KNOWLEDGE"
REQUIRED_SOURCE_FIELDS = {
    "source_id", "uri", "claim_locator", "archive_hash", "support_verdict"
}
REQUIRED_CLAIM_FIELDS = {
    "claim_id", "text", "claim_type", "evidence_type", "evidence_strength",
    "evidence_rationale", "review_disposition", "reviewer_support_verdict", "source_refs"
}
ACCEPTED_REVIEW_DISPOSITIONS = {"RETAIN_WITHIN_SCOPE", "NARROW"}
ACCEPTED_SUPPORT_VERDICTS = {"DIRECT_SUPPORT_WITHIN_SCOPE", "PARTIAL_SUPPORT_NARROW"}
ACCEPTED_EVIDENCE_STRENGTHS = {"STRONG", "MODERATE", "WEAK"}
ALLOWED_CLAIM_TYPES = {"FACT", "INTERPRETATION", "HYPOTHESIS", "PROCEDURE"}
ALLOWED_EVIDENCE_TYPES = {
    "DIRECT_SOURCE_STATEMENT", "TECHNICAL_OR_MATHEMATICAL_DERIVATION", "EMPIRICAL_RESULT",
    "INTERPRETIVE_GUIDANCE", "PROPOSED_PROCEDURE", "NOT_ASSESSED"
}
SOURCE_IDENTITY_FIELDS = {"source_id", "title", "provider_or_author", "uri", "source_type", "archive_hash"}
REQUIRED_APPROVAL_FIELDS = {
    "event_id", "event_type", "actor", "timestamp_utc", "reference", "outcome", "rationale", "commit_sha"
}


def _has_content(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, (list, dict, tuple, set)):
        return bool(value)
    return True


def _as_object_list(value: Any, field: str, reasons: list[str]) -> list[dict[str, Any]]:
    if isinstance(value, str):
        if not value.strip():
            reasons.append(f"missing:{field}")
            return []
        try:
            value = json.loads(value)
        except (json.JSONDecodeError, TypeError):
            reasons.append(f"invalid_json:{field}")
            return []
    if not isinstance(value, list) or not all(isinstance(item, dict) for item in value):
        reasons.append(f"invalid_list:{field}")
        return []
    return value


def _valid_utc(value: Any) -> bool:
    if not isinstance(value, str) or not re.fullmatch(
        r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z", value
    ):
        return False
    normalized = value[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(normalized)
    except ValueError:
        return False
    return parsed.tzinfo is not None and parsed.utcoffset() == timedelta(0)


def operational_eligibility(
    record: dict[str, Any], trusted_approver_ids: set[str] | list[str] | tuple[str, ...]
) -> tuple[bool, list[str]]:
    """Return whether a canonical record can enter operational retrieval.

    Missing or conflicting canonical fields fail closed. Legacy fields can only
    reveal a conflict; they can never override canonical state. All effective
    claims must have source provenance and no suspended/rejected/unsupported
    disposition. Approval must be documented by a trusted actor.
    """
    reasons: list[str] = []
    trusted = {str(item).strip() for item in trusted_approver_ids if str(item).strip()}
    for field in ("knowledge_state", "approval_state", "knowledge_layer"):
        if not isinstance(record.get(field), str) or not record[field].strip():
            reasons.append(f"missing_canonical_state:{field}")
    if reasons:
        return False, sorted(set(reasons))

    if record["knowledge_state"].strip() != APPROVED:
        reasons.append(f"knowledge_state_not_approved:{record['knowledge_state'].strip()}")
    if record["approval_state"].strip() != APPROVED:
        reasons.append(f"approval_state_not_approved:{record['approval_state'].strip()}")
    if record["knowledge_layer"].strip() != OPERATIONAL_LAYER:
        reasons.append("knowledge_layer_not_operational")

    # Legacy columns are consistency checks only. They are not authorization inputs.
    legacy_status = record.get("verification_status")
    if legacy_status not in (None, "") and str(legacy_status).strip() != record["knowledge_state"].strip():
        reasons.append("legacy_status_conflicts_with_canonical_state")
    legacy_layer = record.get("legacy_knowledge_layer")
    if legacy_layer not in (None, "") and str(legacy_layer).strip() != record["knowledge_layer"].strip():
        reasons.append("legacy_layer_conflicts_with_canonical_layer")

    sources = _as_object_list(record.get("record_sources_json", record.get("record_sources")), "record_sources", reasons)
    if not sources:
        reasons.append("no_record_sources")
    source_by_id: dict[str, dict[str, Any]] = {}
    for index, source in enumerate(sources):
        missing = sorted(field for field in REQUIRED_SOURCE_FIELDS if not str(source.get(field, "")).strip())
        if missing:
            reasons.append(f"source_{index}_missing_fields:{'|'.join(missing)}")
        source_id = str(source.get("source_id", "")).strip()
        if source_id:
            if source_id in source_by_id:
                reasons.append(f"duplicate_record_source_id:{source_id}")
            source_by_id[source_id] = source

    claims = _as_object_list(record.get("claims_json", record.get("claims")), "claims", reasons)
    if not claims:
        reasons.append("no_claims")
    seen_claim_ids: set[str] = set()
    for index, claim in enumerate(claims):
        missing_claim_fields = sorted(field for field in REQUIRED_CLAIM_FIELDS
                                      if not _has_content(claim.get(field)))
        if missing_claim_fields:
            reasons.append(f"claim_{index}_missing_fields:{'|'.join(missing_claim_fields)}")
        claim_id = str(claim.get("claim_id", "")).strip()
        if claim_id:
            if claim_id in seen_claim_ids:
                reasons.append(f"duplicate_claim_id:{claim_id}")
            seen_claim_ids.add(claim_id)
        disposition = str(claim.get("review_disposition", "")).strip().upper()
        support = str(claim.get("reviewer_support_verdict", "")).strip().upper()
        strength = str(claim.get("evidence_strength", "")).strip().upper()
        if disposition not in ACCEPTED_REVIEW_DISPOSITIONS:
            reasons.append(f"claim_{index}_disposition_not_operational:{disposition or 'missing'}")
        if support not in ACCEPTED_SUPPORT_VERDICTS:
            reasons.append(f"claim_{index}_support_not_operational:{support or 'missing'}")
        if strength not in ACCEPTED_EVIDENCE_STRENGTHS:
            reasons.append(f"claim_{index}_evidence_strength_not_assessed:{strength or 'missing'}")
        claim_type = str(claim.get("claim_type", "")).strip().upper()
        evidence_type = str(claim.get("evidence_type", "")).strip().upper()
        if claim_type not in ALLOWED_CLAIM_TYPES:
            reasons.append(f"claim_{index}_invalid_claim_type:{claim_type or 'missing'}")
        if evidence_type not in ALLOWED_EVIDENCE_TYPES:
            reasons.append(f"claim_{index}_invalid_evidence_type:{evidence_type or 'missing'}")
        claim_sources = claim.get("source_refs")
        if not isinstance(claim_sources, list) or not claim_sources:
            reasons.append(f"claim_{index}_missing_source_refs")
        else:
            for source_index, source in enumerate(claim_sources):
                if not isinstance(source, dict):
                    reasons.append(f"claim_{index}_invalid_source_ref:{source_index}")
                    continue
                missing = sorted(field for field in REQUIRED_SOURCE_FIELDS if not str(source.get(field, "")).strip())
                if missing:
                    reasons.append(f"claim_{index}_source_{source_index}_missing_fields:{'|'.join(missing)}")
                source_support = str(source.get("support_verdict", "")).strip().upper()
                if source_support not in ACCEPTED_SUPPORT_VERDICTS:
                    reasons.append(f"claim_{index}_source_{source_index}_support_not_operational:{source_support or 'missing'}")
                source_id = str(source.get("source_id", "")).strip()
                canonical_source = source_by_id.get(source_id)
                if canonical_source is None:
                    reasons.append(f"claim_{index}_source_{source_index}_not_in_record_sources:{source_id or 'missing_id'}")
                else:
                    mismatched = sorted(field for field in SOURCE_IDENTITY_FIELDS
                                        if str(source.get(field, "")).strip() != str(canonical_source.get(field, "")).strip())
                    if mismatched:
                        reasons.append(f"claim_{index}_source_{source_index}_identity_mismatch:{'|'.join(mismatched)}")
        accepted_ref_supports = [str(source.get("support_verdict", "")).strip().upper()
                                 for source in claim_sources if isinstance(source, dict)
                                 and str(source.get("support_verdict", "")).strip().upper() in ACCEPTED_SUPPORT_VERDICTS]
        if support == "DIRECT_SUPPORT_WITHIN_SCOPE" and accepted_ref_supports and "PARTIAL_SUPPORT_NARROW" in accepted_ref_supports:
            reasons.append(f"claim_{index}_support_overstates_source_refs")

    approval_events = _as_object_list(record.get("review_history_json", record.get("review_history")), "review_history", reasons)
    owner_events = [event for event in approval_events if event.get("event_type") == "OWNER_APPROVAL"]
    if not owner_events:
        reasons.append("missing_owner_approval_event")
    elif not trusted:
        reasons.append("trusted_approver_allowlist_unconfigured")
    else:
        valid_owner_event = False
        for event in owner_events:
            actor = str(event.get("actor", "")).strip()
            required_missing = [field for field in REQUIRED_APPROVAL_FIELDS if not str(event.get(field, "")).strip()]
            if required_missing:
                continue
            if actor not in trusted:
                continue
            if str(event.get("outcome", "")).strip().upper() != APPROVED:
                continue
            if not _valid_utc(event.get("timestamp_utc")):
                continue
            if not re.fullmatch(r"[0-9a-f]{40}", str(event.get("commit_sha", "")).strip()):
                continue
            valid_owner_event = True
            break
        if not valid_owner_event:
            reasons.append("no_valid_authorized_owner_approval_event")

    return not reasons, sorted(set(reasons))


def is_operational_record(
    record: dict[str, Any], trusted_approver_ids: set[str] | list[str] | tuple[str, ...]
) -> bool:
    """Boolean adapter for retrieval loops; use operational_eligibility for diagnostics."""
    return operational_eligibility(record, trusted_approver_ids)[0]
