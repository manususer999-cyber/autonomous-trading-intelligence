#!/usr/bin/env python3
"""Validate Phase 4 draft records, provenance links and graph references.

This checks repository integrity only. It does not approve knowledge or validate a trading edge.
"""
from __future__ import annotations
import csv
import hashlib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "01_KNOWLEDGE/knowledge_index.csv"
SOURCES = ROOT / "04_RESEARCH/source_registry.csv"
EDGES = ROOT / "05_KNOWLEDGE_GRAPH/edges.csv"
RECORD = ROOT / "01_KNOWLEDGE/core_principles/phase4_knowledge_core_drafts.md"
SOURCE_NOTES = ROOT / "04_RESEARCH/research_reports/phase4_source_evidence.md"
REQUIRED_SECTIONS = [
    "التعريف", "المصدر والموضع", "ما يجيزه", "ما لا يجيزه",
    "شروط التطبيق والاستثناءات", "مثال ومثال مضاد", "العلاقات والتعارضات",
    "قوة الدليل وحدوده",
]


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def main() -> int:
    errors: list[str] = []
    if not all(p.is_file() for p in [INDEX, SOURCES, EDGES, RECORD, SOURCE_NOTES]):
        print("FAIL: missing required Phase 4 artifact")
        return 1
    index = [r for r in read_csv(INDEX) if r["knowledge_id"].startswith("K-P4-")]
    sources = read_csv(SOURCES)
    edges = [r for r in read_csv(EDGES) if r["edge_id"].startswith("E-P4-")]
    source_ids = {r["source_id"] for r in sources}
    concept_ids = {r["knowledge_id"] for r in index}
    if len(concept_ids) != len(index):
        errors.append("Duplicate Phase 4 knowledge_id")
    if not index:
        errors.append("No Phase 4 records found")
    for row in index:
        if row["verification_status"] != "DRAFT" or row["knowledge_layer"] != "ORGANIZED_KNOWLEDGE":
            errors.append(f"Non-draft/non-organized record: {row['knowledge_id']}")
        if not (ROOT / row["record_path"]).is_file():
            errors.append(f"Missing record path: {row['knowledge_id']} -> {row['record_path']}")
        missing = [sid for sid in row["source_ids"].split(";") if sid and sid not in source_ids]
        if missing:
            errors.append(f"Unknown source IDs in {row['knowledge_id']}: {missing}")
    for row in sources:
        if row["source_id"].startswith("S-P4-") and row["status"] != "DRAFT":
            errors.append(f"Phase 4 source not labeled DRAFT: {row['source_id']}")
    record_text = RECORD.read_text(encoding="utf-8")
    headings = re.findall(r"^## (K-P4-\d+) — (.+)$", record_text, flags=re.M)
    if {x[0] for x in headings} != concept_ids:
        errors.append("Index IDs do not match detailed record headings")
    for record_id, _ in headings:
        match = re.search(rf"(?ms)^## {re.escape(record_id)} —.*?(?=^## K-P4-|\Z)", record_text)
        body = match.group(0) if match else ""
        for label in REQUIRED_SECTIONS:
            if label not in body:
                errors.append(f"{record_id} missing required section label: {label}")
    for row in edges:
        for endpoint in (row["from_id"], row["to_id"]):
            if endpoint.startswith("K-P4-") and endpoint not in concept_ids:
                errors.append(f"Unknown Phase 4 edge endpoint {endpoint} in {row['edge_id']}")
        missing = [sid for sid in row["source_ids"].split(";") if sid and sid not in source_ids]
        if missing:
            errors.append(f"Unknown source IDs in {row['edge_id']}: {missing}")
    digest = hashlib.sha256(SOURCE_NOTES.read_bytes()).hexdigest()
    expected_hash = "sha256:" + digest
    for row in sources:
        if row["source_id"].startswith("S-P4-") and row["archive_hash"] != expected_hash:
            errors.append(f"Source-note fingerprint mismatch for {row['source_id']}")
    if not any("Hash covers local phase4_source_evidence.md note, not upstream source bytes" in r["quality_notes"] for r in sources if r["source_id"].startswith("S-P4-")):
        errors.append("Source hash scope is not disclosed")
    if errors:
        print("Phase 4 validation FAILED:")
        for error in errors:
            print("- " + error)
        return 1
    print("Phase 4 draft integrity PASSED")
    print(f"Draft concepts: {len(index)}; source records: {sum(r['source_id'].startswith('S-P4-') for r in sources)}; graph edges: {len(edges)}")
    print(f"Local source-note SHA-256: {digest}")
    print("No record is APPROVED or operational; this is not a market-performance test.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
