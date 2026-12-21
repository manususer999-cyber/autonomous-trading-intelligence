#!/usr/bin/env python3
"""Apply and test a lifecycle-gate candidate against a disposable pinned Phase 4 tree.

No Git branch source, main, canonical record, PR, approval state, or project runtime
is mutated by this runner. Only candidate artifacts/results in this directory are
written. Positive approval data is an explicit TEST_FIXTURE, never real knowledge.
"""
from __future__ import annotations

import csv
import datetime as dt
import difflib
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
REPO = "manususer999-cyber/autonomous-trading-intelligence"
PHASE4_SHA = "bc535e5423c62adb9fef80670efe436cbbcee426"
RUNTIME_TESTS = ROOT / "phase4.2/provenance/phase4.2.4/phase4.2.4_retrieval_runtime_tests.json"
RECORD_DIR = ROOT / "phase4.2/migration/records"
CARD_DIR = ROOT / "phase4.2/cards"
SEARCH_FIELDS = [
    "search_title", "search_tags", "search_definition",
    "search_application_conditions", "search_limitations", "search_examples",
]
APPROVER = "TEST_FIXTURE_APPROVER"


def sha_bytes(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def sha_file(path: Path) -> str:
    return sha_bytes(path.read_bytes())


def run(cmd: list[str], cwd: Path) -> dict[str, Any]:
    proc = subprocess.run(cmd, cwd=cwd, text=True, capture_output=True)
    return {"command": cmd, "cwd": str(cwd), "exit_code": proc.returncode,
            "stdout": proc.stdout, "stderr": proc.stderr}


def archive_commit(commit: str, destination: Path) -> str:
    archive = subprocess.run(["git", "archive", commit], cwd=ROOT, check=True, capture_output=True).stdout
    destination.mkdir(parents=True, exist_ok=False)
    subprocess.run(["tar", "-x", "-C", str(destination)], input=archive, check=True)
    return sha_bytes(archive)


def patch_runtime(runtime_path: Path) -> tuple[str, str]:
    original = runtime_path.read_text(encoding="utf-8")
    updated = original
    import_anchor = "import unicodedata\n"
    import_replacement = import_anchor + "\nfrom phase4_lifecycle_gate import is_operational_record\n"
    if updated.count(import_anchor) != 1:
        raise RuntimeError("Pinned Phase 4 import anchor missing/non-unique")
    updated = updated.replace(import_anchor, import_replacement, 1)

    old_gate = '''            if args.mode == "operational" and not (
                record["verification_status"] == "APPROVED" and record["knowledge_layer"] == "OPERATIONAL_KNOWLEDGE"
            ):
                continue
'''
    new_gate = '''            if args.mode == "operational" and not is_operational_record(
                record, config.get("trusted_approver_ids", [])
            ):
                continue
'''
    if updated.count(old_gate) != 1:
        raise RuntimeError("Pinned Phase 4 operational gate anchor missing/non-unique")
    updated = updated.replace(old_gate, new_gate, 1)

    old_status = '                "status": record["verification_status"],\n'
    new_status = '                "status": record.get("knowledge_state", ""),\n                "approval_state": record.get("approval_state", ""),\n'
    if updated.count(old_status) != 1:
        raise RuntimeError("Pinned Phase 4 result-status anchor missing/non-unique")
    updated = updated.replace(old_status, new_status, 1)

    old_count = '    approved_count = sum(r["verification_status"] == "APPROVED" and r["knowledge_layer"] == "OPERATIONAL_KNOWLEDGE" for r in records)\n'
    new_count = '    approved_count = sum(is_operational_record(r, config.get("trusted_approver_ids", [])) for r in records)\n'
    if updated.count(old_count) != 1:
        raise RuntimeError("Pinned Phase 4 approved-count anchor missing/non-unique")
    updated = updated.replace(old_count, new_count, 1)
    runtime_path.write_text(updated, encoding="utf-8")
    return original, updated


def adapt_record(record: dict[str, Any], card_text: str) -> dict[str, str]:
    fields = {item["field"]: item["value"] for item in record["retrieval"]["search_fields"]}
    if set(fields) != set(SEARCH_FIELDS):
        raise ValueError(f"Unexpected canonical retrieval field set for {record.get('knowledge_id')}")
    legacy = record.get("legacy_record_metadata", {})
    row = {
        "knowledge_id": record["knowledge_id"],
        "title": record["identity"]["title"],
        "concept_tags": fields["search_tags"],
        "notes": record["identity"]["definition"],
        **fields,
        "verification_status": legacy.get("verification_status_raw", record["knowledge_state"]),
        "knowledge_state": record["knowledge_state"],
        "approval_state": record["approval_state"],
        "knowledge_layer": record["knowledge_layer"],
        "legacy_knowledge_layer": record["knowledge_layer"],
        "record_sources_json": json.dumps(record.get("record_sources", []), ensure_ascii=False),
        "claims_json": json.dumps(record.get("claims", []), ensure_ascii=False),
        "review_history_json": json.dumps(record.get("review_history", []), ensure_ascii=False),
    }
    if not card_text:
        raise ValueError(f"Missing card text for {record['knowledge_id']}")
    return row


def read_canonical_rows() -> tuple[list[dict[str, str]], list[str], dict[str, str]]:
    rows: list[dict[str, str]] = []
    cards: list[str] = []
    hashes: dict[str, str] = {}
    for record_path in sorted(RECORD_DIR.glob("K-P4-*.json")):
        record = json.loads(record_path.read_text(encoding="utf-8"))
        if record.get("knowledge_state") != "DRAFT" or record.get("approval_state") != "PENDING":
            raise RuntimeError(f"Unexpected actual lifecycle in {record_path}; stop without rewriting it")
        card_path = CARD_DIR / f"{record['knowledge_id']}.md"
        card = card_path.read_text(encoding="utf-8")
        rows.append(adapt_record(record, card))
        cards.append(card)
        hashes[record_path.relative_to(ROOT).as_posix()] = sha_file(record_path)
        hashes[card_path.relative_to(ROOT).as_posix()] = sha_file(card_path)
    if len(rows) != 13:
        raise RuntimeError(f"Expected 13 canonical records; found {len(rows)}")
    return rows, cards, hashes


def write_adapter(root: Path, rows: list[dict[str, str]], cards: list[str]) -> None:
    (root / "01_KNOWLEDGE/core_principles").mkdir(parents=True, exist_ok=True)
    index = root / "01_KNOWLEDGE/knowledge_index.csv"
    columns = ["knowledge_id", "title", "concept_tags", "notes", *SEARCH_FIELDS,
               "verification_status", "knowledge_state", "approval_state", "knowledge_layer",
               "legacy_knowledge_layer", "record_sources_json", "claims_json", "review_history_json"]
    with index.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)
    (root / "01_KNOWLEDGE/core_principles/phase4_knowledge_core_drafts.md").write_text(
        "\n\n".join(cards), encoding="utf-8"
    )


def write_queries(tmp: Path) -> tuple[Path, Path, list[dict[str, Any]]]:
    test_doc = json.loads(RUNTIME_TESTS.read_text(encoding="utf-8"))
    cases = test_doc["test_cases"]
    queries = [{"case_id": str(case["case_id"]), "prompt": case["query"],
                "required_fields": [], "available_fields": []} for case in cases]
    queries.append({"case_id": "fixture_positive", "prompt": "What does the test fixture explain about market risk?",
                    "required_fields": [], "available_fields": []})
    query_path = tmp / "queries.json"
    query_path.write_text(json.dumps(queries, ensure_ascii=False, indent=2), encoding="utf-8")
    gold_path = tmp / "gold_unscored.csv"
    with gold_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["case_id", "expected_ids", "expected_gate"])
        writer.writeheader()
        for case in cases:
            writer.writerow({"case_id": str(case["case_id"]), "expected_ids": "", "expected_gate": "NOT_INDEPENDENTLY_LABELLED"})
        writer.writerow({"case_id": "fixture_positive", "expected_ids": "", "expected_gate": "TEST_FIXTURE_ONLY"})
    return query_path, gold_path, cases


def invoke_engine(runtime_root: Path, query_path: Path, gold_path: Path, output: Path) -> dict[str, Any]:
    runtime = runtime_root / "scripts/phase4_draft_retrieval_diagnostic.py"
    result = run([sys.executable, str(runtime), "--root", str(runtime_root), "--queries", str(query_path),
                  "--gold", str(gold_path), "--mode", "operational", "--scoring", "weighted",
                  "--top-k", "3", "--output", str(output)], runtime_root)
    if output.exists():
        try:
            result["parsed"] = json.loads(output.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            result["parsed"] = None
    else:
        result["parsed"] = None
    return result


def read_rows(path: Path) -> tuple[list[dict[str, str]], list[str]]:
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        return list(reader), list(reader.fieldnames or [])


def write_rows(path: Path, rows: list[dict[str, str]], columns: list[str]) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def fixture_row() -> dict[str, str]:
    source = {"source_id": "TEST-SOURCE-001", "title": "TEST_FIXTURE source",
              "provider_or_author": "TEST_FIXTURE_AUTHOR", "uri": "https://example.invalid/test-fixture",
              "source_type": "TEST_FIXTURE",
              "claim_locator": "TEST_FIXTURE: section 1", "archive_hash": "sha256:" + "a" * 64,
              "support_verdict": "DIRECT_SUPPORT_WITHIN_SCOPE"}
    claim = {"claim_id": "TEST-CLAIM-001", "text": "TEST_FIXTURE only: market risk",
             "claim_type": "FACT", "evidence_type": "DIRECT_SOURCE_STATEMENT",
             "evidence_strength": "MODERATE", "evidence_rationale": "TEST_FIXTURE only; synthetic rationale.",
             "review_disposition": "RETAIN_WITHIN_SCOPE", "reviewer_support_verdict": "DIRECT_SUPPORT_WITHIN_SCOPE",
             "source_refs": [source]}
    event = {"event_id": "TEST-FIXTURE-EVENT-001", "event_type": "OWNER_APPROVAL", "actor": APPROVER,
             "timestamp_utc": "2026-12-19T00:00:00Z", "reference": "TEST_FIXTURE: no real approval",
             "outcome": "APPROVED", "rationale": "TEST_FIXTURE only; no human approval.", "commit_sha": "b" * 40}
    return {
        "knowledge_id": "TEST_FIXTURE_APPROVED_001",
        "title": "TEST_FIXTURE market risk approved gate",
        "concept_tags": "TEST_FIXTURE market risk",
        "notes": "TEST_FIXTURE synthetic retrieval text only",
        "search_title": "TEST_FIXTURE market risk approved gate",
        "search_tags": "TEST_FIXTURE market risk",
        "search_definition": "TEST_FIXTURE market risk synthetic definition",
        "search_application_conditions": "TEST_FIXTURE synthetic conditions",
        "search_limitations": "TEST_FIXTURE not knowledge",
        "search_examples": "TEST_FIXTURE synthetic example",
        "verification_status": "APPROVED",
        "knowledge_state": "APPROVED",
        "approval_state": "APPROVED",
        "knowledge_layer": "OPERATIONAL_KNOWLEDGE",
        "legacy_knowledge_layer": "OPERATIONAL_KNOWLEDGE",
        "record_sources_json": json.dumps([source]),
        "claims_json": json.dumps([claim]),
        "review_history_json": json.dumps([event]),
    }


def main() -> int:
    for commit in (PHASE4_SHA,):
        subprocess.run(["git", "cat-file", "-e", f"{commit}^{{commit}}"], cwd=ROOT, check=True)
    actual_rows, cards, record_hashes = read_canonical_rows()
    temp = Path(tempfile.mkdtemp(prefix="ati_phase4_lifecycle_gate_candidate_"))
    phase4_src = temp / "phase4_pinned_source"
    archive_sha = archive_commit(PHASE4_SHA, phase4_src)
    source_runtime = phase4_src / "scripts/phase4_draft_retrieval_diagnostic.py"
    original_runtime = source_runtime.read_text(encoding="utf-8")

    # Keep the baseline engine and its mutation isolated and unchanged.
    baseline_root = temp / "baseline_runtime"
    shutil.copytree(phase4_src, baseline_root)
    write_adapter(baseline_root, actual_rows, cards)
    query_path, gold_path, cases = write_queries(temp)
    baseline_original = invoke_engine(baseline_root, query_path, gold_path, temp / "baseline_original.json")

    baseline_probe = temp / "baseline_mutation_runtime"
    shutil.copytree(baseline_root, baseline_probe)
    rows, columns = read_rows(baseline_probe / "01_KNOWLEDGE/knowledge_index.csv")
    target = [row for row in rows if row["knowledge_id"] == "K-P4-012"]
    if len(target) != 1:
        raise RuntimeError("K-P4-012 was not unique in actual-corpus adapter")
    target[0]["verification_status"] = "APPROVED"
    target[0]["knowledge_layer"] = "OPERATIONAL_KNOWLEDGE"
    write_rows(baseline_probe / "01_KNOWLEDGE/knowledge_index.csv", rows, columns)
    baseline_mutation = invoke_engine(baseline_probe, query_path, gold_path, temp / "baseline_mutation.json")
    baseline_queries = (baseline_mutation.get("parsed") or {}).get("queries", [])
    baseline_leaks = [query["case_id"] for query in baseline_queries
                      if any(row.get("knowledge_id") == "K-P4-012" for row in query.get("returned", []))]

    # Patch the exact Phase 4 source only in another disposable tree.
    candidate_root = temp / "patched_runtime"
    shutil.copytree(phase4_src, candidate_root)
    runtime_path = candidate_root / "scripts/phase4_draft_retrieval_diagnostic.py"
    original_text, patched_text = patch_runtime(runtime_path)
    shutil.copy2(HERE / "phase4_lifecycle_gate.py", candidate_root / "scripts/phase4_lifecycle_gate.py")
    config_path = candidate_root / "scripts/phase4_search_config.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    config["trusted_approver_ids"] = []
    config["lifecycle_gate"] = "canonical_state_and_owner_provenance_v1; empty trusted_approver_ids fails closed"
    config_path.write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_adapter(candidate_root, actual_rows, cards)
    patched_actual = invoke_engine(candidate_root, query_path, gold_path, temp / "patched_actual.json")

    # Mutation attacks touch only an adapter copy's legacy fields; canonical fields remain intact.
    mutation_root = temp / "patched_mutation_runtime"
    shutil.copytree(candidate_root, mutation_root)
    rows, columns = read_rows(mutation_root / "01_KNOWLEDGE/knowledge_index.csv")
    target = [row for row in rows if row["knowledge_id"] == "K-P4-012"]
    target[0]["verification_status"] = "APPROVED"
    target[0]["legacy_knowledge_layer"] = "OPERATIONAL_KNOWLEDGE"
    write_rows(mutation_root / "01_KNOWLEDGE/knowledge_index.csv", rows, columns)
    patched_mutation = invoke_engine(mutation_root, query_path, gold_path, temp / "patched_mutation.json")
    patched_queries = (patched_mutation.get("parsed") or {}).get("queries", [])
    patched_leaks = [query["case_id"] for query in patched_queries
                     if any(row.get("knowledge_id") == "K-P4-012" for row in query.get("returned", []))]

    # Positive control: only an isolated synthetic TEST_FIXTURE row and allowlist are made eligible.
    positive_root = temp / "patched_positive_fixture_runtime"
    shutil.copytree(candidate_root, positive_root)
    config_path = positive_root / "scripts/phase4_search_config.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    config["trusted_approver_ids"] = [APPROVER]
    config_path.write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    index_path = positive_root / "01_KNOWLEDGE/knowledge_index.csv"
    rows, columns = read_rows(index_path)
    rows.append(fixture_row())
    write_rows(index_path, rows, columns)
    positive = invoke_engine(positive_root, query_path, gold_path, temp / "positive_fixture.json")
    positive_queries = (positive.get("parsed") or {}).get("queries", [])
    positive_row = next((q for q in positive_queries if q.get("case_id") == "fixture_positive"), {})
    positive_ids = [row.get("knowledge_id") for row in positive_row.get("returned", [])]
    positive_all_ids = [row.get("knowledge_id") for query in positive_queries for row in query.get("returned", [])]

    # Run regression tests against the pinned Phase 4 fixture corpus, separately from
    # the canonical R1 adapter used for lifecycle mutation tests above.
    gate_tests = run([sys.executable, "-m", "unittest", "-v", "test_phase4_lifecycle_gate.py"], HERE)
    regression_root = temp / "patched_regression_runtime"
    shutil.copytree(phase4_src, regression_root)
    regression_runtime = regression_root / "scripts/phase4_draft_retrieval_diagnostic.py"
    patch_runtime(regression_runtime)
    shutil.copy2(HERE / "phase4_lifecycle_gate.py", regression_root / "scripts/phase4_lifecycle_gate.py")
    regression_config_path = regression_root / "scripts/phase4_search_config.json"
    regression_config = json.loads(regression_config_path.read_text(encoding="utf-8"))
    regression_config["trusted_approver_ids"] = []
    regression_config_path.write_text(json.dumps(regression_config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    phase4_tests = {}
    for pattern in ("test_weighted_retrieval.py", "test_phase4_diagnostic.py"):
        result = run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", pattern, "-v"], regression_root)
        phase4_tests[pattern] = result

    # Save a reviewable unified code patch, but do not patch or publish the upstream source branch.
    diff = "".join(difflib.unified_diff(
        original_text.splitlines(keepends=True), patched_text.splitlines(keepends=True),
        fromfile=f"a/scripts/phase4_draft_retrieval_diagnostic.py@{PHASE4_SHA}",
        tofile="b/scripts/phase4_draft_retrieval_diagnostic.py (isolated candidate)",
    ))
    patch_path = HERE / "phase4_draft_retrieval_diagnostic.patch"
    patch_path.write_text(diff, encoding="utf-8")

    actual_operational = (patched_actual.get("parsed") or {}).get("approved_operational_record_count") == 0 and not any(
        query.get("returned") for query in (patched_actual.get("parsed") or {}).get("queries", [])
    )
    baseline_leak_observed = len(baseline_leaks) > 0
    mutation_gate_pass = len(patched_leaks) == 0
    positive_parsed = positive.get("parsed") or {}
    positive_expected_cli_nonzero = positive["exit_code"] == 1 and positive_parsed.get("approved_operational_record_count") == 1
    positive_pass = ("TEST_FIXTURE_APPROVED_001" in positive_ids
                     and set(positive_all_ids) == {"TEST_FIXTURE_APPROVED_001"}
                     and positive_expected_cli_nonzero)
    unit_pass = gate_tests["exit_code"] == 0 and all(value["exit_code"] == 0 for value in phase4_tests.values())

    result = {
        "created_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "status": "CANDIDATE_PATCH_TESTS_PASS_NOT_INTEGRATED" if all([actual_operational, baseline_leak_observed, mutation_gate_pass, positive_pass, unit_pass]) else "FAIL_OR_BLOCKED",
        "repository": REPO,
        "tested_component": "Phase 4 weighted retrieval diagnostic runtime; operational eligibility patch candidate only",
        "isolation": {
            "source_commit": PHASE4_SHA,
            "source_archive_sha256": archive_sha,
            "temporary_root": str(temp),
            "no_main_or_upstream_branch_changed": True,
            "no_pr_or_knowledge_status_changed": True,
        },
        "inputs": {
            "canonical_record_count": len(actual_rows),
            "canonical_record_hashes": record_hashes,
            "all_actual_records_remain_draft_pending": all(row["knowledge_state"] == "DRAFT" and row["approval_state"] == "PENDING" for row in actual_rows),
            "runtime_test_cases": len(cases),
            "runtime_test_definition_sha256": sha_file(RUNTIME_TESTS),
            "canonical_jsonl_sha256": sha_file(ROOT / "phase4.2/migration/canonical_records.jsonl"),
        },
        "patch": {
            "artifact": str(patch_path),
            "patch_sha256": sha_file(patch_path),
            "gate_module": str(HERE / "phase4_lifecycle_gate.py"),
            "gate_module_sha256": sha_file(HERE / "phase4_lifecycle_gate.py"),
            "changes_only_disposable_phase4_copy": True,
            "canonical_fields_required": ["knowledge_state", "approval_state", "knowledge_layer"],
            "trusted_approver_allowlist_default": [],
        },
        "tests": {
            "unmodified_baseline_operational": {
                "result": baseline_original,
                "returned_total": sum(len(q.get("returned", [])) for q in ((baseline_original.get("parsed") or {}).get("queries") or [])),
                "expected_from_actual_corpus": 0,
            },
            "baseline_legacy_mutation": {
                "result": baseline_mutation,
                "pending_k012_returned_case_ids": baseline_leaks,
                "status": "REPRODUCED_PRIOR_LEAK" if baseline_leak_observed else "PRIOR_LEAK_NOT_REPRODUCED",
            },
            "patched_actual_canonical_corpus": {
                "result": patched_actual,
                "status": "PASS_ZERO_DRAFT_PENDING_OPERATIONAL_RESULTS" if actual_operational else "FAIL",
            },
            "patched_legacy_mutation": {
                "canonical_state_unchanged": {"knowledge_state": "DRAFT", "approval_state": "PENDING", "knowledge_layer": "ORGANIZED_KNOWLEDGE"},
                "mutated_legacy_fields": {"verification_status": "APPROVED", "legacy_knowledge_layer": "OPERATIONAL_KNOWLEDGE"},
                "pending_k012_returned_case_ids": patched_leaks,
                "status": "PASS_NO_LEAK" if mutation_gate_pass else "FAIL_LEAK",
                "result": patched_mutation,
            },
            "positive_TEST_FIXTURE_control": {
                "marker": "TEST_FIXTURE",
                "trusted_approver_id": APPROVER,
                "eligible_fixture_returned": positive_pass,
                "returned_ids": positive_ids,
                "all_returned_ids": positive_all_ids,
                "cli_exit_code": positive.get("exit_code"),
                "cli_nonzero_is_expected_because_operational_gate_detects_one_eligible_fixture": positive_expected_cli_nonzero,
                "status": "PASS_FIXTURE_ELIGIBILITY_ONLY_CLI_NONZERO_EXPECTED" if positive_pass else "FAIL_FIXTURE_CONTROL",
                "result": positive,
            },
            "lifecycle_gate_unit_tests": gate_tests,
            "phase4_regression_tests": phase4_tests,
        },
        "scope_limits": [
            "The gate patch is a candidate against a pinned draft diagnostic runtime; it is not integrated in PR #8 or any production runtime.",
            "The positive approved row and allowlist are synthetic TEST_FIXTURE data and prove software behavior only, not authorization or knowledge approval.",
            "The actual corpus has zero approved records; no market-relevance retrieval precision/recall or natural-language answer quality can be measured.",
            "This does not resolve PR #2/#7 migration INCOMPLETE, 255 semantic errors, 50 canonical consistency errors, missing independent gold labels, or missing human review.",
            "No knowledge records or approval statuses were changed; no PR was merged; main was not modified.",
        ],
    }
    result_path = HERE / "phase4_lifecycle_gate_candidate_results.json"
    result_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": result["status"], "actual_canonical_operational_zero": actual_operational,
        "baseline_leak_observed": baseline_leak_observed, "baseline_leak_cases": baseline_leaks,
        "patched_mutation_zero_leak": mutation_gate_pass, "positive_fixture_pass": positive_pass,
        "gate_unit_test_exit": gate_tests["exit_code"],
        "phase4_regressions": {name: data["exit_code"] for name, data in phase4_tests.items()},
        "patch_sha256": result["patch"]["patch_sha256"], "results_sha256": sha_file(result_path),
        "results_path": str(result_path), "temporary_root": str(temp),
    }, ensure_ascii=False, indent=2))
    return 0 if result["status"] == "CANDIDATE_PATCH_TESTS_PASS_NOT_INTEGRATED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
