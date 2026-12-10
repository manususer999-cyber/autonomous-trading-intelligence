#!/usr/bin/env python3
"""Validate repository structure and local Markdown references; this is not a market test."""
from __future__ import annotations

import csv
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

import yaml

ROOT = Path(__file__).resolve().parents[1]

REQUIRED_DIRS = [
    "00_GOVERNANCE",
    "01_KNOWLEDGE/core_principles", "01_KNOWLEDGE/market_structure",
    "01_KNOWLEDGE/price_action", "01_KNOWLEDGE/volume_analysis",
    "01_KNOWLEDGE/liquidity", "01_KNOWLEDGE/time_cycles",
    "01_KNOWLEDGE/quantitative_methods",
    "02_ANALYTICAL_SCHOOLS/elliott_wave", "02_ANALYTICAL_SCHOOLS/wyckoff",
    "02_ANALYTICAL_SCHOOLS/ict", "02_ANALYTICAL_SCHOOLS/smc",
    "02_ANALYTICAL_SCHOOLS/gann", "02_ANALYTICAL_SCHOOLS/fibonacci",
    "02_ANALYTICAL_SCHOOLS/harmonic_patterns",
    "02_ANALYTICAL_SCHOOLS/market_profile", "02_ANALYTICAL_SCHOOLS/vsa",
    "02_ANALYTICAL_SCHOOLS/auction_market_theory",
    "02_ANALYTICAL_SCHOOLS/other_methods",
    "03_EXPERT_STUDIES/video_analyses",
    "03_EXPERT_STUDIES/expert_methodologies",
    "03_EXPERT_STUDIES/comparative_studies",
    "04_RESEARCH/research_reports", "04_RESEARCH/books_and_papers",
    "05_KNOWLEDGE_GRAPH", "06_ANALYTICAL_ENGINE",
    "07_PATTERN_LIBRARY/bullish", "07_PATTERN_LIBRARY/bearish",
    "07_PATTERN_LIBRARY/reversals", "07_PATTERN_LIBRARY/continuations",
    "07_PATTERN_LIBRARY/failed_patterns",
    "08_CASE_STUDIES/historical", "08_CASE_STUDIES/live",
    "08_CASE_STUDIES/blind_chart_tests",
    "09_VALIDATION/backtesting", "09_VALIDATION/out_of_sample",
    "09_VALIDATION/performance_metrics",
    "10_FAILURE_ANALYSIS", "11_LEARNING_SYSTEM",
    "12_REPORTS/weekly_intelligence_report",
    "12_REPORTS/monthly_evolution_report",
]

REQUIRED_FILES = [
    "README.md", "MASTER_SYSTEM.md", "PROJECT_CONFIG.yaml", "CHANGELOG.md",
    "00_GOVERNANCE/approval_policy.md", "00_GOVERNANCE/evidence_standards.md",
    "00_GOVERNANCE/source_quality.md", "00_GOVERNANCE/versioning_policy.md",
    "00_GOVERNANCE/knowledge_lifecycle.md",
    "01_KNOWLEDGE/knowledge_record_schema.md", "01_KNOWLEDGE/knowledge_index.csv",
    "01_KNOWLEDGE/search_aliases.csv",
    "03_EXPERT_STUDIES/intake_protocol.md",
    "04_RESEARCH/research_protocol.md", "04_RESEARCH/source_registry.csv",
    "05_KNOWLEDGE_GRAPH/graph_protocol.md", "05_KNOWLEDGE_GRAPH/edges.csv",
    "06_ANALYTICAL_ENGINE/master_framework.md",
    "09_VALIDATION/test_protocol.md",
    "09_VALIDATION/experiment_preregistration_template.md",
    "09_VALIDATION/backtesting/backtest_report_template.md",
    "09_VALIDATION/validation_results.csv",
    "11_LEARNING_SYSTEM/learning_protocol.md",
    "11_LEARNING_SYSTEM/knowledge_update_protocol.md",
    "11_LEARNING_SYSTEM/retrieval_protocol.md",
    "12_REPORTS/research_report_template.md",
    "12_REPORTS/learning_update_template.md",
    "12_REPORTS/validation_report_template.md",
    "requirements-dev.txt", "scripts/validate_repository.py",
    ".github/workflows/knowledge-validation.yml",
]

CSV_HEADERS = {
    "04_RESEARCH/source_registry.csv": [
        "source_id", "title", "author_or_provider", "url", "source_type",
        "published_at_utc", "retrieved_at_utc", "claim_scope", "archive_hash",
        "quality_notes", "status",
    ],
    "01_KNOWLEDGE/knowledge_index.csv": [
        "knowledge_id", "title", "claim_type", "knowledge_layer", "school",
        "concept_tags", "asset_or_domain", "market_scope", "timeframe_scope",
        "verification_status", "evidence_grade", "source_ids", "related_ids",
        "contradiction_ids", "case_ids", "experiment_ids", "record_path",
        "created_at_utc", "last_reviewed_at_utc", "notes", "search_title",
        "search_tags", "search_definition", "search_application_conditions",
        "search_limitations", "search_examples",
    ],
    "01_KNOWLEDGE/search_aliases.csv": [
        "knowledge_id", "alias", "language", "alias_type", "notes",
    ],
    "05_KNOWLEDGE_GRAPH/edges.csv": [
        "edge_id", "from_id", "from_type", "relation", "to_id", "to_type",
        "scope", "source_ids", "evidence_path", "status", "created_at_utc", "notes",
    ],
    "09_VALIDATION/validation_results.csv": [
        "run_id", "hypothesis_id", "asset_universe", "timeframe", "data_cutoff_utc",
        "train_window", "validation_window", "out_of_sample_window", "n_events",
        "baseline", "fees_slippage_model", "metric_name", "metric_value",
        "uncertainty", "limitations", "artifact_uri", "review_status",
    ],
}

LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+[^)]*)?\)")
FENCE_RE = re.compile(r"```.*?```", re.DOTALL)


def heading_slugs(markdown: str) -> set[str]:
    slugs: set[str] = set()
    counts: dict[str, int] = {}
    for line in markdown.splitlines():
        if not re.match(r"^#{1,6}\s+", line):
            continue
        title = re.sub(r"^#{1,6}\s+", "", line).strip()
        title = title.replace("`", "")
        base = re.sub(r"[^\w\- ]", "", title, flags=re.UNICODE).lower().strip()
        base = re.sub(r"\s+", "-", base)
        n = counts.get(base, 0)
        counts[base] = n + 1
        slugs.add(base if n == 0 else f"{base}-{n}")
    return slugs


def check_structure(errors: list[str]) -> tuple[int, int]:
    for rel in REQUIRED_DIRS:
        if not (ROOT / rel).is_dir():
            errors.append(f"Missing directory: {rel}")
    for rel in REQUIRED_FILES:
        if not (ROOT / rel).is_file():
            errors.append(f"Missing file: {rel}")
    return len(REQUIRED_DIRS), len(REQUIRED_FILES)


def check_yaml(errors: list[str]) -> None:
    path = ROOT / "PROJECT_CONFIG.yaml"
    try:
        config = yaml.safe_load(path.read_text(encoding="utf-8"))
    except Exception as exc:  # Parse error should be actionable, not a traceback.
        errors.append(f"Invalid PROJECT_CONFIG.yaml: {exc}")
        return
    if not isinstance(config, dict):
        errors.append("PROJECT_CONFIG.yaml must contain a mapping at the root")
        return
    if config.get("project", {}).get("name") != "autonomous-trading-intelligence":
        errors.append("PROJECT_CONFIG.yaml has an unexpected project.name")
    if config.get("repository", {}).get("default_branch") != "main":
        errors.append("PROJECT_CONFIG.yaml must keep main as default_branch")
    expected_states = {
        "RAW_SOURCE", "DRAFT", "TESTABLE_HYPOTHESIS", "VALIDATED_CANDIDATE",
        "APPROVED", "REJECTED", "SUPERSEDED",
    }
    if set(config.get("knowledge_states", [])) != expected_states:
        errors.append("PROJECT_CONFIG.yaml knowledge_states do not match the lifecycle protocol")
    if config.get("research_policy", {}).get("automatic_trade_execution") is not False:
        errors.append("Automatic trade execution must remain disabled")


def check_csv(errors: list[str]) -> int:
    rows_seen = 0
    for rel, expected in CSV_HEADERS.items():
        path = ROOT / rel
        try:
            with path.open("r", encoding="utf-8-sig", newline="") as stream:
                reader = csv.DictReader(stream)
                if reader.fieldnames != expected:
                    errors.append(f"Unexpected CSV header in {rel}: {reader.fieldnames}")
                    continue
                for line_number, row in enumerate(reader, start=2):
                    rows_seen += 1
                    if None in row:
                        errors.append(f"Malformed CSV row in {rel}:{line_number}")
        except Exception as exc:
            errors.append(f"Cannot read CSV {rel}: {exc}")
    return rows_seen


def check_alias_integrity(errors: list[str]) -> None:
    index_path = ROOT / "01_KNOWLEDGE/knowledge_index.csv"
    alias_path = ROOT / "01_KNOWLEDGE/search_aliases.csv"
    try:
        with index_path.open("r", encoding="utf-8-sig", newline="") as stream:
            known_ids = {row["knowledge_id"] for row in csv.DictReader(stream)}
        with alias_path.open("r", encoding="utf-8-sig", newline="") as stream:
            for line_number, row in enumerate(csv.DictReader(stream), start=2):
                if row["knowledge_id"] not in known_ids:
                    errors.append(f"Alias references unknown knowledge ID in {alias_path.relative_to(ROOT)}:{line_number}")
                if not row["alias"].strip() or row["language"] not in {"en", "ar"}:
                    errors.append(f"Invalid alias or language in {alias_path.relative_to(ROOT)}:{line_number}")
    except (OSError, KeyError) as exc:
        errors.append(f"Cannot validate alias references: {exc}")


def check_markdown_links(errors: list[str]) -> int:
    checked = 0
    for markdown_path in ROOT.rglob("*.md"):
        if any(part in {".git", ".venv", "venv"} for part in markdown_path.parts):
            continue
        raw = markdown_path.read_text(encoding="utf-8")
        text = FENCE_RE.sub("", raw)
        for match in LINK_RE.finditer(text):
            raw_target = match.group(1).strip("<>\"'")
            parsed = urlsplit(raw_target)
            if parsed.scheme or parsed.netloc or raw_target.startswith("//"):
                continue
            checked += 1
            relative_path = unquote(parsed.path)
            target = (markdown_path.parent / relative_path).resolve() if relative_path else markdown_path.resolve()
            if not target.exists():
                errors.append(f"Broken local link in {markdown_path.relative_to(ROOT)}: {raw_target}")
                continue
            if parsed.fragment and target.is_file() and target.suffix.lower() == ".md":
                target_text = target.read_text(encoding="utf-8")
                if unquote(parsed.fragment) not in heading_slugs(target_text):
                    errors.append(f"Broken heading anchor in {markdown_path.relative_to(ROOT)}: {raw_target}")
    return checked


def main() -> int:
    errors: list[str] = []
    directory_count, file_count = check_structure(errors)
    check_yaml(errors)
    csv_rows = check_csv(errors)
    check_alias_integrity(errors)
    markdown_links = check_markdown_links(errors)
    if errors:
        print("Repository validation FAILED:")
        for error in errors:
            print(f"- {error}")
        return 1
    print("Repository validation PASSED")
    print(f"Required directories checked: {directory_count}")
    print(f"Required files checked: {file_count}")
    print(f"Local Markdown links checked: {markdown_links}")
    print(f"CSV data rows currently present: {csv_rows} (zero is valid for empty registries/templates)")
    print("This is a structure/metadata check, not an analytical or backtest validation.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
