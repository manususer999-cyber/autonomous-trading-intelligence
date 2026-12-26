#!/usr/bin/env python3
"""Phase 4.2.8 reference-level provenance checks.

The PR8 registry remains an immutable historical source-identity snapshot. This
module validates stable identity against that snapshot, while treating retrieval
observations, archive hashes, and quality notes as reference-level data governed
by the Phase 4.2.8 reconciled-reference registry and retained artifact bytes. The
reconciled-reference registry itself is pinned to a reviewed digest so coordinated
record/registry edits cannot redefine expected provenance during validation.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
REFERENCE_REGISTRY = ROOT / "phase4.2/provenance/phase4.2.8/reference_provenance_registry.json"
# Reviewed Phase 4.2.8 provenance trust anchor. Updating the registry requires an
# intentional validator change and a new independent validation pass.
REFERENCE_REGISTRY_SHA256 = "cc3edd61b1a9db98d0de7f3f33a36e71a81462b7f4d7b844f62d9624c51567bf"


def reference_key(record_id: str, claim_id: str, reference_kind: str, source_id: str) -> str:
    return "|".join((record_id, claim_id, reference_kind, source_id))


def load_reference_registry() -> tuple[dict[str, dict[str, Any]], list[str]]:
    """Load the pinned registry and self-check its versioned input digests."""
    if not REFERENCE_REGISTRY.is_file():
        return {}, ["phase4_2_8_reference_registry_missing"]
    try:
        registry_bytes = REFERENCE_REGISTRY.read_bytes()
    except OSError as exc:
        return {}, [f"phase4_2_8_reference_registry_unreadable:{type(exc).__name__}"]
    if hashlib.sha256(registry_bytes).hexdigest() != REFERENCE_REGISTRY_SHA256:
        return {}, ["phase4_2_8_reference_registry_sha256_mismatch"]
    try:
        doc = json.loads(registry_bytes)
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        return {}, [f"phase4_2_8_reference_registry_unreadable:{type(exc).__name__}"]
    errors: list[str] = []
    if doc.get("registry_version") != "ati.reference-provenance/4.2.8.1":
        errors.append("phase4_2_8_reference_registry_version_invalid")
    inputs = doc.get("inputs", {})
    if not isinstance(inputs, dict) or len(inputs) < 4:
        errors.append("phase4_2_8_reference_registry_inputs_invalid")
    else:
        for label, item in inputs.items():
            if not isinstance(item, dict) or not item.get("path") or not item.get("sha256"):
                errors.append(f"phase4_2_8_reference_registry_input_invalid:{label}")
                continue
            input_path = ROOT / str(item["path"])
            try:
                input_digest = hashlib.sha256(input_path.read_bytes()).hexdigest()
            except OSError:
                errors.append(f"phase4_2_8_reference_registry_input_missing:{label}")
                continue
            if input_digest != item["sha256"]:
                errors.append(f"phase4_2_8_reference_registry_input_digest_mismatch:{label}")
    refs = doc.get("references")
    if not isinstance(refs, list):
        return {}, errors + ["phase4_2_8_reference_registry_rows_invalid"]
    if doc.get("reference_count") != len(refs):
        errors.append("phase4_2_8_reference_registry_declared_reference_count_mismatch")
    by_key: dict[str, dict[str, Any]] = {}
    required_metadata = {
        "title", "uri", "archive_hash", "retrieved_at_utc", "quality_notes",
        "registry_status", "registry_claim_scope", "claim_locator", "support_verdict",
    }
    for index, item in enumerate(refs):
        if not isinstance(item, dict):
            errors.append(f"phase4_2_8_reference_registry_row_invalid:{index}")
            continue
        key = reference_key(
            str(item.get("record_id", "")), str(item.get("claim_id", "")),
            str(item.get("reference_kind", "")), str(item.get("source_id", "")),
        )
        if key in by_key:
            errors.append(f"phase4_2_8_reference_registry_duplicate:{key}")
        if item.get("reference_id") != key:
            errors.append(f"phase4_2_8_reference_registry_reference_id_mismatch:{key}")
        metadata = item.get("reference_metadata")
        if not isinstance(metadata, dict) or not required_metadata.issubset(metadata):
            errors.append(f"phase4_2_8_reference_registry_metadata_incomplete:{key}")
        if not isinstance(item.get("historical_source_identity"), dict):
            errors.append(f"phase4_2_8_reference_registry_identity_missing:{key}")
        by_key[key] = item
    if len(by_key) != 166:
        errors.append(f"phase4_2_8_reference_registry_cardinality:{len(by_key)}")
    if len({item.get("record_id") for item in by_key.values()}) != doc.get("record_count"):
        errors.append("phase4_2_8_reference_registry_record_count_mismatch")
    if len({item.get("source_id") for item in by_key.values()}) != doc.get("source_count"):
        errors.append("phase4_2_8_reference_registry_source_count_mismatch")
    return by_key, errors


def reference_errors(
    ref: dict[str, Any], record_id: str, claim_id: str, reference_kind: str,
    registry_row: dict[str, Any], reference_registry: dict[str, dict[str, Any]],
) -> list[str]:
    """Validate identity, per-reference observations, and any nonblank archive hash."""
    source_id = str(ref.get("source_id", ""))
    key = reference_key(record_id, claim_id, reference_kind, source_id)
    expected = reference_registry.get(key)
    if expected is None:
        return [f"reference_missing_from_phase4_2_8_registry:{key}"]
    errors: list[str] = []
    stable_pairs = (
        ("title", "title"),
        ("provider_or_author", "author_or_provider"),
        ("uri", "url"),
        ("source_type", "source_type"),
        ("published_at_utc", "published_at_utc"),
        ("registry_status", "status"),
    )
    identity = expected.get("historical_source_identity", {})
    for field, historical_field in stable_pairs:
        if ref.get(field) != registry_row.get(historical_field):
            errors.append(f"historical_source_identity_mismatch:{source_id}:{field}")
        if identity.get(field) != registry_row.get(historical_field):
            errors.append(f"reference_registry_historical_identity_mismatch:{key}:{field}")
    metadata = expected.get("reference_metadata", {})
    field_pairs = (
        ("title", "title"), ("uri", "uri"), ("archive_hash", "archive_hash"),
        ("retrieved_at_utc", "retrieved_at_utc"), ("quality_notes", "quality_notes"),
        ("registry_status", "registry_status"), ("registry_claim_scope", "registry_claim_scope"),
        ("claim_locator", "claim_locator"), ("support_verdict", "support_verdict"),
    )
    for actual_field, expected_field in field_pairs:
        if ref.get(actual_field) != metadata.get(expected_field):
            errors.append(f"reference_registry_mismatch:{key}:{actual_field}")
    archive_hash = ref.get("archive_hash")
    if archive_hash:
        lineage = expected.get("artifact_lineage", {})
        path_text = lineage.get("record_archive_artifact_path")
        expected_digest = lineage.get("record_archive_artifact_sha256")
        if not isinstance(path_text, str) or not path_text or not isinstance(expected_digest, str) or not expected_digest:
            errors.append(f"archive_hash_has_no_retained_artifact_lineage:{key}")
        else:
            artifact_path = ROOT / path_text
            try:
                actual_digest = hashlib.sha256(artifact_path.read_bytes()).hexdigest()
            except OSError:
                actual_digest = ""
            if archive_hash != f"sha256:{expected_digest}" or actual_digest != expected_digest:
                errors.append(f"archive_hash_not_verified_against_retained_bytes:{key}")
    return errors


def archive_reference_errors(
    ref: dict[str, Any], record_id: str, claim_id: str, reference_kind: str,
    reference_registry: dict[str, dict[str, Any]],
) -> list[str]:
    """Narrow check for consistency-validator callers."""
    key = reference_key(record_id, claim_id, reference_kind, str(ref.get("source_id", "")))
    expected = reference_registry.get(key)
    if expected is None:
        return [f"reference_missing_from_phase4_2_8_registry:{key}"]
    metadata = expected.get("reference_metadata", {})
    if ref.get("archive_hash") != metadata.get("archive_hash"):
        return [f"reference_registry_mismatch:{key}:archive_hash"]
    if ref.get("archive_hash"):
        lineage = expected.get("artifact_lineage", {})
        path_text = lineage.get("record_archive_artifact_path")
        digest = lineage.get("record_archive_artifact_sha256")
        if not path_text or not digest:
            return [f"archive_hash_has_no_retained_artifact_lineage:{key}"]
        try:
            actual = hashlib.sha256((ROOT / path_text).read_bytes()).hexdigest()
        except OSError:
            actual = ""
        if ref.get("archive_hash") != f"sha256:{digest}" or actual != digest:
            return [f"archive_hash_not_verified_against_retained_bytes:{key}"]
    return []
