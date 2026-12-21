#!/usr/bin/env python3
"""Apply the scoped Batch 03 R1 corrections after verifying the pre-edit snapshot."""
from __future__ import annotations
import hashlib, json, pathlib, subprocess, datetime, copy
ROOT = pathlib.Path(__file__).resolve().parents[4]
SNAP = ROOT / "phase4.2/provenance/phase4.2.4-r1/batches/03_before_snapshot.json"
if not SNAP.exists():
    raise SystemExit("Required Batch 03 pre-edit snapshot is missing")
snapshot = json.loads(SNAP.read_text())
if subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip() != snapshot["head_sha"]:
    raise SystemExit("HEAD differs from snapshot; refusing to apply corrections")
# Fail closed if any knowledge input changed after the snapshot.
for item in snapshot["files"]:
    if item.get("sha256") and item["path"].startswith(("phase4.2/cards/", "phase4.2/migration/records/", "phase4.2/migration/canonical_records.jsonl", "phase4.2/provenance/phase4.2.4-r1/phase4.2.4_R1_remediation_ledger.json")):
        p = ROOT / item["path"]
        if hashlib.sha256(p.read_bytes()).hexdigest() != item["sha256"]:
            raise SystemExit(f"Snapshot mismatch: {item['path']}")

record_dir = ROOT / "phase4.2/migration/records"
ids = ["K-P4-009", "K-P4-011", "K-P4-012", "K-P4-013"]
records = {cid: json.loads((record_dir / f"{cid}.json").read_text()) for cid in ids}
before_records = copy.deepcopy(records)
before_009_warnings = copy.deepcopy(records["K-P4-009"]["migration_warnings"])
old_payload_hashes = {}
def claim(cid, claim_id):
    return next(c for c in records[cid]["claims"] if c["claim_id"] == claim_id)
def preserve_payload(cid, c):
    old_payload_hashes[f"{cid}/{c['claim_id']}"] = hashlib.sha256(json.dumps(c["source_claim_payload"], ensure_ascii=False, sort_keys=True).encode()).hexdigest()
    c["source_claim_payload_status"] = "HISTORICAL_NON_EFFECTIVE"

# K-P4-009 C03: align active wording to the card; retain the narrower original payload as historical.
c = claim("K-P4-009", "K-P4-009-C03")
preserve_payload("K-P4-009", c)
c["text"] = "A sample Pearson correlation near zero does not establish population independence; this is a general inferential point, not a result about any particular sample or market."
c["evidence_rationale"] = "Interpretive implication of Penn State STAT 414 Lesson 18.3 and Example 18.5: zero correlation does not imply independence. This is not a source-reported result about any sample or market."
c["reviewer_support_verdict"] = "PARTIAL_SUPPORT_NARROW"
c["source_refs"][0]["claim_locator"] = "Penn State STAT 414, Lesson 18.3 “Understanding Rho,” Example 18.5; retrieved source passage in phase4.2/provenance/phase4.2.4/source_captures/batch03/verified_source_passages.md. The passage identifies failure of the converse; it does not report a market-sample inference."
# Remove the now-false assertion that the preserved historical payload equals active C03.
warnings = records["K-P4-009"]["migration_warnings"]
records["K-P4-009"]["migration_warnings"] = [
    ("Correction batch 05 (2026-12-16): the reviewer-reported C03 payload/text mismatch was absent at frozen commit 7090f37528423a43d6ce8706fa434cc06f3cd167; the original source_claim_payload is preserved and its claim equals the effective claim text. Editorial scope is explicit. Historical source-capture/hash limitations remain separately documented."
     if "reviewer-reported C03 payload/text mismatch was absent" in w else w)
    for w in warnings
]
records["K-P4-009"]["migration_warnings"].append(
    "R1 Batch 03 (2026-12-18): K-P4-009-C03 effective wording is aligned to the card. The original market-oriented source_claim_payload is preserved verbatim and marked HISTORICAL_NON_EFFECTIVE; do not treat it as current claim text."
)

# K-P4-011: keep the procedures explicitly proposed, separate source-specific scope from the proposed control, and replace omnibus locators.
c = claim("K-P4-011", "K-P4-011-C05")
preserve_payload("K-P4-011", c)
c["text"] = "يمكن اقتراح حفظ نسخة أو معرّف artifact ووقت الاستلام المحلي وطريقة الاشتقاق كضبط تحريري لاختبارات point-in-time؛ لا يقرر أي من المصادر الأربعة وجوب هذه الحقول أو أنها تضمن سلامة الاختبار."
c["claim_type"] = "PROCEDURE"
c["evidence_type"] = "PROPOSED_PROCEDURE"
c["evidence_strength"] = "NOT_ASSESSED"
c["evidence_rationale"] = "هذا إجراء مقترح من محرر السجل، لا إجراء موحداً أو إلزامياً تقرره المصادر. كل مصدر يدعم فقط المفهوم المحدد في نطاقه؛ لا تثبت هذه المواضع اكتمال point-in-time أو صلاحية سوقية."
c["review_disposition"] = "NARROW"
c["reviewer_support_verdict"] = "PARTIAL_SUPPORT_NARROW"
locators = {
    "S-P4-14": "ALFRED API, description of real-time periods/vintages and the January 1990 unemployment example; captured passage in phase4.2/provenance/phase4.2.4/source_captures/batch03/verified_source_passages.md. Supports the economic-data vintage concept only, not local-receipt logging or a universal procedure.",
    "S-P4-15": "Databento, Common Fields, Enums and Types, “Timestamps” and the definitions of ts_event, ts_in_delta and ts_recv; supports provider-specific timestamp meanings only, not user-side receipt logging or a universal procedure.",
    "S-P4-16": "Carpenter & Smuk, “Missing Data Mechanisms,” Table 1 and Appendix A.1; supports the model-dependent missingness concepts only, not an artifact-retention or point-in-time procedure.",
    "S-P4-17": "W3C PROV-DM, §§5.1–5.3, including §5.2.1; supports the provenance representation model only, not a mandatory complete record or performance guarantee."
}
for ref in c["source_refs"]:
    ref["claim_locator"] = locators[ref["source_id"]]
    ref["support_verdict"] = "PARTIAL_SUPPORT_NARROW"

c = claim("K-P4-011", "K-P4-011-C07")
preserve_payload("K-P4-011", c)
c["text"] = "المواضع المسجلة هنا تتناول نسخ بيانات ALFRED الاقتصادية، وتعريفات Databento الخاصة بالطوابع الزمنية، وآليات الفقد الإحصائي، ونموذج PROV-DM؛ ولا تعرض اختباراً تجريبياً لهذه الاحتياطات على سوق كريبتو. هذا وصف لنطاق المراجع المسجلة في هذا السجل، لا نفي لوجود أدلة أخرى."
c["claim_type"] = "INTERPRETATION"
c["evidence_type"] = "INTERPRETIVE_GUIDANCE"
c["evidence_strength"] = "NOT_ASSESSED"
c["evidence_rationale"] = "تفسير محدود لموضوعات المصادر المسجلة وحدود ما تعرضه المقاطع المستشهد بها؛ لا يقرر أن هذه الأساليب عديمة الأثر ولا ينفي وجود دراسات أخرى. لا توجد هنا نتيجة اختبار أداء كريبتو."
c["review_disposition"] = "NARROW"
c["reviewer_support_verdict"] = "PARTIAL_SUPPORT_NARROW"
for ref in c["source_refs"]:
    ref["claim_locator"] = locators[ref["source_id"]]
    ref["support_verdict"] = "PARTIAL_SUPPORT_NARROW"

# K-P4-012 C04: preserve the reviewed historical payload byte-for-byte at the JSON-object level; flag its status.
c = claim("K-P4-012", "K-P4-012-C04")
preserve_payload("K-P4-012", c)
# The effective active claim and locator already use log base 2 and printed p. 919; no replacement is made.

# K-P4-013 C08: state a source-bounded absence-of-test observation, not an empirical performance result.
c = claim("K-P4-013", "K-P4-013-C08")
preserve_payload("K-P4-013", c)
c["text"] = "المراجع المسجلة S-P4-03 وS-P4-07 توثق مخطط Binance Spot وحقول التداول، ولا تعرض اختباراً تجريبياً لصلاحية صيغة دلتا الشمعة أو أثرها السعري أو ربحيتها. هذه ملاحظة عن نطاق المرجعين، لا نتيجة أداء ولا دليلاً على انعدام الأثر."
c["claim_type"] = "INTERPRETATION"
c["evidence_type"] = "INTERPRETIVE_GUIDANCE"
c["evidence_strength"] = "NOT_ASSESSED"
c["evidence_rationale"] = "ملاحظة نطاقية عن محتوى وثائق API المسجلة، لا نتيجة تجريبية. تبقى معلّقة لأن الوثائق لا تختبر الأداء؛ ولا يُستنتج منها نجاح الصيغة أو فشلها في السوق."
c["review_disposition"] = "SUSPEND"
c["reviewer_support_verdict"] = "UNSUPPORTED_SUSPEND"
locators_013 = {
    "S-P4-03": "Binance Spot REST API, GET /api/v3/klines, response schema and fields [5], [7], [9], [10]; this is an API-schema locator, not a performance-test result.",
    "S-P4-07": "Binance Spot WebSocket Market Streams, “Trade Streams” and “Aggregate Trade Streams”; these are stream-schema descriptions, not a test of predictive effect or profitability."
}
for ref in c["source_refs"]:
    ref["claim_locator"] = locators_013[ref["source_id"]]
    ref["support_verdict"] = "UNSUPPORTED_SUSPEND"

def nested(record, path):
    value = record
    for part in path:
        value = value[part]
    return value

change_specs = {
    "K-P4-009": {"K-P4-009-C03": ["text", "evidence_rationale", "reviewer_support_verdict", ["source_refs", 0, "claim_locator"], "source_claim_payload_status"]},
    "K-P4-011": {
        "K-P4-011-C05": ["text", "claim_type", "evidence_type", "evidence_strength", "evidence_rationale", "review_disposition", "reviewer_support_verdict", "source_claim_payload_status", *[["source_refs", i, "claim_locator"] for i in range(4)]],
        "K-P4-011-C07": ["text", "claim_type", "evidence_type", "evidence_strength", "evidence_rationale", "review_disposition", "reviewer_support_verdict", "source_claim_payload_status", *[["source_refs", i, "claim_locator"] for i in range(4)]]
    },
    "K-P4-012": {"K-P4-012-C04": ["source_claim_payload_status"]},
    "K-P4-013": {"K-P4-013-C08": ["text", "claim_type", "evidence_type", "evidence_strength", "evidence_rationale", "review_disposition", "reviewer_support_verdict", "source_claim_payload_status", ["source_refs", 0, "claim_locator"], ["source_refs", 1, "claim_locator"]]}
}
change_log = []
for cid, claims_spec in change_specs.items():
    for claim_id, fields in claims_spec.items():
        old = next(x for x in before_records[cid]["claims"] if x["claim_id"] == claim_id)
        new = next(x for x in records[cid]["claims"] if x["claim_id"] == claim_id)
        for field in fields:
            parts = field if isinstance(field, list) else field.split(".")
            try:
                before_value = nested(old, parts)
            except (KeyError, IndexError):
                before_value = None
            try:
                after_value = nested(new, parts)
            except (KeyError, IndexError):
                after_value = None
            if before_value != after_value:
                change_log.append({"record_id":cid,"claim_id":claim_id,"field":".".join(map(str,parts)),"before":before_value,"after":after_value})
if before_009_warnings != records["K-P4-009"]["migration_warnings"]:
    change_log.append({"record_id":"K-P4-009","field":"migration_warnings","before":before_009_warnings,"after":records["K-P4-009"]["migration_warnings"]})

for key, expected_hash in old_payload_hashes.items():
    cid, claim_id = key.split("/", 1)
    current = claim(cid, claim_id)["source_claim_payload"]
    current_hash = hashlib.sha256(json.dumps(current, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
    if current_hash != expected_hash:
        raise SystemExit(f"Historical source_claim_payload changed before persistence: {key}")

# Persist source records. Approval lifecycle is an invariant.
for cid, d in records.items():
    if d["knowledge_state"] != "DRAFT" or d["approval_state"] != "PENDING":
        raise SystemExit(f"Lifecycle changed unexpectedly for {cid}")
    (record_dir / f"{cid}.json").write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n")

# Rebuild only the four selected canonical rows; preserve all other rows and order.
canon = ROOT / "phase4.2/migration/canonical_records.jsonl"
lines = canon.read_text().splitlines()
seen = set()
new_lines = []
for line in lines:
    obj = json.loads(line)
    cid = obj.get("knowledge_id")
    if cid in records:
        obj = records[cid]
        seen.add(cid)
        line = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    new_lines.append(line)
if seen != set(ids):
    raise SystemExit(f"Canonical records missing target ids: {set(ids)-seen}")
canon.write_text("\n".join(new_lines) + "\n")

# Add an append-style R1 Batch 03 account; preserve all original reviewer observations and payloads.
ledger_path = ROOT / "phase4.2/provenance/phase4.2.4-r1/phase4.2.4_R1_remediation_ledger.json"
ledger = json.loads(ledger_path.read_text())
now = datetime.datetime.now(datetime.timezone.utc).isoformat()
for finding in ledger.get("findings", []):
    if finding.get("finding_id") in {"K-P4-009-F01", "K-P4-012-F02"}:
        finding["r1_status"] = "AUTHOR_CORRECTED_PENDING_FRESH_INDEPENDENT_REVIEW"
        finding["r1_author_correction_at_utc"] = now
        finding["r1_verification_note"] = "Author-side correction recorded in Batch 03; reviewer_verification_status remains unchanged until a fresh independent review of the frozen candidate."
ledger["batch03"] = {
  "batch": 3,
  "recorded_at_utc": now,
  "cards": ids,
  "pre_edit_snapshot": {"path": "phase4.2/provenance/phase4.2.4-r1/batches/03_before_snapshot.json", "sha256": hashlib.sha256(SNAP.read_bytes()).hexdigest()},
  "preserved_original_findings": ["K-P4-009-F01", "K-P4-009-F02", "K-P4-011-F01", "K-P4-012-F01", "K-P4-012-F02", "K-P4-013-F01"],
  "additional_r1_consistency_findings_not_added_to_original_27": [
    {"id":"R1-B03-K-P4-011-C05","issue":"Claim-level source locators were omnibus and the proposed artifact/receipt/derivation controls could be read as attributed collectively to all four sources.","correction":"Kept the measure explicitly proposed; provided four source-specific locators and limited each to its actual topic; no source is said to require the procedure.","status":"AUTHOR_CORRECTED_PENDING_FRESH_INDEPENDENT_REVIEW"},
    {"id":"R1-B03-K-P4-011-C07","issue":"The negative evidence statement was too general and used the same broad locator for different sources.","correction":"Limited the statement to the listed passages and said this is not a denial that other evidence exists; mapped each source to its documented scope.","status":"AUTHOR_CORRECTED_PENDING_FRESH_INDEPENDENT_REVIEW"},
    {"id":"R1-B03-K-P4-013-C08","issue":"The claim described an absence of a test but was classified as EMPIRICAL_RESULT.","correction":"Reclassified as INTERPRETATION / INTERPRETIVE_GUIDANCE, limited the wording to the two registered references, retained SUSPEND, and marked the original payload HISTORICAL_NON_EFFECTIVE.","status":"AUTHOR_CORRECTED_PENDING_FRESH_INDEPENDENT_REVIEW"}
  ],
  "before_after_values": change_log,
  "payload_integrity": {"original_payload_objects_preserved":True,"payload_sha256_before_after":old_payload_hashes,"status_field_added":"HISTORICAL_NON_EFFECTIVE"},
  "lifecycle": {cid:{"knowledge_state":records[cid]["knowledge_state"],"approval_state":records[cid]["approval_state"]} for cid in ids},
  "scope_note":"No sources or concepts were added. Raw publisher bytes were not created; extracted-text limits remain. Runtime and lifecycle acceptance tests were not run by this correction script."
}
ledger["checkpoint"] = {
  "batch":3,"status":"CORRECTIONS_APPLIED_VALIDATION_PENDING_INDEPENDENT_REVIEW",
  "recorded_at_utc":now,"head_sha_before_batch":snapshot["head_sha"],
  "completed_findings":["K-P4-009-F01 author correction","K-P4-012-F02 author correction","R1-B03-K-P4-011-C05","R1-B03-K-P4-011-C07","R1-B03-K-P4-013-C08"],
  "unresolved_findings":["fresh independent review of modified cards and all 27 original findings","K-P4-009 source publisher-byte reproducibility remains unresolved","PR #2/#7 source-record migration remains INCOMPLETE","retrieval runtime and lifecycle protection remain NOT_RUN_BLOCKED"],
  "last_successful_tests_from_batch02":{"schema":"PASS 13 records","migration":"PASS within declared scope for 13 records, 137 source links and 92 field mappings; original PR #2/#7 records unavailable, so INCOMPLETE","source_to_claim":"PASS 21/21 and negative cases 4/4","semantic":"FAIL 255, matching baseline","canonical_consistency":"FAIL 50, matching baseline","runtime":"NOT_RUN_BLOCKED","lifecycle":"NOT_RUN_BLOCKED"},
  "next_safe_action":"Run independent validation categories separately, freeze candidate hashes, request a fresh independent review, then investigate actual retrieval engine across PR branches in an isolated environment."
}
ledger.setdefault("checkpoint_history", []).append(ledger["checkpoint"])
ledger_path.write_text(json.dumps(ledger, ensure_ascii=False, indent=2) + "\n")
print(json.dumps({"status":"APPLIED","cards":ids,"canonical_updated":sorted(seen),"payload_integrity":old_payload_hashes,"lifecycle":ledger["checkpoint"]["status"]},ensure_ascii=False,indent=2))
