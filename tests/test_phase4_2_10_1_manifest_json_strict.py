"""Focused Phase 4.2.10.1 audit-manifest duplicate-key regression tests.

The Phase 4.2.9 manifest is historical evidence and must remain byte-identical.
The strict parser is exercised against it (expected rejection) and against the
non-destructive corrected derivative (expected acceptance).
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import unittest

PROJECT = Path(__file__).resolve().parents[1]
ORIGINAL = PROJECT / "phase4.2/provenance/phase4.2.9/proposed_record_corrections.json"
DERIVATIVE = PROJECT / "phase4.2/provenance/phase4.2.10.1/phase4.2.9_proposed_record_corrections.corrected.json"
ORIGINAL_SHA256 = "eabd21bd1c3177c3987937258a41bd5eed0627e756a8a14257a8a7363b64f9bc"
DUPLICATE_POINTER = "/corrections/1/expected_validator_effect"
RETAINED_RC03_VALUE = (
    "The example's counterexample-only wording is explicitly classified; RC-03 removed without "
    "changing the validator rule. The minimal label insertion passed the consistency CLI in a "
    "disposable copy."
)


class _ObjectPairs:
    def __init__(self, pairs: list[tuple[str, object]]) -> None:
        self.pairs = pairs


class DuplicateJSONKeyError(ValueError):
    def __init__(self, pointer: str, key: str) -> None:
        self.pointer = pointer
        self.key = key
        super().__init__(f"duplicate JSON key {key!r} at {pointer or '/'}")


def _pointer_child(parent: str, key: str | int) -> str:
    escaped = str(key).replace("~", "~0").replace("/", "~1")
    return f"{parent}/{escaped}"


def _materialize(node: object, pointer: str = "") -> object:
    if isinstance(node, _ObjectPairs):
        result: dict[str, object] = {}
        for key, value in node.pairs:
            child = _pointer_child(pointer, key)
            if key in result:
                raise DuplicateJSONKeyError(child, key)
            result[key] = _materialize(value, child)
        return result
    if isinstance(node, list):
        return [_materialize(value, _pointer_child(pointer, index)) for index, value in enumerate(node)]
    return node


def strict_json_loads(raw: str) -> object:
    """Parse JSON while rejecting duplicate object keys at any nesting level."""
    return _materialize(json.loads(raw, object_pairs_hook=_ObjectPairs))


class AuditManifestDuplicateKeyTests(unittest.TestCase):
    def test_strict_parser_rejects_generic_duplicate_key(self) -> None:
        with self.assertRaises(DuplicateJSONKeyError) as caught:
            strict_json_loads('{"value": 1, "value": 2}')
        self.assertEqual(caught.exception.pointer, "/value")

    def test_historical_manifest_is_byte_pinned_and_rejected_at_exact_pointer(self) -> None:
        raw = ORIGINAL.read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), ORIGINAL_SHA256)
        self.assertEqual(len(raw), 6320)
        with self.assertRaises(DuplicateJSONKeyError) as caught:
            strict_json_loads(raw.decode("utf-8"))
        self.assertEqual(caught.exception.pointer, DUPLICATE_POINTER)

    def test_standard_project_reproduction_parser_keeps_later_value(self) -> None:
        parsed = json.loads(ORIGINAL.read_text(encoding="utf-8"))
        self.assertEqual(parsed["corrections"][1]["expected_validator_effect"], RETAINED_RC03_VALUE)

    def test_corrected_derivative_strictly_parses_with_one_effect_per_correction(self) -> None:
        parsed = strict_json_loads(DERIVATIVE.read_text(encoding="utf-8"))
        self.assertIsInstance(parsed, dict)
        corrections = parsed["corrections"]
        self.assertEqual(len(corrections), 2)
        self.assertEqual([item["record_id"] for item in corrections], ["K-P4-001", "K-P4-003"])
        for item in corrections:
            self.assertEqual(sum(key == "expected_validator_effect" for key in item), 1)
        self.assertEqual(corrections[1]["expected_validator_effect"], RETAINED_RC03_VALUE)


if __name__ == "__main__":
    unittest.main(verbosity=2)
