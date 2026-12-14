#!/usr/bin/env python3
"""JSON Schema-only validation for the Phase 4.2 canonical records."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
PHASE = ROOT / "phase4.2"
SCHEMA_PATH = PHASE / "schema" / "knowledge-record.schema.json"
RECORDS_DIR = PHASE / "migration" / "records"


def main() -> int:
    try:
        from jsonschema import Draft202012Validator, FormatChecker
    except ImportError as exc:
        raise SystemExit("jsonschema 4.x is required: install jsonschema>=4,<5") from exc

    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    record_paths = sorted(RECORDS_DIR.glob("K-P4-*.json"))
    errors: list[str] = []
    for path in record_paths:
        instance: Any = json.loads(path.read_text(encoding="utf-8"))
        for error in validator.iter_errors(instance):
            errors.append(f"{path.name}: {error.message} at {list(error.absolute_path)}")

    result = {
        "validation_layer": "JSON Schema only",
        "schema_draft": "2020-12",
        "schema_file_valid": True,
        "records_checked": len(record_paths),
        "status": "PASS" if not errors and len(record_paths) == 13 else "FAIL",
        "errors": errors,
        "not_tested_here": [
            "cross-record or source-registry semantics",
            "migration round-trip or losslessness",
            "claim correctness or source support",
            "conceptual test validity",
            "market-data or trading performance",
        ],
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
