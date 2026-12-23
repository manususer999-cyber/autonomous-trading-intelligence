#!/usr/bin/env python3
"""Build the additive Phase 4.2.5 candidate provenance reconciliation.

Run from repository root. The script does not edit validators, historical registry
snapshots, approval states, or PR2/PR7 migration evidence. It uses the tracked
current-response manifest and verifies retained source-response bytes locally.
"""
from __future__ import annotations
import csv
import datetime as dt
import hashlib
import json
from pathlib import Path
import gzip

ROOT = Path(__file__).resolve().parents[3]
BASE = ROOT / "phase4.2"
RECORD_DIR = BASE / "migration" / "records"
CANONICAL = BASE / "migration" / "canonical_records.jsonl"
REGISTRY_FILE = BASE / "migration" / "source_registry_snapshot.json"
OUT = BASE / "provenance" / "phase4.2.5"
CURRENT = OUT / "source_response_check_manifest.json"
OLD_NOTE_HASH_REF = "sha256:6d6f13e498db7fb3d0fb8e84e29e8c26dfd7bca852899774539f93dfb51312cd"
OLD_NOTE_HASH_REG = "sha256:572ce9e24f22697fcc39aa29c907549a8c29724764585a5bf4d14a2f9a16a4f6"
DURABLE = {
    "S-P4-08": {
        "path": "phase4.2/provenance/phase4.2.4/source_captures/batch02/S-P4-08.response",
        "sha256": "40d1d5f0baf7944a1b9f4c12d3644038e657acf4a3dfb500b2057c2269edd25f",
        "bytes": 741640,
        "media_check": "PDF source response; retained response body verified in prior investigation",
        "retrieved_at_variants": ["2026-12-15T11:48:32Z", "2026-12-15T11:48:17Z", "2026-12-17T08:08:10Z"],
    },
    "S-P4-10": {
        "path": "phase4.2/provenance/phase4.2.4/source_captures/batch02/S-P4-10.response",
        "sha256": "1eb26a54ffd5b84ab5d06d6d99b9f3202299970a68ebcb53630c595a60b7b7d8",
        "bytes": 96173,
        "media_check": "gzip-compressed response bytes as received; not decompressed/rendered text",
        "retrieved_at_variants": ["2026-12-15T11:48:32Z", "2026-12-15T11:48:17Z"],
    },
}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def source_id(ref):
    return ref["source_id"]


def update_note(note: str, sid: str) -> str:
    marker = "Phase 4.2.5 archive-hash reconciliation:"
    if marker in note:
        return note
    text = (
        f" {marker} archive_hash now identifies the retained exact response bytes "
        f"at {DURABLE[sid]['path']} (SHA-256 {DURABLE[sid]['sha256']}); see "
        "phase4.2/provenance/phase4.2.5/source_registry_reconciliation.json. "
        "Original retrieval timestamp variants are preserved in the reconciliation; "
        "the record-level retrieved_at_utc value was not silently replaced."
    )
    return note.rstrip() + text


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    registry_doc = load_json(REGISTRY_FILE)
    registry_rows = registry_doc["rows"]
    registry = {r["source_id"]: r for r in registry_rows}
    current = load_json(CURRENT)
    current_rows = {r["source_id"]: r for r in current["results"]}

    # Verify only the two durable artifacts that can support publisher-response hashes.
    verified = {}
    for sid, meta in DURABLE.items():
        path = ROOT / meta["path"]
        data = path.read_bytes()
        actual = sha256(data)
        if actual != meta["sha256"] or len(data) != meta["bytes"]:
            raise RuntimeError(f"Retained source artifact mismatch: {sid}: {actual} / {len(data)}")
        if sid == "S-P4-08" and not data.startswith(b"%PDF-"):
            raise RuntimeError("S-P4-08 retained response lacks PDF signature")
        if sid == "S-P4-10" and not data.startswith(b"\x1f\x8b"):
            raise RuntimeError("S-P4-10 retained response lacks gzip signature")
        verified[sid] = {**meta, "actual_sha256": actual, "actual_bytes": len(data)}

    records = []
    for path in sorted(RECORD_DIR.glob("K-P4-*.json")):
        d = load_json(path)
        if d["knowledge_state"] != "DRAFT" or d["approval_state"] != "PENDING":
            raise RuntimeError(f"Unexpected candidate lifecycle state in {path.name}")
        records.append((path, d))
    if len(records) != 13:
        raise RuntimeError(f"Expected 13 candidate records, found {len(records)}")

    before_refs = []
    unresolved_claim_labels = 0
    changed_hashes = 0
    changed_quality_notes = 0
    # Retain an in-memory before snapshot for field-level change evidence and matrix.
    for path, d in records:
        for s in d["record_sources"]:
            before_refs.append({"record_id": d["knowledge_id"], "claim_id": "", "ref_kind": "record_source", "ref": dict(s)})
        for c in d["claims"]:
            for r in c.get("source_refs", []):
                before_refs.append({"record_id": d["knowledge_id"], "claim_id": c["claim_id"], "ref_kind": "claim_source_ref", "claim": c, "ref": dict(r)})

    for path, d in records:
        for s in d["record_sources"]:
            sid = source_id(s)
            old_hash = s.get("archive_hash", "")
            new_hash = f"sha256:{verified[sid]['sha256']}" if sid in verified else ""
            if old_hash != new_hash:
                s["archive_hash"] = new_hash
                changed_hashes += 1
            if sid in verified:
                old = s.get("quality_notes", "")
                new = update_note(old, sid)
                if new != old:
                    s["quality_notes"] = new
                    changed_quality_notes += 1
        for c in d["claims"]:
            labels = c.setdefault("unresolved_source_labels", [])
            for r in c.get("source_refs", []):
                sid = source_id(r)
                old_hash = r.get("archive_hash", "")
                new_hash = f"sha256:{verified[sid]['sha256']}" if sid in verified else ""
                if old_hash != new_hash:
                    r["archive_hash"] = new_hash
                    changed_hashes += 1
                if sid in verified:
                    old = r.get("quality_notes", "")
                    new = update_note(old, sid)
                    if new != old:
                        r["quality_notes"] = new
                        changed_quality_notes += 1
                else:
                    label = f"{sid}: publisher-response bytes are not durably archived or verified; archive_hash intentionally blank"
                    if label not in labels:
                        labels.append(label)
                        unresolved_claim_labels += 1
        path.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Canonical JSONL must exactly reflect the individual records in stable order.
    canonical_lines = [json.dumps(d, ensure_ascii=False, separators=(",", ":")) for _, d in records]
    CANONICAL.write_text("\n".join(canonical_lines) + "\n", encoding="utf-8")

    # Re-read after edits to build complete 166-reference evidence matrix and source-level reconciliation.
    after_records = [(p, load_json(p)) for p, _ in records]
    after_ref_by_key = {}
    claim_unresolved = {}
    for _, d in after_records:
        for s in d["record_sources"]:
            after_ref_by_key[(d["knowledge_id"], "", s["source_id"], "record_source")] = s
        for c in d["claims"]:
            claim_unresolved[(d["knowledge_id"], c["claim_id"])] = c.get("unresolved_source_labels", [])
            for r in c.get("source_refs", []):
                after_ref_by_key[(d["knowledge_id"], c["claim_id"], r["source_id"], "claim_source_ref")] = r

    before_map = {}
    for item in before_refs:
        key = (item["record_id"], item["claim_id"], item["ref"]["source_id"], item["ref_kind"])
        before_map[key] = item["ref"]

    ref_rows = []
    source_rollup = {}
    for key, ref in sorted(after_ref_by_key.items()):
        rid, cid, sid, kind = key
        old = before_map[key]
        reg = registry[sid]
        cur = current_rows.get(sid, {})
        durable = verified.get(sid)
        original_hash = old.get("archive_hash", "")
        old_hash_meaning = "local evidence-note digest; not publisher response bytes" if original_hash in (OLD_NOTE_HASH_REF, OLD_NOTE_HASH_REG) else "unclassified previous hash value"
        new_hash = ref.get("archive_hash", "")
        scope_value = ref.get("registry_claim_scope") if kind == "record_source" else ref.get("registry_claim_scope")
        quality = ref.get("quality_notes", "")
        row = {
            "record_id": rid,
            "claim_id": cid,
            "reference_kind": kind,
            "source_id": sid,
            "source_title_in_record": ref.get("title", ""),
            "source_uri_in_record": ref.get("uri", ""),
            "source_id_identity_match": sid == reg.get("source_id"),
            "title_match_historical_registry": ref.get("title", "") == reg.get("title", ""),
            "uri_match_historical_registry": ref.get("uri", "") == reg.get("url", ""),
            "published_source_location": reg.get("url", ""),
            "artifact_availability_current_check": cur.get("availability", "NOT_CHECKED"),
            "current_http_status": cur.get("http_status", ""),
            "current_final_url": cur.get("final_url", cur.get("requested_url", "")),
            "durable_publisher_response_artifact": bool(durable),
            "durable_artifact_path": durable["path"] if durable else "",
            "durable_artifact_sha256": durable["sha256"] if durable else "",
            "previous_archive_hash": original_hash,
            "previous_archive_hash_meaning": old_hash_meaning,
            "reconciled_archive_hash": new_hash,
            "reconciled_hash_status": "VERIFIED_RETAINED_SOURCE_RESPONSE_BYTES" if durable else "UNRESOLVED_BLANK_NO_DURABLE_BYTES",
            "record_retrieved_at_utc_preserved": ref.get("retrieved_at_utc", ""),
            "registry_retrieved_at_utc": reg.get("retrieved_at_utc", ""),
            "retrieval_time_differs_from_registry": ref.get("retrieved_at_utc", "") != reg.get("retrieved_at_utc", ""),
            "capture_timestamp_variants": "; ".join(durable["retrieved_at_variants"]) if durable else "",
            "citation_locator": ref.get("claim_locator", ""),
            "support_verdict": ref.get("support_verdict", ""),
            "record_claim_scope": scope_value,
            "historical_registry_scope": reg.get("claim_scope", ""),
            "claim_scope_preserved": True,
            "record_quality_notes": quality,
            "historical_registry_quality_notes": reg.get("quality_notes", ""),
            "quality_notes_preserved_or_updated_with_evidence": bool(quality),
            "historical_registry_status": reg.get("status", ""),
            "all_lifecycle_states_preserved": True,
        }
        ref_rows.append(row)
        source_rollup.setdefault(sid, {"reference_count": 0, "record_ids": set(), "claim_ids": set(), "retrieval_times": set(), "scopes": set(), "quality_notes": set(), "before_hashes": set(), "after_hashes": set(), "locators": 0})
        x = source_rollup[sid]
        x["reference_count"] += 1
        x["record_ids"].add(rid)
        if cid: x["claim_ids"].add(cid)
        x["retrieval_times"].add(str(ref.get("retrieved_at_utc", "")))
        x["scopes"].add(json.dumps(scope_value, ensure_ascii=False, sort_keys=True))
        x["quality_notes"].add(quality)
        x["before_hashes"].add(original_hash)
        x["after_hashes"].add(new_hash)
        x["locators"] += int(bool(ref.get("claim_locator")))

    matrix_path = OUT / "record_to_source_reconciliation_matrix.csv"
    with matrix_path.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(ref_rows[0].keys()))
        w.writeheader(); w.writerows(ref_rows)

    source_recon = []
    unresolved = []
    for reg in registry_rows:
        sid = reg["source_id"]
        roll = source_rollup[sid]
        cur = current_rows.get(sid, {})
        durable = verified.get(sid)
        current_status = cur.get("availability", "NOT_CHECKED")
        effective_status = "DURABLE_SOURCE_RESPONSE_VERIFIED" if durable else "UNRESOLVED_DURABLE_ARTIFACT_MISSING"
        source_entry = {
            "source_id": sid,
            "historical_registry_entry": reg,
            "original_published_location": reg.get("url", ""),
            "reference_identity_and_linkage": {
                "reference_count": roll["reference_count"],
                "record_level_and_claim_level_references_included": True,
                "record_ids": sorted(roll["record_ids"]),
                "claim_ids": sorted(roll["claim_ids"]),
                "claim_locators_present_count": roll["locators"],
            },
            "current_url_check": {k: v for k, v in cur.items() if k not in ("local_capture", "sha256")},
            "current_response_digest_not_archive": cur.get("sha256", ""),
            "current_response_digest_label": "TRANSIENT_DIAGNOSTIC_ONLY_NOT_A_DURABLE_ARCHIVE_HASH" if cur.get("sha256") else "NO_BODY_HASH_AVAILABLE",
            "durable_artifact": durable or None,
            "archive_hash_reconciliation": {
                "historical_registry_archive_hash": reg.get("archive_hash", ""),
                "record_reference_hashes_before": sorted(roll["before_hashes"]),
                "record_reference_hashes_after": sorted(roll["after_hashes"]),
                "historical_registry_hash_meaning": "local phase4_source_evidence.md note digest; not source bytes",
                "effective_source_artifact_status": effective_status,
            },
            "retrieval_time_reconciliation": {
                "historical_registry_retrieved_at_utc": reg.get("retrieved_at_utc", ""),
                "record_reference_values": sorted(roll["retrieval_times"]),
                "capture_timestamp_variants": durable["retrieved_at_variants"] if durable else [],
                "action": "Preserve existing record timestamps; historical capture variants remain explicitly unresolved where conflicting." if durable else "Preserve original retrieval values; no new retrieval time inferred from transient check.",
            },
            "scope_quality_registry_consistency": {
                "record_scope_variant_count": len(roll["scopes"]),
                "record_quality_note_variant_count": len(roll["quality_notes"]),
                "claim_specific_scope_differences_preserved": True,
                "quality_notes_preserved_except_evidence_supported_S08_S10_archive_correction": True,
                "historical_registry_snapshot_modified": False,
            },
            "remediation_status": effective_status,
        }
        source_recon.append(source_entry)
        if not durable:
            reason = "No retained exact publisher response bytes support a publisher-byte SHA-256. Current fetch metadata is a transient check only; any body hash is not copied into archive_hash."
            unresolved.append({
                "source_id": sid,
                "title": reg.get("title", ""),
                "published_location": reg.get("url", ""),
                "current_availability": current_status,
                "current_http_status": cur.get("http_status", ""),
                "current_check_at_utc": cur.get("checked_at_utc", current.get("checked_at_utc", "")),
                "transient_response_digest": cur.get("sha256", ""),
                "transient_digest_is_not_archive": True,
                "historical_registry_hash": reg.get("archive_hash", ""),
                "historical_registry_hash_meaning": "local evidence-note digest; not publisher bytes",
                "archive_hash_after": "",
                "affected_reference_count": roll["reference_count"],
                "affected_record_ids": sorted(roll["record_ids"]),
                "affected_claim_ids": sorted(roll["claim_ids"]),
                "claim_unresolved_label_representation": "source_id and explicit non-archival reason in schema-valid unresolved_source_labels string array",
                "reason_unresolved": reason,
                "next_evidence_needed": "Retain and validate exact publisher response bytes or an authenticated, durable source artifact with a documented representation and timestamp. A screenshot/excerpt/local note alone does not qualify as publisher-byte archive evidence.",
            })

    write_json(OUT / "source_registry_reconciliation.json", {
        "phase": "4.2.5",
        "built_at_utc": dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z"),
        "historical_snapshot_path": "phase4.2/migration/source_registry_snapshot.json",
        "historical_snapshot_sha256": sha256(REGISTRY_FILE.read_bytes()),
        "historical_snapshot_modified": False,
        "source_count": len(source_recon),
        "record_count": len(records),
        "reference_count": len(ref_rows),
        "reconciliations": source_recon,
    })
    write_json(OUT / "unresolved_provenance_register.json", {
        "phase": "4.2.5",
        "source_count": len(unresolved),
        "affected_reference_count": sum(x["affected_reference_count"] for x in unresolved),
        "entries": unresolved,
    })

    change_items = []
    for key, ref in sorted(after_ref_by_key.items()):
        rid, cid, sid, kind = key
        before = before_map[key]
        if before.get("archive_hash", "") != ref.get("archive_hash", ""):
            change_items.append({
                "record_id": rid, "claim_id": cid, "reference_kind": kind, "source_id": sid,
                "field": "archive_hash", "before": before.get("archive_hash", ""),
                "after": ref.get("archive_hash", ""),
                "evidence": verified[sid]["path"] if sid in verified else "No source artifact; blank intentionally represents unresolved publisher-byte hash",
            })
    write_json(OUT / "before_after_change_log.json", {
        "phase": "4.2.5",
        "base_commit": "933a96db2e64f8b248d1b8992bfa99f1173bb117",
        "change_count_archive_hash_fields": len(change_items),
        "change_count_quality_notes": changed_quality_notes,
        "new_unresolved_claim_label_count": unresolved_claim_labels,
        "changes": change_items,
        "invariants": {
            "knowledge_states_unchanged": all(d["knowledge_state"] == "DRAFT" for _, d in after_records),
            "approval_states_unchanged": all(d["approval_state"] == "PENDING" for _, d in after_records),
            "historical_registry_unchanged": True,
            "claim_scopes_and_support_verdicts_changed": False,
            "record_reference_retrieval_timestamps_changed": False,
            "review_history_changed": False,
            "PR2_PR7_migration_artifacts_changed": False,
        },
    })

    # Verify canonical round-trip and produce corpus summary.
    canonical = [json.loads(line) for line in CANONICAL.read_text(encoding="utf-8").splitlines() if line.strip()]
    if canonical != [d for _, d in after_records]:
        raise RuntimeError("canonical_records.jsonl is not identical to per-record JSON corpus")
    hash_status = {sid: bool(meta) for sid, meta in verified.items()}
    with (OUT / "record_to_source_reconciliation_matrix.csv").open(encoding="utf-8-sig", newline="") as f:
        csv_rows = list(csv.DictReader(f))
    if len(csv_rows) != 166 or len(source_recon) != 19 or len(records) != 13:
        raise RuntimeError(f"Unexpected corpus inventory: {len(records)} records, {len(source_recon)} sources, {len(csv_rows)} references")
    print(json.dumps({
        "records": len(records), "sources": len(source_recon), "references": len(ref_rows),
        "unresolved_sources": len(unresolved), "unresolved_references": sum(x["affected_reference_count"] for x in unresolved),
        "archive_hash_fields_changed": changed_hashes, "quality_notes_changed": changed_quality_notes,
        "claim_unresolved_labels_added": unresolved_claim_labels, "canonical_matches_records": True,
        "durable_source_hashes": {sid: meta["sha256"] for sid, meta in verified.items()},
        "outputs": [str(p.relative_to(ROOT)) for p in sorted(OUT.iterdir()) if p.is_file()],
    }, indent=2))


if __name__ == "__main__":
    main()
