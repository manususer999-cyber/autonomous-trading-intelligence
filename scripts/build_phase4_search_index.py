#!/usr/bin/env python3
"""Populate inspectable weighted-search fields in the Phase 4 knowledge index.

This builds retrieval text only. It does not change knowledge status or approval.
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "01_KNOWLEDGE/knowledge_index.csv"
ALIASES = ROOT / "01_KNOWLEDGE/search_aliases.csv"
RECORD = ROOT / "01_KNOWLEDGE/core_principles/phase4_knowledge_core_drafts.md"
SEARCH_FIELDS = [
    "search_title",
    "search_tags",
    "search_definition",
    "search_application_conditions",
    "search_limitations",
    "search_examples",
]


def load_aliases(path: Path) -> dict[str, list[str]]:
    aliases: dict[str, list[str]] = {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            kid = row["knowledge_id"].strip()
            alias = row["alias"].strip()
            if not kid or not alias:
                raise ValueError("Alias rows require knowledge_id and alias")
            aliases.setdefault(kid, []).append(alias)
    return aliases


def extract_card(text: str, knowledge_id: str) -> str:
    match = re.search(
        rf"(?ms)^## {re.escape(knowledge_id)}\s+—.*?(?=^## K-P4-|\Z)", text
    )
    if not match:
        raise ValueError(f"No detailed card found for {knowledge_id}")
    return match.group(0)


def extract_section(card: str, label_pattern: str) -> str:
    match = re.search(
        rf"(?ms)^\*\*{label_pattern}[^*]*:\*\*\s*(.*?)(?=^\*\*|^## K-P4-|\Z)",
        card,
    )
    if not match:
        raise ValueError(f"Missing search source section for pattern: {label_pattern}")
    return " ".join(line.strip() for line in match.group(1).splitlines()).strip()


def unique_terms(values: list[str]) -> str:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        value = value.strip()
        key = value.casefold()
        if value and key not in seen:
            seen.add(key)
            result.append(value)
    return "; ".join(result)


def build(check_only: bool = False) -> int:
    with INDEX.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        original_fields = list(reader.fieldnames or [])
        rows = list(reader)
    if not original_fields or "knowledge_id" not in original_fields:
        raise ValueError("knowledge_index.csv has no knowledge_id column")

    aliases = load_aliases(ALIASES)
    record_text = RECORD.read_text(encoding="utf-8")
    known_ids = {row["knowledge_id"] for row in rows}
    unknown = sorted(set(aliases) - known_ids)
    if unknown:
        raise ValueError(f"Aliases reference unknown knowledge IDs: {unknown}")

    fields = original_fields + [field for field in SEARCH_FIELDS if field not in original_fields]
    changed: list[str] = []
    for row in rows:
        kid = row["knowledge_id"]
        card = extract_card(record_text, kid)
        tags = [tag.strip() for tag in row.get("concept_tags", "").split(";") if tag.strip()]
        tags.extend(aliases.get(kid, []))
        values = {
            "search_title": row.get("title", "").strip(),
            "search_tags": unique_terms(tags),
            "search_definition": extract_section(card, r"التعريف"),
            "search_application_conditions": extract_section(card, r"شروط التطبيق والاستثناءات"),
            "search_limitations": extract_section(card, r"ما لا يجيزه"),
            "search_examples": extract_section(card, r"مثال ومثال مضاد"),
        }
        for field, value in values.items():
            if not value:
                raise ValueError(f"Empty search field {field} for {kid}")
            if row.get(field, "") != value:
                changed.append(f"{kid}:{field}")
            row[field] = value

    if check_only:
        if changed:
            print("Search index is stale:")
            for item in changed:
                print("- " + item)
            return 1
        print(f"Search index is current: {len(rows)} records, {len(SEARCH_FIELDS)} fields")
        return 0

    with INDEX.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"Built search fields for {len(rows)} indexed records; knowledge statuses unchanged")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="verify fields without writing")
    args = parser.parse_args()
    try:
        return build(check_only=args.check)
    except (OSError, ValueError, KeyError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
