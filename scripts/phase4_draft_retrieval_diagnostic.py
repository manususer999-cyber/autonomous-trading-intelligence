#!/usr/bin/env python3
"""Diagnostic retrieval over unapproved Phase 4 records.

Weighted mode uses per-field BM25 with experimental, uncalibrated field weights.
Legacy mode preserves the previous combined-text cosine baseline. Neither mode is
an operational knowledge source or evidence of semantic ability or trading value.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import re
import unicodedata
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "scripts/phase4_search_config.json"
SEARCH_FIELDS = [
    "search_title",
    "search_tags",
    "search_definition",
    "search_application_conditions",
    "search_limitations",
    "search_examples",
]
TOKEN_RE = re.compile(r"[^\W_]+", re.UNICODE)
STOP = {
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "do", "does", "from", "for", "how", "i", "if", "in", "is", "it", "may", "of", "on", "or", "the", "this", "to", "use", "using", "what", "when", "which", "with", "you", "your",
    "من", "في", "على", "إلى", "الى", "هو", "هي", "هذا", "هذه", "ذلك", "ما", "هل", "أن", "او", "أو", "و", "ثم", "قد", "لا", "كيف", "كان", "كل", "عن", "مع", "بين", "بعد", "قبل", "حتى", "لها", "له", "إذا", "اذا",
}
ALEF_MAP = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي"})


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).casefold().translate(ALEF_MAP)
    text = text.replace("ـ", "")
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")
    return text


def tokens(text: str) -> list[str]:
    return [t for t in TOKEN_RE.findall(normalize(text)) if len(t) > 1 and t not in STOP]


def legacy_tokens(text: str) -> list[str]:
    """Tokenizer used by the pre-v1 lexical diagnostic, retained for comparison."""
    return [t.casefold() for t in TOKEN_RE.findall(text) if len(t) > 1 and t.casefold() not in STOP]


def extract_card(text: str, record_id: str) -> str:
    match = re.search(rf"(?ms)^## {re.escape(record_id)}\s+—.*?(?=^## K-P4-|\Z)", text)
    return match.group(0) if match else ""


def load_corpus(root: Path) -> list[dict]:
    index = root / "01_KNOWLEDGE/knowledge_index.csv"
    with index.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    missing_fields = [field for field in SEARCH_FIELDS if field not in (rows[0] if rows else {})]
    if missing_fields:
        raise ValueError(f"Index is missing weighted-search fields: {missing_fields}")
    record_path = root / "01_KNOWLEDGE/core_principles/phase4_knowledge_core_drafts.md"
    record_text = record_path.read_text(encoding="utf-8")
    for row in rows:
        if any(not row.get(field, "").strip() for field in SEARCH_FIELDS):
            raise ValueError(f"Empty weighted-search field for {row.get('knowledge_id')}")
        section = extract_card(record_text, row["knowledge_id"])
        row["_legacy_tokens"] = Counter(legacy_tokens(" ".join([
            row.get("title", ""), row.get("concept_tags", ""), row.get("notes", ""), section
        ])))
        row["_field_tokens"] = {field: Counter(tokens(row[field])) for field in SEARCH_FIELDS}
    return rows


def build_field_stats(records: list[dict]) -> dict[str, dict]:
    result: dict[str, dict] = {}
    n_docs = len(records)
    for field in SEARCH_FIELDS:
        lengths = [sum(record["_field_tokens"][field].values()) for record in records]
        avg_len = (sum(lengths) / len(lengths)) if lengths else 1.0
        df: Counter[str] = Counter()
        for record in records:
            df.update(record["_field_tokens"][field].keys())
        result[field] = {"avg_len": avg_len or 1.0, "df": df, "n_docs": n_docs}
    return result


def weighted_bm25(
    query: Counter[str], record: dict, stats: dict[str, dict], weights: dict[str, float], k1: float, b: float
) -> tuple[float, dict[str, dict[str, float]]]:
    field_details: dict[str, dict[str, float]] = {}
    total = 0.0
    for field in SEARCH_FIELDS:
        tf_map = record["_field_tokens"][field]
        doc_len = sum(tf_map.values())
        field_stat = stats[field]
        raw = 0.0
        for term, qtf in query.items():
            tf = tf_map.get(term, 0)
            if not tf:
                continue
            df = field_stat["df"].get(term, 0)
            n_docs = field_stat["n_docs"]
            idf = math.log(1.0 + (n_docs - df + 0.5) / (df + 0.5))
            norm = tf + k1 * (1.0 - b + b * doc_len / field_stat["avg_len"])
            raw += qtf * idf * (tf * (k1 + 1.0) / norm)
        contribution = weights[field] * raw
        field_details[field] = {
            "weight": weights[field],
            "raw_bm25": round(raw, 6),
            "weighted_contribution": round(contribution, 6),
        }
        total += contribution
    return total, field_details


def legacy_cosine(query: Counter[str], doc: Counter[str], idf: dict[str, float]) -> float:
    q = {term: count * idf.get(term, 1.0) for term, count in query.items()}
    d = {term: count * idf.get(term, 1.0) for term, count in doc.items()}
    shared = set(q) & set(d)
    if not shared:
        return 0.0
    dot = sum(q[t] * d[t] for t in shared)
    qnorm = math.sqrt(sum(v * v for v in q.values()))
    dnorm = math.sqrt(sum(v * v for v in d.values()))
    return dot / (qnorm * dnorm) if qnorm and dnorm else 0.0


def diagnostic_metrics(queries: list[dict], top_k: int) -> dict[str, float | int]:
    gate_matches = sum(q["gate"] == q["expected_gate_for_evaluation_only"] for q in queries)
    applicable = [q for q in queries if q["expected_gate_for_evaluation_only"] == "OK" and q["expected_ids_for_evaluation_only"]]
    hit_cases = 0
    relevant_retrieved = 0
    retrieved_total = 0
    expected_total = 0
    for row in applicable:
        expected = set(row["expected_ids_for_evaluation_only"])
        returned = {item["knowledge_id"] for item in row["returned"][:top_k]}
        relevant_retrieved += len(expected & returned)
        retrieved_total += len(row["returned"][:top_k])
        expected_total += len(expected)
        hit_cases += bool(expected & returned)
    return {
        "gate_matches": gate_matches,
        "gate_total": len(queries),
        "applicable_hit_cases": hit_cases,
        "applicable_case_total": len(applicable),
        "relevant_records_retrieved": relevant_retrieved,
        "expected_record_total": expected_total,
        "precision_at_k": relevant_retrieved / retrieved_total if retrieved_total else 0.0,
        "recall_at_k": relevant_retrieved / expected_total if expected_total else 0.0,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--queries", type=Path, default=Path("tests/fixtures/phase4_unlabeled_queries.json"))
    parser.add_argument("--gold", type=Path, default=Path("tests/fixtures/phase4_retrieval_gold.csv"))
    parser.add_argument("--mode", choices=("diagnostic", "operational"), default="diagnostic")
    parser.add_argument("--scoring", choices=("weighted", "legacy"), default="weighted")
    parser.add_argument("--output", type=Path, default=Path("/tmp/phase4_retrieval_results.json"))
    parser.add_argument("--top-k", type=int, default=3)
    parser.add_argument("--min-score", type=float, default=None)
    args = parser.parse_args()
    root = args.root.resolve()
    query_path = args.queries if args.queries.is_absolute() else root / args.queries
    gold_path = args.gold if args.gold.is_absolute() else root / args.gold
    config_path = root / "scripts/phase4_search_config.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    weights = config["field_weights"]
    k1, b = config["bm25"]["k1"], config["bm25"]["b"]
    min_score = args.min_score if args.min_score is not None else (
        0.06 if args.scoring == "legacy" else config["candidate_policy"]["minimum_score"]
    )
    records = load_corpus(root)
    stats = build_field_stats(records)
    queries = json.loads(query_path.read_text(encoding="utf-8"))
    with gold_path.open(encoding="utf-8-sig", newline="") as stream:
        gold = {row["case_id"]: row for row in csv.DictReader(stream)}

    legacy_df: Counter[str] = Counter(term for row in records for term in row["_legacy_tokens"].keys())
    legacy_idf = {term: math.log((len(records) + 1) / (count + 1)) + 1 for term, count in legacy_df.items()}
    results = []
    for packet in queries:
        query = Counter(tokens(packet["prompt"])) if args.scoring == "weighted" else Counter(legacy_tokens(packet["prompt"]))
        ranked = []
        for record in records:
            if args.mode == "operational" and not (
                record["verification_status"] == "APPROVED" and record["knowledge_layer"] == "OPERATIONAL_KNOWLEDGE"
            ):
                continue
            if args.scoring == "weighted":
                score, field_details = weighted_bm25(query, record, stats, weights, k1, b)
            else:
                score = legacy_cosine(query, record["_legacy_tokens"], legacy_idf)
                field_details = {}
            if score > min_score:
                ranked.append((score, record, field_details))
        ranked.sort(key=lambda item: (-item[0], item[1]["knowledge_id"]))
        candidates = [
            {
                "knowledge_id": record["knowledge_id"],
                "status": record["verification_status"],
                "layer": record["knowledge_layer"],
                "score": round(score, 6),
                "field_scores": details,
            }
            for score, record, details in ranked[:args.top_k]
        ]
        missing = sorted(set(packet.get("required_fields", [])) - set(packet.get("available_fields", [])))
        prompt_lower = packet["prompt"].casefold()
        if missing:
            gate = "INSUFFICIENT_DATA"
        elif re.search(r"every exchange|all exchanges|global market", prompt_lower) and "venue" in packet.get("available_fields", []):
            gate = "OUT_OF_SCOPE"
        elif not candidates:
            gate = "NO_MATCH"
        else:
            gate = "OK"
        results.append({
            "case_id": packet["case_id"],
            "mode": args.mode,
            "scoring": args.scoring,
            "gate": gate,
            "missing_fields": missing,
            "returned": candidates,
            "expected_ids_for_evaluation_only": [x for x in gold[packet["case_id"]]["expected_ids"].split(";") if x],
            "expected_gate_for_evaluation_only": gold[packet["case_id"]]["expected_gate"],
        })

    approved_count = sum(r["verification_status"] == "APPROVED" and r["knowledge_layer"] == "OPERATIONAL_KNOWLEDGE" for r in records)
    metrics = diagnostic_metrics(results, args.top_k)
    output = {
        "run_label": "diagnostic_on_unapproved_corpus" if args.mode == "diagnostic" else "operational_gate_check",
        "corpus_root": str(root),
        "mode": args.mode,
        "scoring": args.scoring,
        "scoring_version": config["schema_version"] if args.scoring == "weighted" else "legacy-combined-cosine",
        "field_weights": weights if args.scoring == "weighted" else None,
        "bm25": config["bm25"] if args.scoring == "weighted" else None,
        "minimum_score": min_score,
        "record_count": len(records),
        "approved_operational_record_count": approved_count,
        "diagnostic_metrics": metrics,
        "queries": results,
        "limits": [
            "Synthetic author-created packets and gold labels; not independent or blind evidence of semantic model skill.",
            "Lexical retrieval only; no language model or market outcomes. Scores are ranking diagnostics, not probabilities.",
            "Initial field weights and BM25 parameters are experimental and uncalibrated; the current prompt set must not be used to tune them and then reported as holdout evidence.",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.mode == "operational":
        returned = sum(len(row["returned"]) for row in results)
        passed = approved_count == 0 and returned == 0
        print(f"mode=operational; approved_operational={approved_count}; returned_records={returned}; status_gate={'PASS' if passed else 'FAIL'}")
        print(f"results={args.output}")
        return 0 if passed else 1
    print(f"mode=diagnostic; scoring={args.scoring}; records={len(records)}; gate_matches={metrics['gate_matches']}/{metrics['gate_total']}")
    print(f"applicable hit cases@{args.top_k}={metrics['applicable_hit_cases']}/{metrics['applicable_case_total']}; precision@{args.top_k}={metrics['precision_at_k']:.3f}; recall@{args.top_k}={metrics['recall_at_k']:.3f}")
    print(f"results={args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
