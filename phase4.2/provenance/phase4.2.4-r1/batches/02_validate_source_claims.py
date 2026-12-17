#!/usr/bin/env python3
"""Batch 02 deterministic source-to-claim and historical-payload checks.

This validates repository alignment and preserved artifact hashes. It does not
replace an independent content review or prove deployed retrieval behavior.
"""
from __future__ import annotations
import copy, csv, hashlib, json, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
PH = ROOT / "phase4.2"
BATCH = PH / "provenance" / "phase4.2.4-r1" / "batches"
BASELINE = "0a01b4d01d4cdee1331650e7f5a799695bb672e9"
IDS = ["K-P4-004", "K-P4-005", "K-P4-006", "K-P4-007"]
EXPECTED = {
    "S-P4-06": "719fd5d6c137bfbb536ef868283771f318bc71f1e31bae722ca1e235fba21e29",
    "S-P4-03": "0e633dac5fa53ce82cde87534426c9d789d1f2eeda0427561a02348a66950c14",
    "S-P4-07": "ff57e959e310a72e1df41116018c328bac5337488dd48164e2b32c542ecf89be",
    "S-P4-04": "a314fc8877e92f276145f20867506353896b69cbbc4d60affbe87055ad1a1794",
    "S-P4-08-response": "40d1d5f0baf7944a1b9f4c12d3644038e657acf4a3dfb500b2057c2269edd25f",
    "S-P4-08-text": "6701dfbffcc25d088c57aad4c1ebe6add17073eef5600038fa4bfc75fc995651",
}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_records():
    return {p.stem: json.loads(p.read_text()) for p in sorted((PH / "migration" / "records").glob("K-P4-*.json"))}


def validate(records, baseline_payloads, overlay, registry_ids, note_hash, capture_manifest):
    checks = []
    def add(name, ok, detail=""):
        checks.append({"name": name, "result": "PASS" if ok else "FAIL", "detail": detail})

    all_claims = {c["claim_id"]: c for r in records.values() for c in r["claims"]}
    # The preserved source_claim_payload objects must be unchanged from the pinned pre-R1 commit.
    payload_diffs = []
    for kid in IDS:
        for claim in records[kid]["claims"]:
            cid = claim["claim_id"]
            if baseline_payloads[kid].get(cid) != claim.get("source_claim_payload"):
                payload_diffs.append(cid)
    add("historical_source_claim_payloads_byte-structure_equal_pinned_baseline", not payload_diffs, ",".join(payload_diffs))

    lifecycle_bad = [kid for kid, r in records.items() if r.get("knowledge_state") != "DRAFT" or r.get("approval_state") != "PENDING" or r.get("knowledge_layer") != "ORGANIZED_KNOWLEDGE"]
    add("knowledge_and_approval_lifecycle_unchanged", not lifecycle_bad, ",".join(lifecycle_bad))
    status_bad = [c["claim_id"] for kid in IDS for c in records[kid]["claims"] if c.get("source_claim_payload_status") != "HISTORICAL_NON_EFFECTIVE"]
    add("all_affected_claim_payloads_explicitly_historical", not status_bad, ",".join(status_bad))

    # Claim-level source identity must remain attached to a record-level source.
    identity_fields = ["title", "provider_or_author", "uri", "source_type", "published_at_utc", "archive_hash", "registry_status"]
    mismatch = []
    for kid, record in records.items():
        by_source = {s["source_id"]: s for s in record.get("record_sources", [])}
        for claim in record["claims"]:
            for ref in claim.get("source_refs", []):
                src = by_source.get(ref.get("source_id"))
                if not src:
                    mismatch.append(f"{claim['claim_id']} missing {ref.get('source_id')} from record_sources")
                    continue
                for field in identity_fields:
                    if ref.get(field) != src.get(field): mismatch.append(f"{claim['claim_id']} {ref.get('source_id')} {field}")
                if not ref.get("claim_locator", "").strip(): mismatch.append(f"{claim['claim_id']} empty locator")
    add("claim_source_identity_matches_record_source", not mismatch, "; ".join(mismatch[:20]))

    # Overlay IDs must exist in the pinned source registry, and targeted claims must actually cite them.
    overlay_by_id = {s["source_id"]: s for s in overlay.get("sources", [])}
    overlay_errors = []
    for sid in ["S-P4-03", "S-P4-06", "S-P4-08"]:
        src = overlay_by_id.get(sid)
        if not src: overlay_errors.append(f"missing overlay {sid}"); continue
        if sid not in registry_ids: overlay_errors.append(f"{sid} absent from pinned PR8 source registry")
        for target in src.get("targeted_claims", []):
            cid = target.split(" ", 1)[0]
            context_only = "(context only)" in target
            claim = all_claims.get(cid)
            if claim is None: overlay_errors.append(f"unknown target {target}"); continue
            if not context_only and not any(x.get("source_id") == sid for x in claim.get("source_refs", [])):
                overlay_errors.append(f"target {target} does not cite {sid}")
    add("R1_overlay_targets_resolve_to_pinned_sources_and_cited_claims", not overlay_errors, "; ".join(overlay_errors))

    direct_dir = PH / "provenance" / "phase4.2.4" / "source_captures" / "batch02"
    manifest_path = direct_dir / "batch02_direct_extractions_manifest.json"
    artifacts = {x["source_id"]: x for x in capture_manifest.get("artifacts", [])}
    capture_errors = []
    for sid in ["S-P4-06", "S-P4-03", "S-P4-07", "S-P4-04"]:
        x = artifacts.get(sid)
        if not x: capture_errors.append(f"manifest missing {sid}"); continue
        path = ROOT / x["artifact"]
        if not path.is_file() or sha(path) != EXPECTED[sid] or x.get("sha256") != EXPECTED[sid]: capture_errors.append(f"hash/path mismatch {sid}")
    response = direct_dir / "S-P4-08.response"
    text = direct_dir / "S-P4-08.extract.md"
    if not response.is_file() or sha(response) != EXPECTED["S-P4-08-response"]: capture_errors.append("Cont response hash mismatch")
    if not text.is_file() or sha(text) != EXPECTED["S-P4-08-text"]: capture_errors.append("Cont text hash mismatch")
    add("retained_source_artifact_hashes", not capture_errors, "; ".join(capture_errors))

    s06 = overlay_by_id.get("S-P4-06", {})
    add("StockCharts_note_hash_matches_overlay", s06.get("capture_sha256") == note_hash, f"overlay={s06.get('capture_sha256')} note={note_hash}")
    add("StockCharts_direct_extraction_hash_matches_overlay", s06.get("direct_extraction_sha256") == EXPECTED["S-P4-06"], str(s06.get("direct_extraction_sha256")))

    stock_text = (direct_dir / "S-P4-06.direct-20261217.md").read_text().lower()
    rest_text = (direct_dir / "S-P4-03.direct-20261217.md").read_text().lower()
    ws_text = (direct_dir / "S-P4-07.direct-20261217.md").read_text().lower()
    pandas_text = (direct_dir / "S-P4-04.direct-20261217.md").read_text().lower()
    stock_passage_ok = all(term in stock_text for term in ["8,200 really equals 8,200,000", "first value (8200) is simply equal", "absolute value of obv is not important", "settling period"])
    add("StockCharts_extraction_contains_first_value_scale_and_spike_caveat", stock_passage_ok, "first value, thousands scale, absolute-value statement, and settling-period warning")
    rest_passage_ok = all(term in rest_text for term in ["taker buy base asset volume", "quote asset volume", "taker buy quote asset volume", "timezone"])
    add("Binance_REST_extraction_contains_documented_Kline_fields_and_timezone_parameter", rest_passage_ok, "Kline field labels and timeZone parameter are present in direct extraction")
    ws_normalized = " ".join(ws_text.split())
    ws_passage_ok = all(term in ws_normalized for term in ["is the buyer the market maker?", "aggregated for a single taker order", "aggregate trade streams"])
    add("Binance_WebSocket_extraction_contains_m_definition_and_aggregate_trade_scope", ws_passage_ok, "Trade Streams m wording and single-taker-order aggregate description")
    pandas_passage_ok = all(term in pandas_text for term in ["closed = none", "label = none", "origin = 'start_day'", "offset = none"])
    add("pandas_extraction_contains_resample_bin_and_alignment_parameters", pandas_passage_ok, "closed/label and origin/offset parameter definitions")

    # Findings from the reviewed batch: evidence text, locator placement, and non-activation.
    c02 = all_claims["K-P4-004-C02"]
    c06 = all_claims["K-P4-004-C06"]
    add("K004_C02_source_claim_matches_extracted_first-value-and-caveat", "first OBV value equals" in c02["text"] and "settling period" in c02["text"] and not c02.get("unresolved_source_labels"), c02["text"])
    add("K004_C02_effective_claim_supported_by_retained_direct_passage", stock_passage_ok and "first OBV value equals" in c02["text"] and "absolute value" in c02["text"], c02["text"])
    rationale = c06["evidence_rationale"].lower()
    add("K004_C06_completed-close-rule_marked_editorial", "editorial reproducibility proposal" in rationale and "completed-close requirement" in rationale and "added procedure" in rationale, c06["evidence_rationale"])
    c07 = all_claims["K-P4-005-C07"]
    c08 = all_claims["K-P4-005-C08"]
    add("K005_C07_formula_not_activated", c07.get("review_disposition") in {"SUSPEND", "SUSPENDED"}, c07.get("review_disposition", ""))
    add("K005_C08_remains_scope_limited", c08.get("review_disposition") not in {"RETAIN_WITHIN_SCOPE", "APPROVE"} or "comparison" in c08.get("text", "").lower() or "مقارنة" in c08.get("text", ""), c08.get("text", ""))
    footnote_locators = []
    for kid, cid in [("K-P4-005", "K-P4-005-C06"), ("K-P4-006", "K-P4-006-C06")]:
        claim = next(c for c in records[kid]["claims"] if c["claim_id"] == cid)
        footnote_locators.extend(ref.get("claim_locator", "") for ref in claim.get("source_refs", []) if ref.get("source_id") == "S-P4-08")
    footnote_ok = len(footnote_locators) == 2 and all("§3.2" in x and "footnote 3" in x.lower() for x in footnote_locators)
    add("Cont_footnote_3_located_in_section_3_2", footnote_ok, "; ".join(footnote_locators))
    add("K006_C08_to_C10_remain_suspended", all(all_claims[f"K-P4-006-C{x:02d}"].get("review_disposition") == "SUSPEND" for x in [8,9,10]), "C08-C10 remain suspended")
    k7 = all_claims["K-P4-007-C05"]
    add("K007_C05_effective_claim_remains_narrow", "timeZone" in k7.get("text", "") and "[0]" in k7.get("text", "") and "[6]" in k7.get("text", "") and "timeZone" in k7.get("source_claim_payload", {}).get("claim", ""), k7.get("text", ""))
    add("runtime_not_claimed_by_static_validator", True, "This validator checks artifacts only; actual Retrieval Runtime and lifecycle behavior remain NOT_RUN_BLOCKED.")

    # In-memory negative tests: altered history, removed status, accidental activation, and bad locator must be rejected.
    negatives = []
    def neg(name, mutate, predicate):
        altered = copy.deepcopy(records)
        mutate(altered)
        result = validate_minimal(altered, baseline_payloads)
        ok = predicate(result)
        negatives.append({"name": name, "result": "PASS_REJECTED" if ok else "FAIL_ACCEPTED", "errors": result})
    neg("mutated_historical_payload", lambda rs: rs["K-P4-004"]["claims"][0]["source_claim_payload"].update({"claim":"forged"}), lambda e: any("historical payload mismatch" in x for x in e))
    neg("missing_historical_status", lambda rs: rs["K-P4-005"]["claims"][0].pop("source_claim_payload_status",None), lambda e: any("historical status missing" in x for x in e))
    neg("approve_without_owner_authority", lambda rs: rs["K-P4-004"].update({"knowledge_state":"APPROVED","approval_state":"APPROVED"}), lambda e: any("lifecycle changed" in x for x in e))
    neg("mislocate_cont_footnote", lambda rs: next(ref for c in rs["K-P4-006"]["claims"] if c["claim_id"]=="K-P4-006-C06" for ref in c.get("source_refs",[]) if ref.get("source_id")=="S-P4-08").update({"claim_locator":"§5 footnote 3"}), lambda e: any("footnote 3 locator mismatch" in x for x in e))
    return checks, negatives


def validate_minimal(records, baseline_payloads):
    errors=[]
    for kid in IDS:
        r=records[kid]
        if r.get("knowledge_state")!="DRAFT" or r.get("approval_state")!="PENDING": errors.append(f"{kid} lifecycle changed")
        for c in r.get("claims",[]):
            if c.get("source_claim_payload_status")!="HISTORICAL_NON_EFFECTIVE": errors.append(f"{c['claim_id']} historical status missing")
            if baseline_payloads[kid].get(c["claim_id"])!=c.get("source_claim_payload"): errors.append(f"{c['claim_id']} historical payload mismatch")
    for kid,cid in [("K-P4-005","K-P4-005-C06"),("K-P4-006","K-P4-006-C06")]:
        c=next(c for c in records[kid]["claims"] if c["claim_id"]==cid)
        refs=[ref for ref in c.get("source_refs",[]) if ref.get("source_id")=="S-P4-08"]
        if len(refs)!=1 or "§3.2" not in refs[0].get("claim_locator","") or "footnote 3" not in refs[0].get("claim_locator","").lower():
            errors.append("footnote 3 locator mismatch")
    return errors


def main():
    records=load_records()
    baseline_payloads={}
    for kid in IDS:
        old=json.loads(subprocess.check_output(["git","show",f"{BASELINE}:phase4.2/migration/records/{kid}.json"],cwd=ROOT))
        baseline_payloads[kid]={c["claim_id"]:c.get("source_claim_payload") for c in old["claims"]}
    overlay=json.loads((PH/"provenance"/"phase4.2.4-r1"/"source_registry_r1_overlay.json").read_text())
    registry_path=PH/"migration"/"fixtures"/"pr8_source_registry.csv"
    with registry_path.open(encoding="utf-8-sig",newline="") as f: registry_ids={r["source_id"] for r in csv.DictReader(f)}
    note= BATCH/"02_direct_source_passages.md"
    manifest=json.loads((PH/"provenance"/"phase4.2.4"/"source_captures"/"batch02"/"batch02_direct_extractions_manifest.json").read_text())
    checks,negatives=validate(records,baseline_payloads,overlay,registry_ids,sha(note),manifest)
    failed=[x for x in checks if x["result"]!="PASS"]+[x for x in negatives if x["result"]!="PASS_REJECTED"]
    out={"validator":"Phase 4.2.4-R1 batch-02 source-to-claim and preservation checks","baseline_commit":BASELINE,"status":"PASS" if not failed else "FAIL","checks":{"passed":sum(x["result"]=="PASS" for x in checks),"total":len(checks),"cases":checks},"negative_tests":{"passed":sum(x["result"]=="PASS_REJECTED" for x in negatives),"total":len(negatives),"cases":negatives},"limitations":["This is deterministic repository and artifact integrity validation, not an independent source reviewer.","Extraction hashes identify Markdown text; no publisher-signed byte hashes are claimed.","It does not execute Retrieval Runtime, lifecycle filtering, or generated answers.","It does not establish crypto-market performance or predictive validity."]}
    print(json.dumps(out,ensure_ascii=False,indent=2))
    return 0 if not failed else 1

if __name__=="__main__":
    raise SystemExit(main())
