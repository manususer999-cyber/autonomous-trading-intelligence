#!/usr/bin/env python3
"""Run preregistered retrieval methods on prompt-only holdout input.

This harness intentionally does not read a gold key, query labels, or development
questions. It imports scoring functions from the frozen PR #8 diagnostic script.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path

AUDIT = Path(__file__).resolve().parent
DEFAULT_ROOT = Path('/tmp/ati-phase4.1-pr8')
PROMPTS = AUDIT / 'holdout_prompts.jsonl'
OUT = AUDIT / 'holdout_predictions.json'
FROZEN_FILES = [
    'scripts/phase4_search_config.json',
    'scripts/phase4_draft_retrieval_diagnostic.py',
    '01_KNOWLEDGE/knowledge_index.csv',
    '01_KNOWLEDGE/search_aliases.csv',
]


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_diag(root: Path):
    path = root / 'scripts/phase4_draft_retrieval_diagnostic.py'
    spec = importlib.util.spec_from_file_location('phase4_diag_frozen', path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def read_prompts(path: Path) -> list[dict]:
    rows = [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]
    if len(rows) != 20 or len({r['id'] for r in rows}) != 20:
        raise ValueError('Expected exactly 20 unique prompt-only rows')
    if any(set(r) != {'id', 'prompt'} for r in rows):
        raise ValueError('Prompt input must contain only id and prompt; labels/metadata are forbidden')
    return rows


def read_aliases(root: Path, normalize) -> dict[str, list[str]]:
    result: dict[str, list[str]] = {}
    with (root / '01_KNOWLEDGE/search_aliases.csv').open(encoding='utf-8-sig', newline='') as f:
        for row in csv.DictReader(f):
            result.setdefault(row['knowledge_id'], []).append(normalize(row['alias']))
    return result


def alias_counts(prompt: str, aliases: dict[str, list[str]], normalize) -> dict[str, int]:
    text = normalize(prompt)
    counts: dict[str, int] = {}
    for cid, values in aliases.items():
        matched = 0
        for alias in values:
            # Exact normalized phrase with word boundaries; count each catalog alias once.
            phrase = r'(?<!\w)' + r'\s+'.join(re.escape(t) for t in alias.split()) + r'(?!\w)'
            if re.search(phrase, text, flags=re.UNICODE):
                matched += 1
        if matched:
            counts[cid] = matched
    return counts


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, default=DEFAULT_ROOT)
    parser.add_argument('--prompts', type=Path, default=PROMPTS)
    parser.add_argument('--output', type=Path, default=OUT)
    args = parser.parse_args()
    root = args.root.resolve()
    prompts_path = args.prompts.resolve()
    diag = load_diag(root)
    records = diag.load_corpus(root)
    config = json.loads((root / 'scripts/phase4_search_config.json').read_text(encoding='utf-8'))
    stats = diag.build_field_stats(records)
    rows = read_prompts(prompts_path)
    aliases = read_aliases(root, diag.normalize)
    weights = config['field_weights']
    k1, b = config['bm25']['k1'], config['bm25']['b']

    legacy_df = diag.Counter(term for row in records for term in row['_legacy_tokens'].keys())
    legacy_idf = {term: __import__('math').log((len(records) + 1) / (count + 1)) + 1 for term, count in legacy_df.items()}
    output_rows = []
    for packet in rows:
        prompt = packet['prompt']
        weighted_query = diag.Counter(diag.tokens(prompt))
        legacy_query = diag.Counter(diag.legacy_tokens(prompt))
        matched_aliases = alias_counts(prompt, aliases, diag.normalize)
        scored = {'legacy_cosine': [], 'weighted_bm25': []}
        for record in records:
            score = diag.legacy_cosine(legacy_query, record['_legacy_tokens'], legacy_idf)
            if score > 0.06:
                scored['legacy_cosine'].append((score, record['knowledge_id'], record['verification_status']))
            score, details = diag.weighted_bm25(weighted_query, record, stats, weights, k1, b)
            if score > 0.0:
                scored['weighted_bm25'].append((score, record['knowledge_id'], record['verification_status'], details))
        scored['legacy_cosine'].sort(key=lambda x: (-x[0], x[1]))
        scored['weighted_bm25'].sort(key=lambda x: (-x[0], x[1]))
        alias_rank = sorted(matched_aliases.items(), key=lambda x: (-x[1], x[0]))

        def pack(items, method):
            result = []
            for item in items[:3]:
                if method == 'weighted_bm25':
                    score, cid, status, details = item
                    result.append({'knowledge_id': cid, 'status': status, 'score': round(score, 6), 'field_scores': details})
                elif method == 'legacy_cosine':
                    score, cid, status = item
                    result.append({'knowledge_id': cid, 'status': status, 'score': round(score, 6)})
                else:
                    cid, count = item
                    result.append({'knowledge_id': cid, 'status': next(r['verification_status'] for r in records if r['knowledge_id'] == cid), 'alias_match_count': count})
            return result

        alias_candidates = pack(alias_rank, 'alias')
        bm25_by_id = {cid: (score, status, details) for score, cid, status, details in scored['weighted_bm25']}
        all_ids = set(matched_aliases) | set(bm25_by_id)
        hybrid_ids = sorted(all_ids, key=lambda cid: (
            0 if cid in matched_aliases else 1,
            -bm25_by_id.get(cid, (0.0, '', {}))[0],
            -matched_aliases.get(cid, 0),
            cid,
        ))
        hybrid = []
        for cid in hybrid_ids[:3]:
            score, status, details = bm25_by_id.get(cid, (0.0, next(r['verification_status'] for r in records if r['knowledge_id'] == cid), {}))
            hybrid.append({'knowledge_id': cid, 'status': status, 'weighted_bm25_score': round(score, 6), 'alias_match_count': matched_aliases.get(cid, 0), 'field_scores': details})

        methods = {
            'legacy_cosine': pack(scored['legacy_cosine'], 'legacy_cosine'),
            'weighted_bm25': pack(scored['weighted_bm25'], 'weighted_bm25'),
            'controlled_alias': alias_candidates,
            'hybrid': hybrid,
        }
        # Prompt-only gate reproduces the existing narrow deterministic gate behavior.
        # No required/available field labels are passed; no candidate means NO_MATCH.
        gate = {}
        for method, candidates in methods.items():
            gate[method] = 'OK' if candidates else 'NO_MATCH'
        output_rows.append({'id': packet['id'], 'gate_prediction': gate, 'methods': methods})

    metadata = {
        'protocol': 'Phase 4.1 preregistration dated 2026-12-12 UTC',
        'input_file': str(prompts_path),
        'prompt_sha256': sha(prompts_path),
        'rows': len(rows),
        'corpus_head': 'bc535e5423c62adb9fef80670efe436cbbcee426',
        'main_head': '7cd2c09840a898d75aa5b3da7550eba292be50a7',
        'frozen_artifact_sha256': {p: sha(root / p) for p in FROZEN_FILES},
        'methods': ['legacy_cosine', 'weighted_bm25', 'controlled_alias', 'hybrid'],
        'top_k': 3,
        'thresholds': {'legacy_cosine': 0.06, 'weighted_bm25': 0.0, 'controlled_alias': 'at_least_one_exact_alias', 'hybrid': 'alias_presence_then_weighted_bm25_then_alias_count_then_id'},
        'gold_or_development_question_files_read': False,
        'semantic_retrieval': 'not run; no configured embedding/vector endpoint in PR #8',
        'gate_note': 'Prompt-only deterministic gate: candidate presence yields OK, otherwise NO_MATCH. No field-availability metadata or learned out-of-scope classifier is used.',
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps({'metadata': metadata, 'results': output_rows}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f"rows={len(output_rows)}; methods=4; top_k=3; prompt_sha256={metadata['prompt_sha256']}; output={args.output}")
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
