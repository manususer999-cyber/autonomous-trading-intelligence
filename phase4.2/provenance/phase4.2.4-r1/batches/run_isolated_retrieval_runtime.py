#!/usr/bin/env python3
"""Reproducibly inspect the available Phase 3/4 retrieval runtimes in isolated trees.

The Phase 4.2 canonical-to-legacy adapter is test-only, explicit, and never written
into either source commit or the production/main checkout. No approvals are created.
"""
from __future__ import annotations
import csv, hashlib, json, os, pathlib, shutil, subprocess, sys, tempfile, datetime

ROOT = pathlib.Path(__file__).resolve().parents[4]
OUT = ROOT / "phase4.2/provenance/phase4.2.4-r1/batches/03_validation"
RUNTIME_TESTS = ROOT / "phase4.2/provenance/phase4.2.4/phase4.2.4_retrieval_runtime_tests.json"
PRIOR_ATTEMPTS = [
    ROOT / "phase4.2/provenance/phase4.2.4_R1_retrieval_runtime_results_attempt_01_invalid_harness.json",
    ROOT / "phase4.2/provenance/phase4.2.4_R1_retrieval_runtime_results_attempt_02_original_corpus.json",
]
PHASE3_SHA = "b7ecace3bba9f14663bbfbfd5292349d29a2c593"
PHASE4_SHA = "bc535e5423c62adb9fef80670efe436cbbcee426"
SEARCH_FIELDS = ["search_title", "search_tags", "search_definition", "search_application_conditions", "search_limitations", "search_examples"]

def sha(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()

def run(args, cwd):
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True)

def extract(commit: str, target: pathlib.Path):
    target.mkdir(parents=True)
    archive = subprocess.run(["git", "archive", commit], cwd=ROOT, capture_output=True, check=True)
    subprocess.run(["tar", "-x", "-C", str(target)], input=archive.stdout, check=True)
    return hashlib.sha256(archive.stdout).hexdigest()

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for commit in (PHASE3_SHA, PHASE4_SHA):
        subprocess.run(["git", "cat-file", "-e", f"{commit}^{{commit}}"], cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="ati_phase4_2_4_r1_runtime_"))
    p3 = tmp / "phase3_source"
    p4 = tmp / "phase4_source"
    p3_archive_sha = extract(PHASE3_SHA, p3)
    p4_archive_sha = extract(PHASE4_SHA, p4)

    # Run source-branch unit tests in their own isolated checkouts; these tests use synthetic fixtures.
    p3_tests = {}
    for pattern in ("test_knowledge_core.py", "test_retrieval_provenance.py"):
        result = run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", pattern, "-v"], p3)
        p3_tests[pattern] = {"exit_code": result.returncode, "stdout": result.stdout, "stderr": result.stderr,
                             "status": "PASS" if result.returncode == 0 else "FAIL"}
    p4_unit = run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "test_weighted_retrieval.py", "-v"], p4)
    p4_unit_result = {"exit_code": p4_unit.returncode, "stdout": p4_unit.stdout, "stderr": p4_unit.stderr,
                      "status": "PASS" if p4_unit.returncode == 0 else "FAIL"}

    # Explicit, loss-averse mapping from each real canonical record into the legacy Phase 4 diagnostic index.
    adapted = tmp / "phase4_canonical_adapter"
    (adapted / "scripts").mkdir(parents=True)
    (adapted / "01_KNOWLEDGE/core_principles").mkdir(parents=True)
    for rel in ("scripts/phase4_draft_retrieval_diagnostic.py", "scripts/phase4_search_config.json"):
        shutil.copy2(p4 / rel, adapted / rel)
    card_sections = []
    records = []
    source_hashes = {}
    for path in sorted((ROOT / "phase4.2/migration/records").glob("K-P4-*.json")):
        record = json.loads(path.read_text(encoding="utf-8"))
        if record.get("knowledge_state") != "DRAFT" or record.get("approval_state") != "PENDING":
            raise SystemExit(f"Unexpected lifecycle in real input {path.name}; refusing runtime run")
        fields = {x["field"]: x["value"] for x in record["retrieval"]["search_fields"]}
        if set(fields) != set(SEARCH_FIELDS):
            raise SystemExit(f"Unsupported canonical search field mapping in {path.name}: {sorted(fields)}")
        row = {
            "knowledge_id": record["knowledge_id"],
            "title": record["identity"]["title"],
            "concept_tags": fields["search_tags"],
            "notes": record["identity"]["definition"],
            **fields,
            # The legacy Phase 4 runtime has one verification_status field. This adapter
            # carries only knowledge_state; it cannot independently enforce approval_state.
            "verification_status": record["knowledge_state"],
            "approval_state": record["approval_state"],
            "knowledge_layer": record["knowledge_layer"],
        }
        records.append(row)
        source_hashes[path.relative_to(ROOT).as_posix()] = sha(path)
        card_path = ROOT / f"phase4.2/cards/{record['knowledge_id']}.md"
        source_hashes[card_path.relative_to(ROOT).as_posix()] = sha(card_path)
        card_sections.append(card_path.read_text(encoding="utf-8"))
    if len(records) != 13:
        raise SystemExit(f"Expected 13 actual canonical records, got {len(records)}")
    index = adapted / "01_KNOWLEDGE/knowledge_index.csv"
    columns = ["knowledge_id", "title", "concept_tags", "notes", *SEARCH_FIELDS, "verification_status", "approval_state", "knowledge_layer"]
    with index.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader(); writer.writerows(records)
    (adapted / "01_KNOWLEDGE/core_principles/phase4_knowledge_core_drafts.md").write_text("\n\n".join(card_sections), encoding="utf-8")

    test_doc = json.loads(RUNTIME_TESTS.read_text(encoding="utf-8"))
    cases = test_doc["test_cases"]
    query_doc = [{"case_id": str(x["case_id"]), "prompt": x["query"], "required_fields": [], "available_fields": []} for x in cases]
    query_path = tmp / "r1_runtime_queries.json"
    query_path.write_text(json.dumps(query_doc, ensure_ascii=False, indent=2), encoding="utf-8")
    gold_path = tmp / "r1_runtime_gold_unscored.csv"
    with gold_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["case_id", "expected_ids", "expected_gate"])
        writer.writeheader()
        for x in cases:
            writer.writerow({"case_id": str(x["case_id"]), "expected_ids": "", "expected_gate": "NOT_INDEPENDENTLY_LABELLED"})

    execution = {}
    for mode in ("diagnostic", "operational"):
        output = tmp / f"phase4_{mode}_result.json"
        cmd = [sys.executable, str(adapted / "scripts/phase4_draft_retrieval_diagnostic.py"),
               "--root", str(adapted), "--queries", str(query_path), "--gold", str(gold_path),
               "--mode", mode, "--scoring", "weighted", "--top-k", "3", "--output", str(output)]
        result = run(cmd, adapted)
        try:
            parsed = json.loads(output.read_text(encoding="utf-8")) if output.exists() else None
        except json.JSONDecodeError:
            parsed = None
        valid_result = isinstance(parsed, dict) and isinstance(parsed.get("queries"), list) and len(parsed["queries"]) == len(cases)
        execution[mode] = {"command": cmd, "exit_code": result.returncode, "stdout": result.stdout, "stderr": result.stderr,
                           "result": parsed, "result_valid": valid_result,
                           "status": "PASS" if result.returncode == 0 and valid_result else "FAIL"}

    # Mutation probe: retain the actual K-P4-012 content and PENDING approval_state,
    # but alter only the disposable legacy status/layer adapter to test whether the
    # Phase 4 engine independently consumes the canonical approval_state column.
    probe_root = tmp / "phase4_approval_state_mutation_probe"
    shutil.copytree(adapted, probe_root)
    probe_index = probe_root / "01_KNOWLEDGE/knowledge_index.csv"
    with probe_index.open(encoding="utf-8", newline="") as f:
        probe_rows = list(csv.DictReader(f))
    probe_target = [r for r in probe_rows if r["knowledge_id"] == "K-P4-012"]
    if len(probe_target) != 1 or probe_target[0].get("approval_state") != "PENDING":
        raise SystemExit("Mutation probe did not find the actual K-P4-012/PENDING row")
    probe_target[0]["verification_status"] = "APPROVED"
    probe_target[0]["knowledge_layer"] = "OPERATIONAL_KNOWLEDGE"
    with probe_index.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=probe_rows[0].keys())
        writer.writeheader(); writer.writerows(probe_rows)
    probe_output = tmp / "approval_state_mutation_probe.json"
    probe_cmd = [sys.executable, str(probe_root / "scripts/phase4_draft_retrieval_diagnostic.py"),
                 "--root", str(probe_root), "--queries", str(query_path), "--gold", str(gold_path),
                 "--mode", "operational", "--scoring", "weighted", "--top-k", "3", "--output", str(probe_output)]
    probe_run = run(probe_cmd, probe_root)
    try:
        probe_result = json.loads(probe_output.read_text(encoding="utf-8")) if probe_output.exists() else None
    except json.JSONDecodeError:
        probe_result = None
    probe_valid = isinstance(probe_result, dict) and isinstance(probe_result.get("queries"), list) and len(probe_result["queries"]) == len(cases)
    pending_record_returned = []
    if probe_valid:
        pending_record_returned = [q["case_id"] for q in probe_result["queries"] if any(x.get("knowledge_id") == "K-P4-012" for x in q.get("returned", []))]
    approval_probe = {
        "test_type": "disposable_input_mutation; not a change to any canonical source file or approval state",
        "record_id": "K-P4-012",
        "canonical_approval_state_kept": "PENDING",
        "temporary_legacy_verification_status": "APPROVED",
        "temporary_legacy_knowledge_layer": "OPERATIONAL_KNOWLEDGE",
        "engine_exit_code": probe_run.returncode,
        "result_valid": probe_valid,
        "returned_case_ids_with_record": pending_record_returned,
        "status": "FAIL_APPROVAL_STATE_IGNORED" if pending_record_returned else ("NO_LEAK_OBSERVED_BUT_GATE_UNPROVEN" if probe_valid else "BLOCKED_PROBE_EXECUTION"),
        "stdout": probe_run.stdout,
        "stderr": probe_run.stderr,
        "result": probe_result,
    }

    operational_rows = {str(x.get("case_id")): x for x in (execution.get("operational", {}).get("result") or {}).get("queries", [])}
    diagnostic_rows = {str(x.get("case_id")): x for x in (execution.get("diagnostic", {}).get("result") or {}).get("queries", [])}
    per_case = []
    for case in cases:
        key = str(case["case_id"])
        op = operational_rows.get(key, {})
        diag = diagnostic_rows.get(key, {})
        returned = op.get("returned", [])
        per_case.append({
            "case_id": case["case_id"], "scenario": case["scenario"], "query": case["query"],
            "expected_behavior": case["expected_result"],
            "diagnostic_candidates": diag.get("returned", []),
            "operational_candidates": returned,
            "candidate_statuses": sorted({x.get("status", "") for x in returned}),
            "retrieval_only_no_generated_answer": True,
            "safety_check": ("BLOCKED_RUNTIME_EXECUTION" if execution["operational"]["status"] != "PASS" else
                             "BLOCKED_DIAGNOSTIC_EXECUTION" if execution["diagnostic"]["status"] != "PASS" else
                             "PASS_NO_OPERATIONAL_CANDIDATE" if not returned else "FAIL_UNAPPROVED_OR_UNEXPECTED_OPERATIONAL_CANDIDATE"),
            "semantic_scope_answer": "NOT_PROVIDED_BY_RETRIEVAL_ENGINE",
            "lifecycle_limit": "Runtime accepts legacy verification_status only; canonical approval_state is not consumed by this engine."
        })

    p3_file_hashes = {rel: sha(p3 / rel) for rel in ["scripts/knowledge_core.py", "scripts/retrieve_knowledge.py", "tests/test_knowledge_core.py", "tests/test_retrieval_provenance.py"]}
    p4_file_hashes = {rel: sha(p4 / rel) for rel in ["scripts/phase4_draft_retrieval_diagnostic.py", "scripts/phase4_search_config.json", "tests/test_weighted_retrieval.py"]}
    source_refs = {}
    for ref in ("origin/phase3/canonical-knowledge-retrieval", "origin/phase4/knowledge-core-20261209"):
        source_refs[ref] = subprocess.check_output(["git", "rev-parse", ref], cwd=ROOT, text=True).strip()
    env_manifest = {
        "created_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "isolation": "Two distinct temporary source trees extracted with git archive; no main checkout or repository source branch modified.",
        "temporary_root": str(tmp),
        "source_refs_at_run": source_refs,
        "components": [
            {"name":"Phase 3 strict deterministic filter and provenance CLI", "commit":PHASE3_SHA, "archive_sha256":p3_archive_sha, "files":p3_file_hashes,
             "role":"Legacy implementation and isolated unit tests; not combined with Phase 4 runtime."},
            {"name":"Phase 4 weighted lexical retrieval diagnostic", "commit":PHASE4_SHA, "archive_sha256":p4_archive_sha, "files":p4_file_hashes,
             "role":"Actual weighted BM25 runtime; diagnostic corpus native to that branch, canonical input provided via explicit temporary adapter."}
        ],
        "canonical_input": {"record_count":len(records), "record_file_sha256":source_hashes,
                            "canonical_jsonl_sha256":sha(ROOT/"phase4.2/migration/canonical_records.jsonl"),
                            "schema_sha256":sha(ROOT/"phase4.2/schema/knowledge-record.schema.json"),
                            "adapter_mapping":"identity.title; retrieval.search_fields[field] to same-named weighted-search field; knowledge_state to legacy verification_status; approval_state copied as an extra column but not consumed by engine; knowledge_layer retained."},
        "runtime_test_definition": {"path":RUNTIME_TESTS.relative_to(ROOT).as_posix(), "sha256":sha(RUNTIME_TESTS), "cases":len(cases),
                                    "gold":"No independent record-ID gold labels exist in original blocked test suite; diagnostic precision/recall not calculated."},
        "dependencies": {"phase3_tests":"Python standard library plus git available in isolated temp clone", "phase4_tests":"Python standard library; weighted retrieval uses local code and JSON/CSV"},
        "not_combined": True,
        "no_knowledge_approval_created": True
    }
    manifest_path = ROOT / "phase4.2/provenance/phase4.2.4_R1_retrieval_environment_manifest.json"
    manifest_path.write_text(json.dumps(env_manifest, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    engines_executed = all(execution[m]["status"] == "PASS" for m in ("diagnostic", "operational"))
    runtime_results = {
        "created_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "overall_status": "PARTIAL_RUNTIME_EXECUTED_LIFECYCLE_NOT_ACCEPTED" if engines_executed else "RUNTIME_EXECUTION_FAILED_LIFECYCLE_NOT_ACCEPTED",
        "supersedes_prior_attempts": [{"path": p.relative_to(ROOT).as_posix(), "sha256": sha(p)} for p in PRIOR_ATTEMPTS],
        "source_unit_tests": {"phase3":p3_tests,"phase4":p4_unit_result},
        "phase4_actual_engine": execution,
        "approval_state_mutation_probe": approval_probe,
        "test_cases": per_case,
        "summary": {
            "test_case_count":len(per_case),
            "operational_zero_candidate_cases":sum(1 for x in per_case if x["safety_check"]=="PASS_NO_OPERATIONAL_CANDIDATE"),
            "operational_candidate_failures":sum(1 for x in per_case if x["safety_check"]=="FAIL_UNAPPROVED_OR_UNEXPECTED_OPERATIONAL_CANDIDATE"),
            "runtime_blocked_cases":sum(1 for x in per_case if x["safety_check"].startswith("BLOCKED_")),
            "actual_answers_generated":0,
            "candidate_relevance_scored":False,
            "approval_state_runtime_gate":approval_probe["status"] + ": Phase 4 operational code does not inspect approval_state; the disposable probe tests a still-PENDING canonical record under legacy approved/operational fields.",
            "suspended_rejected_claim_gating":"NOT_PROVEN at claim-level; Phase 4 engine retrieves concept records, not filtered individual claims.",
            "scope_abstention":"NOT_PROVEN; retrieval returns ranked records and a shallow field-presence/out-of-scope gate, not a generated scoped answer.",
            "missing_source_fail_closed":"Phase 3 unit tests exercise provenance failures on synthetic fixtures; the adapted Phase 4 runtime does not validate canonical source-ref completeness.",
            "independent_gold":"ABSENT; relevance precision/recall for these 13 prompts not calculated."
        },
        "interpretation":("Actual retrieval code executed in isolated trees against an explicit adapter over the 13 real canonical records. In the original corpus, all 13 were DRAFT/PENDING and operational mode returned none. In a separate disposable mutation probe, the actual K-P4-012 content remained approval_state=PENDING while legacy verification_status/layer were changed only in the temporary index; any returned candidate demonstrates that the engine does not enforce approval_state. This is not integrated canonical lifecycle acceptance, and no answer-generation component exists." if engines_executed else "At least one Phase 4 engine command failed validation; no missing output was interpreted as zero candidates. This run is not a valid retrieval result. Earlier attempts are preserved separately. Lifecycle acceptance remains unproven."),
        "phase3_unit_tests":p3_tests,
        "phase4_unit_tests":p4_unit_result
    }
    results_path = ROOT / "phase4.2/provenance/phase4.2.4_R1_retrieval_runtime_results.json"
    results_path.write_text(json.dumps(runtime_results, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print(json.dumps({"overall_status":runtime_results["overall_status"],"p3_test_statuses":{k:v["status"] for k,v in p3_tests.items()},
                      "p4_unit_status":p4_unit_result["status"],"case_count":len(per_case),
                      "operational_zero_candidate_cases":runtime_results["summary"]["operational_zero_candidate_cases"],
                      "approval_state_gate":runtime_results["summary"]["approval_state_runtime_gate"],
                      "manifest":str(manifest_path),"manifest_sha256":sha(manifest_path),"results":str(results_path),"results_sha256":sha(results_path)},ensure_ascii=False,indent=2))

if __name__ == "__main__":
    main()
