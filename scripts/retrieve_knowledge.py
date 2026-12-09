#!/usr/bin/env python3
"""Retrieve approved knowledge from the pinned origin/main index only."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path, PurePosixPath

from knowledge_core import retrieve

INDEX_PATH = "01_KNOWLEDGE/knowledge_index.csv"
MAIN_REF = "origin/main"


def git_text(args: list[str], cwd: Path) -> str:
    return subprocess.check_output(["git", *args], cwd=cwd, text=True, stderr=subprocess.PIPE)


def read_repo_blob(root: Path, commit: str, raw_path: str) -> bytes:
    path = PurePosixPath(raw_path)
    if not raw_path or path.is_absolute() or ".." in path.parts:
        raise ValueError(f"invalid_repository_path:{raw_path!r}")
    return subprocess.check_output(["git", "show", f"{commit}:{raw_path}"], cwd=root, stderr=subprocess.PIPE)


def validate_approved_provenance(root: Path, commit: str, rows: list[dict[str, str]]) -> None:
    required = (
        "source_id", "source_uri", "source_locator", "source_snapshot_path",
        "source_line_start", "source_line_end", "source_sha256", "record_path",
        "approval_reference", "approved_by", "approved_at_utc", "approval_commit",
    )
    for row in rows:
        if row.get("status", "").strip() != "APPROVED" or row.get("knowledge_layer", "").strip() != "OPERATIONAL_KNOWLEDGE":
            continue
        kid = row.get("knowledge_id", "<missing-id>").strip()
        missing = [field for field in required if not row.get(field, "").strip()]
        if missing:
            raise ValueError(f"approved_record_missing_provenance:{kid}:{'|'.join(missing)}")
        approval_commit = row["approval_commit"].strip()
        if not re.fullmatch(r"[0-9a-f]{40}", approval_commit):
            raise ValueError(f"invalid_approval_commit:{kid}")
        subprocess.check_call(["git", "cat-file", "-e", f"{approval_commit}^{{commit}}"], cwd=root, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        source = read_repo_blob(root, commit, row["source_snapshot_path"].strip())
        if not re.fullmatch(r"[0-9a-f]{64}", row["source_sha256"].strip()):
            raise ValueError(f"invalid_source_sha256:{kid}")
        if hashlib.sha256(source).hexdigest() != row["source_sha256"].strip():
            raise ValueError(f"source_sha256_mismatch:{kid}")
        try:
            start, end = int(row["source_line_start"]), int(row["source_line_end"])
            line_count = len(source.decode("utf-8").splitlines())
        except (UnicodeDecodeError, ValueError) as exc:
            raise ValueError(f"invalid_source_lines:{kid}") from exc
        if start < 1 or end < start or end > line_count:
            raise ValueError(f"source_line_range_invalid:{kid}")
        read_repo_blob(root, commit, row["record_path"].strip())


def load_pinned_main_index(root: Path, expected_commit: str) -> tuple[list[dict[str, str]], dict[str, object]]:
    actual = git_text(["rev-parse", MAIN_REF], root).strip()
    if actual != expected_commit:
        raise ValueError(f"main_commit_mismatch: expected {expected_commit}, found {actual}")
    present = subprocess.run(["git", "cat-file", "-e", f"{actual}:{INDEX_PATH}"], cwd=root, capture_output=True)
    if present.returncode != 0:
        return [], {
            "ref": MAIN_REF,
            "commit": actual,
            "index_path": INDEX_PATH,
            "index_present": False,
            "index_sha256": None,
            "record_count": 0,
            "knowledge_source": "origin/main only",
        }
    raw = subprocess.check_output(["git", "show", f"{actual}:{INDEX_PATH}"], cwd=root)
    decoded = raw.decode("utf-8-sig")
    rows = list(csv.DictReader(decoded.splitlines()))
    validate_approved_provenance(root, actual, rows)
    return rows, {
        "ref": MAIN_REF,
        "commit": actual,
        "index_path": INDEX_PATH,
        "index_present": True,
        "index_sha256": hashlib.sha256(raw).hexdigest(),
        "record_count": len(rows),
        "knowledge_source": "origin/main only",
    }


def build_receipt(packet: dict[str, object], records: list[dict[str, str]], source_meta: dict[str, object]) -> dict[str, object]:
    selected, excluded = retrieve(records, packet)
    expected_value = packet.get("expected_main_approved_ids")
    expected = sorted(set(expected_value)) if isinstance(expected_value, list) else None
    retrieved_ids = sorted(item["knowledge_id"] for item in selected)
    expected_set = set(expected or [])
    retrieved_set = set(retrieved_ids)
    missed = sorted(expected_set - retrieved_set) if expected is not None else None
    false_retrievals = sorted(retrieved_set - expected_set) if expected is not None else None
    precision = None if not retrieved_set or expected is None else len(retrieved_set & expected_set) / len(retrieved_set)
    recall = None if not expected_set or expected is None else len(retrieved_set & expected_set) / len(expected_set)
    return {
        "packet_id": packet.get("packet_id"),
        "source": source_meta,
        "result": "retrieved" if selected else "no_approved_knowledge_available",
        "retrieved": selected,
        "excluded": excluded,
        "expected_main_approved_ids": expected,
        "missed_expected_ids": missed,
        "missed_ids_unlabelled": expected is None,
        "false_retrieval_ids": false_retrievals,
        "metrics": {
            "precision": precision,
            "recall": recall,
            "status": "not_calculable_zero_denominator" if precision is None or recall is None else "calculated",
            "retrieved_count": len(retrieved_set),
            "expected_count": None if expected is None else len(expected_set),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--main-commit", required=True, help="Exact commit SHA expected at origin/main")
    parser.add_argument("--packets", required=True, type=Path, help="JSON file containing unlabeled retrieval packets")
    parser.add_argument("--output", type=Path, help="Optional path for the JSON receipts")
    args = parser.parse_args()

    try:
        root = Path(git_text(["rev-parse", "--show-toplevel"], Path.cwd()).strip())
        records, source_meta = load_pinned_main_index(root, args.main_commit)
        packet_doc = json.loads(args.packets.read_text(encoding="utf-8"))
        packets = packet_doc.get("packets")
        if not isinstance(packets, list):
            raise ValueError("packets_file_must_contain_list")
        receipts = [build_receipt(packet, records, source_meta) for packet in packets]
        result = {
            "run_type": "actual_main_corpus_retrieval",
            "knowledge_source": source_meta,
            "packet_count": len(receipts),
            "approved_retrieved_total": sum(len(item["retrieved"]) for item in receipts),
            "receipts": receipts,
            "aggregate_metrics": {
                "precision": None,
                "recall": None,
                "status": "not_calculable_zero_denominator" if not records else "requires_labelled_gold_set",
                "reason": "The pinned main index has no approved concepts or labelled positive retrievals." if not records else "Per-packet expected IDs must be independently labelled.",
            },
        }
        rendered = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(rendered, encoding="utf-8")
        sys.stdout.write(rendered)
        return 0
    except (subprocess.CalledProcessError, OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"retrieval_failed_closed: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
