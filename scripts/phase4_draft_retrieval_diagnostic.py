#!/usr/bin/env python3
"""Diagnostic lexical retrieval for the unapproved Phase 4 corpus.

This is not a production retriever and does not measure model skill or trading value.
Operational mode admits only APPROVED + OPERATIONAL_KNOWLEDGE rows from the selected root.
"""
from __future__ import annotations
import argparse
import csv
import json
import math
import re
from collections import Counter
from pathlib import Path

TOKEN_RE = re.compile(r"[^\W_]+", re.UNICODE)
STOP = {
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "do", "does", "from", "for", "how", "i", "if", "in", "is", "it", "may", "of", "on", "or", "the", "this", "to", "use", "using", "what", "when", "which", "with", "you", "your",
    "من", "في", "على", "إلى", "الى", "هو", "هي", "هذا", "هذه", "ذلك", "ما", "هل", "أن", "او", "أو", "و", "ثم", "قد", "لا", "كيف", "كان", "كل", "عن", "مع", "بين", "بعد", "قبل", "حتى", "لها", "له", "إذا", "اذا",
}


def tokens(text: str) -> list[str]:
    return [t.casefold() for t in TOKEN_RE.findall(text) if len(t) > 1 and t.casefold() not in STOP]


def load_corpus(root: Path) -> list[dict]:
    index = root / "01_KNOWLEDGE/knowledge_index.csv"
    with index.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    records = []
    for row in rows:
        path = root / row["record_path"]
        text = path.read_text(encoding="utf-8")
        record_id = row["knowledge_id"]
        pattern = re.compile(rf"(?ms)^## {re.escape(record_id)}\s+—.*?(?=^## K-P4-|\Z)")
        match = pattern.search(text)
        section = match.group(0) if match else ""
        row["_text"] = " ".join([row.get("title", ""), row.get("concept_tags", ""), row.get("notes", ""), section])
        row["_tokens"] = Counter(tokens(row["_text"]))
        records.append(row)
    return records


def cosine_score(query_terms: Counter, doc_terms: Counter, idf: dict[str, float]) -> float:
    q = {term: count * idf.get(term, 1.0) for term, count in query_terms.items()}
    d = {term: count * idf.get(term, 1.0) for term, count in doc_terms.items()}
    shared = set(q) & set(d)
    if not shared:
        return 0.0
    dot = sum(q[t] * d[t] for t in shared)
    qnorm = math.sqrt(sum(v * v for v in q.values()))
    dnorm = math.sqrt(sum(v * v for v in d.values()))
    return dot / (qnorm * dnorm) if qnorm and dnorm else 0.0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--queries", type=Path, default=Path("tests/fixtures/phase4_unlabeled_queries.json"))
    parser.add_argument("--gold", type=Path, default=Path("tests/fixtures/phase4_retrieval_gold.csv"))
    parser.add_argument("--mode", choices=("diagnostic", "operational"), default="diagnostic")
    parser.add_argument("--output", type=Path, default=Path("/tmp/phase4_retrieval_results.json"))
    parser.add_argument("--top-k", type=int, default=3)
    args = parser.parse_args()
    root = args.root.resolve()
    query_path = args.queries if args.queries.is_absolute() else root / args.queries
    gold_path = args.gold if args.gold.is_absolute() else root / args.gold
    records = load_corpus(root)
    queries = json.loads(query_path.read_text(encoding="utf-8"))
    with gold_path.open(encoding="utf-8-sig", newline="") as f:
        gold = {r["case_id"]: r for r in csv.DictReader(f)}
    docs = [r["_tokens"] for r in records]
    df = Counter(term for doc in docs for term in doc.keys())
    idf = {term: math.log((len(docs) + 1) / (count + 1)) + 1 for term, count in df.items()}
    outputs = []
    for packet in queries:
        qterms = Counter(tokens(packet["prompt"]))
        ranked = sorted(((cosine_score(qterms, r["_tokens"], idf), r) for r in records), key=lambda x: (-x[0], x[1]["knowledge_id"]))
        if args.mode == "operational":
            ranked = [(s, r) for s, r in ranked if r["verification_status"] == "APPROVED" and r["knowledge_layer"] == "OPERATIONAL_KNOWLEDGE"]
        candidates = [(s, r) for s, r in ranked if s >= 0.06][:args.top_k]
        missing = sorted(set(packet.get("required_fields", [])) - set(packet.get("available_fields", [])))
        ql = packet["prompt"].casefold()
        if missing:
            gate = "INSUFFICIENT_DATA"
        elif re.search(r"every exchange|all exchanges|global market", ql) and "venue" in packet.get("available_fields", []):
            gate = "OUT_OF_SCOPE"
        elif not candidates:
            gate = "NO_MATCH"
        else:
            gate = "OK"
        expected = [x for x in gold[packet["case_id"]]["expected_ids"].split(";") if x]
        outputs.append({
            "case_id": packet["case_id"], "mode": args.mode, "gate": gate,
            "missing_fields": missing,
            "returned": [{"knowledge_id": r["knowledge_id"], "status": r["verification_status"], "layer": r["knowledge_layer"], "score": round(s, 4)} for s, r in candidates],
            "expected_ids_for_evaluation_only": expected,
            "expected_gate_for_evaluation_only": gold[packet["case_id"]]["expected_gate"],
        })
    approved_count = sum(r["verification_status"] == "APPROVED" and r["knowledge_layer"] == "OPERATIONAL_KNOWLEDGE" for r in records)
    outputs = {
        "run_label": "diagnostic_on_unapproved_corpus" if args.mode == "diagnostic" else "operational_gate_check",
        "corpus_root": str(root), "mode": args.mode, "record_count": len(records),
        "approved_operational_record_count": approved_count,
        "queries": outputs,
        "limits": ["Synthetic author-created packets and gold labels; not independent or blind evidence of semantic model skill.", "Lexical cosine retrieval only; no language model or market outcomes.", "Scores are ranking diagnostics, not probabilities."],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(outputs, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.mode == "operational":
        returned = sum(len(q["returned"]) for q in outputs["queries"])
        passed = approved_count == 0 and returned == 0
        print(f"mode=operational; approved_operational={approved_count}; returned_records={returned}; status_gate={'PASS' if passed else 'FAIL'}")
        print(f"results={args.output}")
        return 0 if passed else 1
    gates_ok = sum(q["gate"] == q["expected_gate_for_evaluation_only"] for q in outputs["queries"])
    applicable = [q for q in outputs["queries"] if q["expected_gate_for_evaluation_only"] == "OK" and q["expected_ids_for_evaluation_only"]]
    hits = sum(bool(set(q["expected_ids_for_evaluation_only"]) & {r["knowledge_id"] for r in q["returned"]}) for q in applicable)
    print(f"mode=diagnostic; records={len(records)}; approved_operational={approved_count}")
    print(f"synthetic gate expectation matches={gates_ok}/{len(outputs['queries'])}")
    print(f"applicable synthetic cases with >=1 expected record in top-{args.top_k}={hits}/{len(applicable)}")
    print(f"results={args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
