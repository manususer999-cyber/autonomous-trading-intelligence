#!/usr/bin/env python3
"""Fail-closed validation for the proposed Phase 4.2 canonical migration.

Validates fixed local PR snapshots, JSON Schema conformance, record/source
round-trips, claim-level provenance, mapping coverage, and non-approval invariants.
Does not judge independent content review or conceptual-test validity.
Does not contact GitHub and never changes knowledge status.
"""
from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
PHASE = ROOT / "phase4.2"
MIGRATION = PHASE / "migration"
FIXTURES = MIGRATION / "fixtures"
RECORDS = MIGRATION / "records"
SCHEMA_PATH = PHASE / "schema" / "knowledge-record.schema.json"
REVIEWER = PHASE / "provenance" / "reviewer"
EXPECTED_RANKS = {
    "K-P4-013": 1,
    "K-P4-006": 2,
    "K-P4-009": 3,
    "K-P4-011": 4,
    "K-P4-012": 5,
}
EXPECTED_COUNTS = {"PR2": (20, 0), "PR7": (35, 0), "PR8": (26, 13), "PR8_SOURCE_REGISTRY": (11, 19)}
SOURCE_LABEL_PATTERN = re.compile(r"(?P<source_id>S-P4-\d{2}): (?P<reason>\S(?:.*\S)?)")


def read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames is None:
            raise ValueError(f"missing header: {path}")
        rows = list(reader)
        return list(reader.fieldnames), rows


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def validate_unresolved_source_labels(record_id: str, claim: dict[str, Any],
                                      source_by_id: dict[str, dict[str, str]]) -> set[str]:
    labels = claim.get("unresolved_source_labels")
    require(isinstance(labels, list), f"{record_id}/{claim.get('claim_id')}: unresolved_source_labels is not a list")
    refs = claim.get("source_refs")
    require(isinstance(refs, list), f"{record_id}/{claim.get('claim_id')}: source_refs is not a list")
    ref_by_id: dict[str, dict[str, Any]] = {}
    for ref in refs:
        require(isinstance(ref, dict), f"{record_id}/{claim.get('claim_id')}: invalid source_ref")
        sid = ref.get("source_id")
        require(isinstance(sid, str) and sid not in ref_by_id,
                f"{record_id}/{claim.get('claim_id')}: missing or duplicate claim source ID {sid!r}")
        ref_by_id[sid] = ref

    label_source_ids: set[str] = set()
    seen_labels: set[str] = set()
    for label in labels:
        require(isinstance(label, str) and label == label.strip(),
                f"{record_id}/{claim.get('claim_id')}: malformed unresolved source label")
        match = SOURCE_LABEL_PATTERN.fullmatch(label)
        require(match is not None,
                f"{record_id}/{claim.get('claim_id')}: malformed unresolved source label {label!r}")
        require(label not in seen_labels,
                f"{record_id}/{claim.get('claim_id')}: duplicate unresolved source label {label!r}")
        seen_labels.add(label)
        sid = match.group("source_id")
        reason = match.group("reason")
        require(sid in source_by_id,
                f"{record_id}/{claim.get('claim_id')}: unresolved label source missing from registry {sid}")
        require(sid in ref_by_id,
                f"{record_id}/{claim.get('claim_id')}: unresolved label source missing from claim refs {sid}")
        if "archive_hash intentionally blank" in reason:
            require(not ref_by_id[sid].get("archive_hash"),
                    f"{record_id}/{claim.get('claim_id')}: label says archive_hash blank but claim ref has a hash for {sid}")
        label_source_ids.add(sid)

    for sid, ref in ref_by_id.items():
        if not ref.get("archive_hash"):
            require(sid in label_source_ids,
                    f"{record_id}/{claim.get('claim_id')}: blank archive_hash lacks unresolved label for {sid}")
    return label_source_ids


def main() -> int:
    snapshots: dict[str, tuple[list[str], list[dict[str, str]]]] = {}
    for name, filename in {
        "PR2": "pr2_index.csv",
        "PR7": "pr7_index.csv",
        "PR8": "pr8_index.csv",
        "PR8_SOURCE_REGISTRY": "pr8_source_registry.csv",
    }.items():
        snapshots[name] = read_csv(FIXTURES / filename)
        columns, rows = snapshots[name]
        expected_columns, expected_rows = EXPECTED_COUNTS[name]
        require(len(columns) == expected_columns, f"{name}: expected {expected_columns} columns, got {len(columns)}")
        require(len(rows) == expected_rows, f"{name}: expected {expected_rows} rows, got {len(rows)}")

    source_header, source_rows = snapshots["PR8_SOURCE_REGISTRY"]
    source_by_id = {row["source_id"]: row for row in source_rows}
    require(len(source_by_id) == len(source_rows), "duplicate source IDs")
    pr8_header, pr8_rows = snapshots["PR8"]
    pr8_by_id = {row["knowledge_id"]: row for row in pr8_rows}
    require(len(pr8_by_id) == len(pr8_rows), "duplicate PR8 knowledge IDs")

    schema = load_json(SCHEMA_PATH)
    try:
        from jsonschema import Draft202012Validator, FormatChecker
    except ImportError as exc:
        raise RuntimeError("jsonschema 4.x is required; install it before validation") from exc
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema, format_checker=FormatChecker())

    jsonl_records = [json.loads(line) for line in (MIGRATION / "canonical_records.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    ids = [record["knowledge_id"] for record in jsonl_records]
    require(len(ids) == 13 and len(set(ids)) == 13, "canonical JSONL must contain 13 unique records")
    require(set(ids) == set(pr8_by_id), "canonical IDs differ from actual PR8 rows")
    source_snapshot = load_json(MIGRATION / "source_registry_snapshot.json")
    require(source_snapshot["rows"] == source_rows, "source registry snapshot differs from source CSV")
    require(source_snapshot["field_order"] == source_header, "source registry column order changed")

    validation_errors: list[str] = []
    claim_ref_count = 0
    unresolved_label_count = 0
    claims_with_unresolved_labels = 0
    unresolved_source_ids: set[str] = set()
    for record in jsonl_records:
        kid = record["knowledge_id"]
        per_record = load_json(RECORDS / f"{kid}.json")
        require(per_record == record, f"JSONL/per-record mismatch: {kid}")
        validation_errors.extend(
            f"{kid}: {error.message} at {list(error.absolute_path)}"
            for error in validator.iter_errors(record)
        )
        old = pr8_by_id[kid]
        legacy = record["legacy_payloads"][0]
        require(legacy["fields"] == old, f"legacy payload value loss: {kid}")
        require(legacy["field_order"] == pr8_header, f"legacy column order loss: {kid}")
        require(record["knowledge_state"] == old["verification_status"] == "DRAFT", f"knowledge state changed: {kid}")
        require(record["approval_state"] == "PENDING", f"approval state changed: {kid}")
        require(record["knowledge_layer"] == old["knowledge_layer"] == "ORGANIZED_KNOWLEDGE", f"layer changed: {kid}")
        require(record["candidate_assessment"]["shortlist_rank"] == EXPECTED_RANKS.get(kid), f"unexpected candidate rank: {kid}")
        require(record["candidate_assessment"]["not_an_approval"] is True, f"candidate not marked non-approval: {kid}")
        require(not any(event["event_type"] == "OWNER_APPROVAL" for event in record["review_history"]), f"owner approval event exists: {kid}")
        require(len(record["claims"]) == len(load_json(REVIEWER / f"{kid}.json")["source_claims"]), f"claim count changed: {kid}")
        raw_claims = load_json(REVIEWER / f"{kid}.json")["source_claims"]
        for canonical_claim, raw_claim in zip(record["claims"], raw_claims):
            require(canonical_claim["source_claim_payload"] == raw_claim, f"raw reviewer claim altered: {kid}/{canonical_claim['claim_id']}")
            label_source_ids = validate_unresolved_source_labels(kid, canonical_claim, source_by_id)
            if canonical_claim["unresolved_source_labels"]:
                claims_with_unresolved_labels += 1
                unresolved_label_count += len(canonical_claim["unresolved_source_labels"])
                unresolved_source_ids.update(label_source_ids)
            for ref in canonical_claim["source_refs"]:
                require(ref["source_id"] in source_by_id, f"claim source missing from registry: {kid}/{ref['source_id']}")
                claim_ref_count += 1
        for ref in record["record_sources"]:
            require(ref["source_id"] in source_by_id, f"record source missing: {kid}/{ref['source_id']}")
            raw_source = source_by_id[ref["source_id"]]
            require(legacy["source_registry_rows"].count(raw_source) == 1, f"source row not preserved exactly once: {kid}/{ref['source_id']}")
        require(len(record["content_tests"]) >= 2, f"missing positive/counterexample tests: {kid}")
        require(any(test["kind"] == "POSITIVE" for test in record["content_tests"]), f"missing positive test: {kid}")
        require(any(test["kind"] == "COUNTEREXAMPLE" for test in record["content_tests"]), f"missing counterexample: {kid}")

    if validation_errors:
        raise ValueError("JSON Schema validation failed:\n" + "\n".join(validation_errors))

    mapping_header, mapping_rows = read_csv(MIGRATION / "field_mapping.csv")
    require(len(mapping_rows) == sum(len(snapshots[schema_name][0]) for schema_name in EXPECTED_COUNTS), "field mapping row count mismatch")
    for name, (columns, rows) in snapshots.items():
        mapped = [entry for entry in mapping_rows if entry["legacy_schema"] == name]
        require([entry["legacy_field"] for entry in mapped] == columns, f"field mapping does not cover/order-match {name}")
        expected_status = "NOT_EXERCISED_NO_DATA_ROWS" if name in {"PR2", "PR7"} else ("VALUE_TESTED_19_ROWS" if name == "PR8_SOURCE_REGISTRY" else "VALUE_TESTED_13_ROWS")
        require(all(entry["test_status"] == expected_status for entry in mapped), f"wrong mapping test status for {name}")

    report = load_json(MIGRATION / "migration_report.json")
    require(report["all_knowledge_states_remain_DRAFT"] is True, "migration report does not confirm DRAFT")
    require(report["all_approval_states_pending"] is True, "migration report does not confirm PENDING")
    require(report["source_reference_links_claim_level"] == claim_ref_count, "claim source link count mismatch")
    result = {
        "result": "PASS_PROVENANCE_PRESERVED_DRAFT_PENDING",
        "snapshots": {name: {"columns": len(cols), "rows": len(rows)} for name, (cols, rows) in snapshots.items()},
        "canonical_records_schema_validated": len(jsonl_records),
        "PR8_exact_row_roundtrips": len(pr8_rows),
        "source_registry_exact_rows": len(source_rows),
        "claim_level_source_links_preserved": claim_ref_count,
        "current_unresolved_source_labels": unresolved_label_count,
        "claims_with_unresolved_source_labels": claims_with_unresolved_labels,
        "unique_unresolved_source_ids": sorted(unresolved_source_ids),
        "historical_migration_report_unresolved_label_count": report["unresolved_claim_source_labels"],
        "migration_report_counter_is_historical_snapshot": True,
        "field_mapping_entries_covered_and_ordered": len(mapping_rows),
        "PR2_PR7_rows_tested": 0,
        "all_DRAFT": all(record["knowledge_state"] == "DRAFT" for record in jsonl_records),
        "all_approval_PENDING": all(record["approval_state"] == "PENDING" for record in jsonl_records),
        "schema_validation_also_run": True,
        "limitations": [
            "PR2 and PR7 have zero records, so only headers and mapping coverage were checked.",
            "The migration report's zero unresolved-label count is a pre-reconciliation snapshot; current labels are counted from canonical records and preserved as unresolved provenance.",
            "A migration PASS verifies provenance preservation and lifecycle invariants only; it does not imply approval, canonical readiness, or evidence completeness.",
            "This migration validator does not grade conceptual tests or independent content-review outcomes; those are reported separately.",
        ],
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
