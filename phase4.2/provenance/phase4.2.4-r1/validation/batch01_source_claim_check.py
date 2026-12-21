#!/usr/bin/env python3
"""Read-only R1 Batch 01 checks; not a source re-fetch or retrieval runtime test."""
from __future__ import annotations

import csv
import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[4]
BASELINE = "a2dccd28020aabf30cdbe447e6aae1c37090f23b"
CAPTURE = "phase4.2/provenance/phase4.2.4-r1/source_captures/batch01_primary_source_passages.md"
OVERLAY = "phase4.2/provenance/phase4.2.4-r1/source_registry_r1_overlay.json"
LEDGER = "phase4.2/provenance/phase4.2.4-r1/batch01_before_after.json"
REVIEW_ROOT = "phase4.2/provenance/phase4.2.4-r1/independent_reviews/batch01"


def sha_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha_path(relative: str) -> str:
    return sha_bytes((ROOT / relative).read_bytes())


def read_json(relative: str) -> Any:
    return json.loads((ROOT / relative).read_text(encoding="utf-8"))


def claim(record: dict[str, Any], suffix: str) -> dict[str, Any]:
    found = [item for item in record["claims"] if item["claim_id"].endswith(suffix)]
    if len(found) != 1:
        raise ValueError(f"{record.get('knowledge_id')} claim suffix {suffix}: expected one, got {len(found)}")
    return found[0]


def add(checks: list[dict[str, Any]], name: str, passed: bool, detail: str) -> None:
    checks.append({"name": name, "result": "PASS" if passed else "FAIL", "detail": detail})


def main() -> int:
    checks: list[dict[str, Any]] = []
    capture_text = (ROOT / CAPTURE).read_text(encoding="utf-8")
    overlay = read_json(OVERLAY)
    ledger = read_json(LEDGER)
    overlay_by_id = {item["source_id"]: item for item in overlay["sources"]}
    capture_hash = sha_path(CAPTURE)
    overlay_hash = sha_path(OVERLAY)

    add(checks, "capture_bundle_hash_matches_overlay", capture_hash == overlay["excerpt_bundle"]["sha256"] == ledger["source_capture_bundle_sha256"], capture_hash)
    add(checks, "overlay_hash_matches_batch_ledger", overlay_hash == ledger["source_registry_overlay_sha256"], overlay_hash)
    add(checks, "overlay_is_additive_and_pr8_snapshot_preserved", overlay["base_registry_snapshot"]["preserved_unchanged"] is True and "does not replace" in overlay["overlay_mode"], overlay["base_registry_snapshot"])

    registry_path = "phase4.2/migration/fixtures/pr8_source_registry.csv"
    with (ROOT / registry_path).open("r", encoding="utf-8-sig", newline="") as stream:
        registry = {row["source_id"]: row for row in csv.DictReader(stream)}
    add(checks, "overlay_source_ids_exist_in_pinned_registry", set(overlay_by_id) <= set(registry), ",".join(sorted(overlay_by_id)))

    for path in ("phase4.2/migration/source_registry_snapshot.json", registry_path):
        committed = subprocess.check_output(["git", "-C", str(ROOT), "show", f"{BASELINE}:{path}"])
        unchanged = sha_bytes(committed) == sha_path(path)
        add(checks, f"historical_pr8_snapshot_unchanged:{path}", unchanged, sha_path(path))

    records: dict[str, dict[str, Any]] = {}
    for index in range(1, 14):
        relative = f"phase4.2/migration/records/K-P4-{index:03}.json"
        record = read_json(relative)
        records[record["knowledge_id"]] = record
    canonical = [json.loads(line) for line in (ROOT / "phase4.2/migration/canonical_records.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    canonical_by_id = {item["knowledge_id"]: item for item in canonical}
    canonical_ok = len(canonical_by_id) == 13 and all(canonical_by_id.get(kid) == record for kid, record in records.items())
    add(checks, "canonical_jsonl_equals_all_13_per_record_files", canonical_ok, f"canonical={len(canonical_by_id)}, per-record={len(records)}")

    for kid in ("K-P4-001", "K-P4-002", "K-P4-003"):
        rec = records[kid]
        states_ok = (rec["knowledge_state"], rec["approval_state"], rec["knowledge_layer"]) == ("DRAFT", "PENDING", "ORGANIZED_KNOWLEDGE")
        add(checks, f"lifecycle_unchanged:{kid}", states_ok, f"{rec['knowledge_state']}/{rec['approval_state']}/{rec['knowledge_layer']}")
        ids = set(registry)
        refs_ok = all(ref.get("source_id") in ids for ref in rec["record_sources"])
        refs_ok = refs_ok and all(ref.get("source_id") in ids for c in rec["claims"] for ref in c.get("source_refs", []))
        add(checks, f"registered_source_ids_only:{kid}", refs_ok, "record and claim references resolve to the pinned PR8 source registry")

    # K-P4-001-C04: exact paper-specific definition and its source-scoped metadata.
    r1 = records["K-P4-001"]
    c1 = claim(r1, "C04")
    nber = overlay_by_id["S-P4-02"]
    c1ref = next((item for item in c1["source_refs"] if item["source_id"] == "S-P4-02"), {})
    retrieval1 = next(item for item in r1["retrieval"]["search_fields"] if item["field"] == "search_definition")
    card1 = (ROOT / "phase4.2/cards/K-P4-001.md").read_text(encoding="utf-8")
    add(checks, "K001_C04_definition_matches_retained_NBER_passages", "number of trading days" in c1["text"] and "d=3" in c1["text"] and all(token in capture_text for token in ("d is the number of days following", "l =35 and d = 3", "38 trading days")), "claim gives paper-specific d meaning; example context is verified against the retained excerpt")
    add(checks, "K001_C04_locator_scope_retrieval_and_card_metadata_align", c1ref.get("registry_claim_scope") == nber["claim_scope"] and "§II.B" in c1ref.get("claim_locator", "") and CAPTURE in c1ref.get("quality_notes", "") and "d=3" in retrieval1["value"] and "d=3" in card1 and "d counts trading days" in r1["scope"]["timeframe"], "claim ref, source overlay, card, retrieval definition, and record scope cross-checked")
    add(checks, "K001_C04_evidence_limits_preserved", c1["evidence_strength"] == "NOT_ASSESSED" and c1["review_disposition"] == "NARROW" and "universal raw-OHLC pivot" in c1["evidence_rationale"] and "crypto trigger" in c1["evidence_rationale"], "no general pivot/BOS/CHoCH or crypto trigger is asserted")

    # K-P4-002: exact Binance field labels and conditional derivations.
    r2 = records["K-P4-002"]
    c2 = claim(r2, "C02")
    c24 = claim(r2, "C04")
    card2 = (ROOT / "phase4.2/cards/K-P4-002.md").read_text(encoding="utf-8")
    retrieval2 = " ".join(item["value"] + " " + (item.get("scope_gate") or "") for item in r2["retrieval"]["search_fields"])
    labels = ("Volume", "Quote asset volume", "Taker buy base asset volume", "Taker buy quote asset volume")
    add(checks, "K002_field_names_match_retained_Binance_excerpt", all(f"`[{index}]` `{label}`" in capture_text for index, label in zip((5, 7, 9, 10), labels)) and all(label in card2 for label in labels) and all(token in c2["text"] for token in ("[5]", "[7]", "[9]", "[10]")), "field labels/indices checked against the excerpt and card; no unit for [5] inferred")
    formulas_ok = all(term in c24["text"] and term in card2 for term in ("2B−V", "2Bq−Vq", "V=B+S", "Vq=Bq+Sq")) and "لا يثبت اسم `[5] Volume`" in card2
    add(checks, "K002_formulas_are_symmetric_conditional_derivations", formulas_ok and "unit" in c24["evidence_rationale"].lower() and "assumption" in c24["evidence_rationale"].lower(), "base and quote formulas require consumer definitions, matching units, and partition assumptions")
    add(checks, "K002_active_retrieval_gates_are_source_scoped_without_OBV_OHLCV", all("S-P4-01" in item["scope_gate"] and "S-P4-03" in item["scope_gate"] and "OBV" not in item["value"] + (item["scope_gate"] or "") and "OHLCV" not in item["value"] + (item["scope_gate"] or "") for item in r2["retrieval"]["search_fields"]), "all six gates identify real source IDs and exclude unrelated OBV/OHLCV cues")
    add(checks, "K002_suspended_performance_claim_stays_suspended", claim(r2, "C07")["review_disposition"] == "SUSPEND", claim(r2, "C07")["review_disposition"])

    # K-P4-003: CME claim support, bounded internal coverage claim, and history boundary.
    r3 = records["K-P4-003"]
    c34 = claim(r3, "C04")
    c38 = claim(r3, "C08")
    cme = overlay_by_id["S-P4-05"]
    c34ref = next((item for item in c34["source_refs"] if item["source_id"] == "S-P4-05"), {})
    c38payload_check = ledger["historical_payload_retention_checks"]["C08"]
    active_capture_text = "Traders typically prefer higher volume times to trade, as it means that more traders are actively interested in buying and selling."
    summary_quote = "What volume can’t show however, is whether traders are buying or selling, or opening or closing a position."
    add(checks, "K003_C04_exact_CME_passages_and_bounded_claim_match", active_capture_text in capture_text and summary_quote in capture_text and "actively interested in buying and selling" in c34["text"] and "does not count unique participants" in c34["text"] and "CME’s futures education" in c34["text"], "activity/interest is interpretive and limited to CME futures; direction/aggressor and unique counts excluded")
    add(checks, "K003_C04_source_locator_and_metadata_match_overlay", c34ref.get("source_id") == "S-P4-05" and c34ref.get("registry_claim_scope") == cme["claim_scope"] and "Active Periods" in c34ref.get("claim_locator", "") and CAPTURE in c34ref.get("quality_notes", "") and c34["review_disposition"] == "NARROW" and c34["evidence_type"] == "INTERPRETIVE_GUIDANCE", "claim, locator, local capture, and overlay align; not an approval")
    add(checks, "K003_C08_is_internal_coverage_not_external_fact", c38["claim_type"] == "INTERPRETATION" and c38["evidence_type"] == "NOT_ASSESSED" and c38["reviewer_support_verdict"] == "BOUNDED_INTERNAL_EVIDENCE_GAP_NOT_SOURCE_FINDING" and all(ref["support_verdict"] == "CONTEXT_ONLY_NOT_SUPPORT" for ref in c38["source_refs"]) and all((ROOT / ref).is_file() for ref in c38["internal_refs"]), "only named local evidence-package coverage is stated; primary sources are context-only")
    add(checks, "K003_C04_C08_historical_payload_values_unchanged", c38payload_check["unchanged_as_json_value"] and c38payload_check["before_sha256"] == c38payload_check["after_sha256"] and ledger["historical_payload_retention_checks"]["C04"]["unchanged_as_json_value"], "old reviewer payloads remain preserved and are identified as historical in the migration warning")
    add(checks, "K003_C05_to_C07_remain_suspended", all(claim(r3, f"C0{n}")["review_disposition"] == "SUSPEND" for n in (5, 6, 7)), "C05, C06, and C07 remain suspended")

    for relative, expected in ledger["review_artifact_sha256"].items():
        add(checks, f"review_artifact_hash_matches:{Path(relative).name}", sha_path(relative) == expected, expected)

    failures = [item for item in checks if item["result"] != "PASS"]
    result = {
        "validator": "R1 Batch 01 source-to-claim and preservation checks",
        "status": "PASS" if not failures else "FAIL",
        "baseline_r1_commit": BASELINE,
        "frozen_candidate_commit": ledger["frozen_candidate_commit"],
        "tests_passed": len(checks) - len(failures),
        "tests_total": len(checks),
        "checks": checks,
        "limitations": [
            "This is a deterministic repository-consistency check, not an independent content review or source re-fetch.",
            "Local capture hashes identify extracted Markdown/excerpt files, not publisher-hosted bytes; the NBER raw PDF download returned HTTP 403.",
            "It does not test the Retrieval Runtime, approval-state presentation, predictive value, or market performance.",
            "The historical source_claim_payload is deliberately not an effective claim input; runtime must prove that boundary separately."
        ],
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
