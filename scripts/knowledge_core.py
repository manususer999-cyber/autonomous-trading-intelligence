"""Pure, deterministic fail-closed retrieval filters for canonical knowledge rows."""

from __future__ import annotations

from typing import Any

APPROVED = "APPROVED"
OPERATIONAL = "OPERATIONAL_KNOWLEDGE"
REQUIRED_PROVENANCE = (
    "source_id",
    "source_uri",
    "source_locator",
    "source_snapshot_path",
    "source_line_start",
    "source_line_end",
    "source_sha256",
    "record_path",
    "approval_reference",
    "approved_by",
    "approved_at_utc",
    "approval_commit",
)


def split_pipe(value: str | None) -> set[str]:
    return {part.strip().casefold() for part in (value or "").split("|") if part.strip()}


def _scope_reasons(field: str, allowed_raw: str, packet_value: Any) -> list[str]:
    allowed = split_pipe(allowed_raw)
    if not allowed or "*" in allowed:
        return []
    if packet_value is None or packet_value == "" or packet_value == []:
        return [f"missing_scope_field:{field}"]
    values = packet_value if isinstance(packet_value, list) else [packet_value]
    actual = {str(value).strip().casefold() for value in values if str(value).strip()}
    if not actual.intersection(allowed):
        return [f"scope_mismatch:{field}"]
    return []


def evaluate_record(row: dict[str, str], packet: dict[str, Any]) -> tuple[bool, list[str], list[str]]:
    """Return eligible, reasons, and exact retrieval terms matched.

    A record is never considered applicable merely because its text sounds similar.
    It must be APPROVED, operational, in-scope, feature-matched, and conflict-free.
    """
    reasons: list[str] = []
    packet_features = {str(item).strip().casefold() for item in packet.get("features", []) if str(item).strip()}
    retrieval_terms = split_pipe(row.get("retrieval_terms"))
    matched = sorted(packet_features.intersection(retrieval_terms))

    if row.get("status", "").strip() != APPROVED:
        reasons.append(f"status_not_approved:{row.get('status', '').strip() or 'missing'}")
    if row.get("knowledge_layer", "").strip() != OPERATIONAL:
        reasons.append("layer_not_operational")
    missing_provenance = [field for field in REQUIRED_PROVENANCE if not row.get(field, "").strip()]
    if missing_provenance:
        reasons.append("missing_provenance:" + "|".join(missing_provenance))
    if split_pipe(row.get("contradiction_ids")):
        reasons.append("linked_contradiction_requires_review")
    if not retrieval_terms or not matched:
        reasons.append("no_exact_retrieval_term_match")

    required = split_pipe(row.get("required_features"))
    missing_required = sorted(required - packet_features)
    if missing_required:
        reasons.append("missing_required_features:" + "|".join(missing_required))

    excluded_features = split_pipe(row.get("excluded_features"))
    excluded_present = sorted(excluded_features.intersection(packet_features))
    if excluded_present:
        reasons.append("excluded_features_present:" + "|".join(excluded_present))

    reasons.extend(_scope_reasons("asset", row.get("asset_scope", ""), packet.get("asset")))
    reasons.extend(_scope_reasons("market_type", row.get("market_scope", ""), packet.get("market_type")))
    reasons.extend(_scope_reasons("timeframe", row.get("timeframe_scope", ""), packet.get("timeframes")))

    return not reasons, reasons, matched


def retrieve(records: list[dict[str, str]], packet: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    selected: list[dict[str, Any]] = []
    excluded: list[dict[str, Any]] = []
    for row in records:
        eligible, reasons, matched = evaluate_record(row, packet)
        item = {
            "knowledge_id": row.get("knowledge_id", ""),
            "title": row.get("title", ""),
            "status": row.get("status", ""),
            "matched_terms": matched,
            "reasons": reasons,
            "source": {
                "source_id": row.get("source_id", ""),
                "source_uri": row.get("source_uri", ""),
                "source_locator": row.get("source_locator", ""),
                "source_snapshot_path": row.get("source_snapshot_path", ""),
                "source_line_start": row.get("source_line_start", ""),
                "source_line_end": row.get("source_line_end", ""),
                "source_sha256": row.get("source_sha256", ""),
                "record_path": row.get("record_path", ""),
            },
        }
        (selected if eligible else excluded).append(item)
    return selected, excluded
