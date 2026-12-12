#!/usr/bin/env python3
"""Validate frozen schema snapshots only; does not read/write knowledge records."""
from __future__ import annotations
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SNAP = ROOT / "schema_snapshots"


def header(path: Path) -> list[str]:
    with path.open(newline="", encoding="utf-8") as f:
        return next(csv.reader(f))


def main() -> None:
    p2 = header(SNAP / "PR2/knowledge_index.csv")
    p7 = header(SNAP / "PR7/knowledge_index.csv")
    p8 = header(SNAP / "PR8/knowledge_index_header.csv")
    p2_config = (SNAP / "PR2/PROJECT_CONFIG.yaml").read_text(encoding="utf-8")
    p2_lifecycle = (SNAP / "PR2/knowledge_lifecycle.md").read_text(encoding="utf-8")
    p7_lifecycle = (SNAP / "PR7/knowledge_lifecycle.md").read_text(encoding="utf-8")

    # Transcription of the fields explicitly required by PR2's schema prose,
    # including grouped fields in its final bullets.
    required = [
        "knowledge_id", "title", "claim_type", "claim", "knowledge_layer",
        "verification_status", "school", "concept_tags", "scope",
        "conditions_and_invalidation", "evidence_grade", "source_ids",
        "related_ids", "contradiction_ids", "case_ids", "experiment_ids",
        "created_at_utc", "last_reviewed_at_utc", "version", "review_owner_or_pr",
    ]
    states2_block = p2_config.split("knowledge_states:\n", 1)[1].split("required_provenance:", 1)[0]
    states2 = re.findall(r"^  - ([A-Z_]+)$", states2_block, flags=re.M)
    states7 = re.findall(r"^- `([A-Z_]+)`:", p7_lifecycle, flags=re.M)
    layers2 = re.findall(r"^\| (`?[A-Z_]+`?) \|", p2_lifecycle, flags=re.M)
    layers2 = [x.strip("`") for x in layers2]

    result = {
        "purpose": "Structural comparison only; no knowledge records or sample rows are created or evaluated.",
        "header_counts": {"PR2": len(p2), "PR7": len(p7), "PR8_context": len(p8)},
        "headers": {"PR2": p2, "PR7": p7, "PR8_context": p8},
        "pr2_documented_required_fields": required,
        "pr2_required_fields_missing_from_csv": [x for x in required if x not in p2],
        "pr2_statuses_from_config": states2,
        "pr7_statuses_from_lifecycle": states7,
        "statuses_only_pr2": sorted(set(states2) - set(states7)),
        "statuses_only_pr7": sorted(set(states7) - set(states2)),
        "pr2_layers_from_lifecycle": layers2,
        "pr7_layer_field_present": "knowledge_layer" in p7,
        "pr2_multi_source_field": "source_ids" in p2,
        "pr7_single_source_field": "source_id" in p7,
        "pr2_fields_absent_from_pr7": [x for x in p2 if x not in p7],
        "pr7_fields_absent_from_pr2": [x for x in p7 if x not in p2],
        "warning": "Field-name overlap does not prove semantic equivalence. Any mapping must be explicit and preserve cardinality, provenance, lifecycle state, and review history.",
    }
    assert result["header_counts"] == {"PR2": 20, "PR7": 35, "PR8_context": 26}
    assert {"claim", "version", "review_owner_or_pr", "conditions_and_invalidation"}.issubset(result["pr2_required_fields_missing_from_csv"])
    assert result["statuses_only_pr2"] == ["RAW_SOURCE", "SUPERSEDED", "VALIDATED_CANDIDATE"]
    assert result["statuses_only_pr7"] == ["CONFLICTED"]
    assert result["pr2_multi_source_field"] and result["pr7_single_source_field"]
    out = ROOT / "schema_compatibility_results.json"
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": "PASS", "result": str(out.relative_to(ROOT)), "header_counts": result["header_counts"], "pr2_required_missing": result["pr2_required_fields_missing_from_csv"], "statuses_only_pr2": result["statuses_only_pr2"], "statuses_only_pr7": result["statuses_only_pr7"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
