#!/usr/bin/env python3
"""Validate the workspace's canonical knowledge index and provenance links."""

from __future__ import annotations

import argparse
import csv
import hashlib
import re
import subprocess
from datetime import datetime
from pathlib import Path

STATUSES = {"APPROVED", "DRAFT", "TESTABLE_HYPOTHESIS", "CONFLICTED", "REJECTED"}
CLAIM_TYPES = {"FACT", "INTERPRETATION", "HYPOTHESIS", "PROCEDURE"}
LAYERS = {"ORGANIZED_KNOWLEDGE", "OPERATIONAL_KNOWLEDGE"}
EVIDENCE = {"strong", "moderate", "weak", "insufficient"}
REQUIRED = {
    "knowledge_id", "title", "definition", "claim_type", "knowledge_layer", "source_id",
    "source_uri", "source_locator", "source_snapshot_path", "source_line_start", "source_line_end",
    "source_sha256", "applicability_conditions", "exclusion_conditions", "retrieval_terms",
    "required_features", "excluded_features", "asset_scope", "market_scope", "timeframe_scope",
    "evidence_strength", "evidence_rationale", "status", "related_ids", "relationship_rationale",
    "contradiction_ids", "record_path", "created_at_utc", "updated_at_utc", "version",
    "approval_reference", "approved_by", "approved_at_utc", "approval_commit", "notes",
}
OPTIONAL_WHEN_EMPTY = {"approval_reference", "approved_by", "approved_at_utc", "approval_commit", "notes", "related_ids", "contradiction_ids", "excluded_features"}


def pipe(value: str) -> set[str]:
    return {part.strip() for part in value.split("|") if part.strip()}


def valid_utc(value: str) -> bool:
    if not value:
        return False
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).tzinfo is not None
    except ValueError:
        return False


def read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    if not path.exists():
        return [], []
    with path.open(newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        return list(reader.fieldnames or []), list(reader)


def validate_root(root: Path) -> tuple[list[str], int]:
    root = root.resolve()
    index = root / "01_KNOWLEDGE/knowledge_index.csv"
    decisions = root / "01_KNOWLEDGE/knowledge_decisions.csv"
    relationships = root / "05_KNOWLEDGE_GRAPH/relationships.csv"
    contradictions = root / "05_KNOWLEDGE_GRAPH/contradictions.csv"
    errors: list[str] = []
    if not index.exists():
        return ["missing:01_KNOWLEDGE/knowledge_index.csv"], 0

    headers, rows = read_csv(index)
    missing_headers = sorted(REQUIRED - set(headers))
    if missing_headers:
        errors.append("missing_headers:" + ",".join(missing_headers))

    ids: set[str] = set()
    for line_number, row in enumerate(rows, start=2):
        kid = row.get("knowledge_id", "").strip()
        prefix = f"line_{line_number}:{kid or '<empty>'}"
        if not kid:
            errors.append(prefix + ":missing_knowledge_id")
            continue
        if kid in ids:
            errors.append(prefix + ":duplicate_knowledge_id")
        ids.add(kid)
        for field in REQUIRED - OPTIONAL_WHEN_EMPTY:
            if not row.get(field, "").strip():
                errors.append(prefix + f":missing_{field}")
        if row.get("status", "") not in STATUSES:
            errors.append(prefix + ":invalid_status")
        if row.get("claim_type", "") not in CLAIM_TYPES:
            errors.append(prefix + ":invalid_claim_type")
        if row.get("knowledge_layer", "") not in LAYERS:
            errors.append(prefix + ":invalid_knowledge_layer")
        if row.get("evidence_strength", "") not in EVIDENCE:
            errors.append(prefix + ":invalid_evidence_strength")
        for field in ("created_at_utc", "updated_at_utc"):
            if not valid_utc(row.get(field, "")):
                errors.append(prefix + f":invalid_{field}")
        try:
            start, end = int(row.get("source_line_start", "")), int(row.get("source_line_end", ""))
            if start < 1 or end < start:
                raise ValueError
        except ValueError:
            errors.append(prefix + ":invalid_source_line_range")
            start = end = 0
        raw_source_path = root / row.get("source_snapshot_path", "")
        try:
            source_path = raw_source_path.resolve()
            source_path.relative_to(root)
            inside_repo = True
        except (OSError, ValueError):
            inside_repo = False
            source_path = raw_source_path
        if not inside_repo:
            errors.append(prefix + ":source_snapshot_outside_repository")
        elif not source_path.is_file():
            errors.append(prefix + ":source_snapshot_missing")
        else:
            data = source_path.read_bytes()
            if hashlib.sha256(data).hexdigest() != row.get("source_sha256", "").strip():
                errors.append(prefix + ":source_sha256_mismatch")
            lines = source_path.read_text(encoding="utf-8", errors="replace").splitlines()
            if end and end > len(lines):
                errors.append(prefix + ":source_line_range_exceeds_file")
        record_path = (root / row.get("record_path", "")).resolve()
        try:
            record_path.relative_to(root)
            if not record_path.is_file():
                errors.append(prefix + ":record_path_missing")
        except ValueError:
            errors.append(prefix + ":record_path_outside_repository")

        if row.get("status") == "APPROVED":
            for field in ("approval_reference", "approved_by", "approved_at_utc", "approval_commit"):
                if not row.get(field, "").strip():
                    errors.append(prefix + f":approved_missing_{field}")
            if row.get("knowledge_layer") != "OPERATIONAL_KNOWLEDGE":
                errors.append(prefix + ":approved_not_operational")
            if not valid_utc(row.get("approved_at_utc", "")):
                errors.append(prefix + ":invalid_approved_at_utc")
            approval_commit = row.get("approval_commit", "").strip()
            if approval_commit:
                if not re.fullmatch(r"[0-9a-f]{40}", approval_commit):
                    errors.append(prefix + ":invalid_approval_commit")
                elif subprocess.run(["git", "cat-file", "-e", f"{approval_commit}^{{commit}}"], cwd=root, capture_output=True).returncode != 0:
                    errors.append(prefix + ":approval_commit_not_in_repository")
            # This script checks fields only; reviewer identity and decision require GitHub review.
            if pipe(row.get("contradiction_ids", "")):
                errors.append(prefix + ":approved_record_has_open_contradiction_links")

    contradiction_headers, contradiction_rows = read_csv(contradictions)
    if contradiction_rows and not {"contradiction_id", "status", "knowledge_id_a", "knowledge_id_b"}.issubset(contradiction_headers):
        errors.append("contradictions_missing_required_headers")
    contradiction_ids = {row.get("contradiction_id", "").strip() for row in contradiction_rows if row.get("contradiction_id", "").strip()}
    for row in rows:
        for related_id in pipe(row.get("related_ids", "")):
            if related_id not in ids:
                errors.append(f"{row.get('knowledge_id')}:unknown_related_id:{related_id}")
        for cid in pipe(row.get("contradiction_ids", "")):
            if cid not in contradiction_ids:
                errors.append(f"{row.get('knowledge_id')}:unknown_contradiction_id:{cid}")

    relationship_headers, relationship_rows = read_csv(relationships)
    if relationship_rows and not {"relationship_id", "from_knowledge_id", "to_knowledge_id", "relation", "status", "evidence_condition", "source_reference"}.issubset(relationship_headers):
        errors.append("relationships_missing_required_headers")
    relationship_ids: set[str] = set()
    for row in relationship_rows:
        rid = row.get("relationship_id", "").strip()
        if not rid or rid in relationship_ids:
            errors.append("relationship_missing_or_duplicate_id:" + (rid or "<empty>"))
        relationship_ids.add(rid)
        for field in ("from_knowledge_id", "to_knowledge_id"):
            if row.get(field, "") not in ids:
                errors.append(f"{rid}:unknown_{field}:{row.get(field, '')}")
        if row.get("status", "") not in STATUSES:
            errors.append(f"{rid}:invalid_status")
        if not row.get("evidence_condition", "").strip() or not row.get("source_reference", "").strip():
            errors.append(f"{rid}:missing_relationship_provenance")

    decision_headers, decision_rows = read_csv(decisions)
    if decision_rows and not {"decision_id", "knowledge_id", "from_status", "to_status", "decision_utc", "decision_by", "decision_reference", "reason", "commit_sha"}.issubset(decision_headers):
        errors.append("decisions_missing_required_headers")
    for row in decision_rows:
        did = row.get("decision_id", "")
        if row.get("knowledge_id", "") not in ids:
            errors.append("decision_unknown_knowledge_id:" + row.get("knowledge_id", ""))
        if row.get("from_status", "") not in STATUSES or row.get("to_status", "") not in STATUSES:
            errors.append("decision_invalid_status:" + did)
        if not row.get("decision_reference", "").strip() or not row.get("reason", "").strip() or not valid_utc(row.get("decision_utc", "")):
            errors.append("decision_missing_provenance:" + did)
        if row.get("to_status") == "APPROVED" and not row.get("decision_by", "").strip():
            errors.append("approval_decision_missing_reviewer:" + did)
    return errors, len(rows)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1], help="Repository root; used by synthetic validation tests")
    args = parser.parse_args()
    errors, count = validate_root(args.root)
    if errors:
        print("FAIL: knowledge validation found issues")
        for error in errors:
            print("- " + error)
        return 1
    print(f"PASS: {count} knowledge records validated; approval identity and decision references require human GitHub review.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
