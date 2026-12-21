#!/usr/bin/env python3
"""Retrieve eligible Phase 4 knowledge from the exact pinned origin/main corpus."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys
from typing import Any

from knowledge_core import RuntimeIntegrityError, load_pinned_main, retrieve


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--main-commit", required=True, help="Exact commit SHA expected at origin/main")
    parser.add_argument("--packets", required=True, type=Path, help="JSON file containing a list of retrieval packets")
    parser.add_argument("--output", type=Path, help="Optional path for JSON receipts")
    parser.add_argument("--top-k", type=int, default=10)
    return parser


def _render(packet: dict[str, Any], records: tuple[dict[str, Any], ...], corpus: Any, top_k: int) -> dict[str, Any]:
    selected, excluded = retrieve(records, corpus, packet, top_k=top_k)
    return {
        "packet_id": packet.get("packet_id"),
        "pinned_source": f"origin/main@{corpus.commit}",
        "result": "retrieved" if selected else "no_eligible_canonical_records",
        "retrieved": selected,
        "excluded": excluded,
        "legacy_fallback": False,
    }


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    if args.top_k < 1 or args.top_k > 100:
        print(json.dumps({"status": "BLOCKED", "error": "top_k_out_of_range"}), file=sys.stderr)
        return 2
    try:
        root = Path(subprocess.check_output(["git", "rev-parse", "--show-toplevel"], cwd=Path.cwd(), text=True).strip())
        packet_doc: Any = json.loads(args.packets.read_text(encoding="utf-8"))
        packets = packet_doc.get("packets") if isinstance(packet_doc, dict) else None
        if not isinstance(packets, list) or not all(isinstance(packet, dict) for packet in packets):
            raise RuntimeIntegrityError("packets_file_must_contain_object_list")
        corpus = load_pinned_main(root, args.main_commit)
        if not corpus.records:
            result = {
                "run_type": "canonical_main_corpus_retrieval",
                "status": "BLOCKED_NO_CANONICAL_DATA",
                "pinned_source": f"origin/main@{corpus.commit}",
                "canonical_path": "phase4.2/migration/canonical_records.jsonl",
                "packet_count": len(packets),
                "receipts": [],
                "message": "Pinned main has no canonical Phase 4.2 JSONL records; no legacy fallback was attempted.",
            }
            rendered = json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
            if args.output:
                args.output.parent.mkdir(parents=True, exist_ok=True)
                args.output.write_text(rendered, encoding="utf-8")
            sys.stdout.write(rendered)
            return 3
        receipts = [_render(packet, corpus.records, corpus, args.top_k) for packet in packets]
        result = {
            "run_type": "canonical_main_corpus_retrieval",
            "status": "OK" if any(item["retrieved"] for item in receipts) else "NO_ELIGIBLE_CANONICAL_RECORDS",
            "pinned_source": f"origin/main@{corpus.commit}",
            "canonical_path": "phase4.2/migration/canonical_records.jsonl",
            "packet_count": len(receipts),
            "approved_retrieved_total": sum(len(item["retrieved"]) for item in receipts),
            "receipts": receipts,
            "legacy_fallback": False,
        }
        rendered = json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(rendered, encoding="utf-8")
        sys.stdout.write(rendered)
        return 0
    except (subprocess.CalledProcessError, OSError, ValueError, RuntimeIntegrityError, json.JSONDecodeError) as exc:
        print(json.dumps({"status": "BLOCKED", "error": str(exc)}, ensure_ascii=False, sort_keys=True), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
