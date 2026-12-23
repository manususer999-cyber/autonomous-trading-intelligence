#!/usr/bin/env python3
"""Score frozen prompt-only predictions against the separately authored gold key."""
from __future__ import annotations
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PRED = json.loads((ROOT / 'holdout_predictions.json').read_text(encoding='utf-8'))
GOLD = json.loads((ROOT / 'holdout_gold_key.json').read_text(encoding='utf-8'))
K = 3
CORPUS_IDS = [f'K-P4-{i:03d}' for i in range(1,14)]
METHODS = ['legacy_cosine', 'weighted_bm25', 'controlled_alias', 'hybrid']
pred_by_id = {r['id']: r for r in PRED['results']}
gold_by_id = {r['id']: r for r in GOLD['cases']}
assert set(pred_by_id) == set(gold_by_id)
assert len(pred_by_id) == 20

summary = {}
per_case = []
for method in METHODS:
    eligible = [g for g in GOLD['cases'] if g['expected_gate'] == 'OK' and g['expected_ids']]
    relevant_retrieved = 0
    returned_count = 0
    expected_count = 0
    hit_cases = 0
    reciprocal_ranks = []
    tp = fp = fn = tn = 0
    gate_correct = 0
    oos_total = oos_empty = 0
    scope_spill = []
    for g in GOLD['cases']:
        rid = g['id']
        rows = pred_by_id[rid]['methods'][method][:K]
        got = [x['knowledge_id'] for x in rows]
        got_set = set(got)
        exp = set(g['expected_ids'])
        intersection = exp & got_set
        if g['expected_gate'] == 'OK':
            hit_cases += bool(intersection)
            relevant_retrieved += len(intersection)
            returned_count += len(got)
            expected_count += len(exp)
            rank = next((i+1 for i,x in enumerate(got) if x in exp), None)
            reciprocal_ranks.append(1/rank if rank else 0.0)
        # Binary ranking confusion over the entire 13-record corpus for each prompt.
        for cid in CORPUS_IDS:
            predicted = cid in got_set
            relevant = cid in exp
            if predicted and relevant: tp += 1
            elif predicted and not relevant: fp += 1
            elif not predicted and relevant: fn += 1
            else: tn += 1
        predicted_gate = pred_by_id[rid]['gate_prediction'][method]
        gate_correct += predicted_gate == g['expected_gate']
        if g['expected_gate'] == 'OUT_OF_SCOPE':
            oos_total += 1
            oos_empty += not got
        # Surface the narrow source-specific formula outside the one explicitly matching it.
        if 'K-P4-013' in got and rid != 'H13':
            scope_spill.append({'id':rid,'candidate':'K-P4-013'})
        per_case.append({
            'id':rid,'method':method,'expected_gate':g['expected_gate'],'predicted_gate':predicted_gate,
            'expected_ids':sorted(exp),'returned_ids':got,'true_positive_ids':sorted(intersection),
            'false_positive_ids':sorted(got_set-exp),'missed_relevant_ids':sorted(exp-got_set),
            'reciprocal_rank':(1/next((i+1 for i,x in enumerate(got) if x in exp),999999)) if exp & got_set else 0.0,
            'application_error_condition':g['application_error_condition']
        })
    summary[method] = {
        'eligible_queries':len(eligible),
        'hit_cases_at_3':hit_cases,
        'precision_at_3':relevant_retrieved/returned_count if returned_count else 0.0,
        'recall_at_3':relevant_retrieved/expected_count if expected_count else 0.0,
        'mrr_at_3':sum(reciprocal_ranks)/len(reciprocal_ranks) if reciprocal_ranks else 0.0,
        'pooled_fpr_at_3':fp/(fp+tn) if fp+tn else 0.0,
        'confusion_over_20x13':{'TP':tp,'FP':fp,'FN':fn,'TN':tn},
        'gate_exact_matches':gate_correct,
        'gate_accuracy':gate_correct/len(GOLD['cases']),
        'oos_empty_candidate_cases':oos_empty,
        'oos_case_count':oos_total,
        'source_specific_scope_spill_K013_outside_H13':scope_spill,
        'direct_application_error_count':'not_measurable_from_candidate_ids_only'
    }

# Save detailed case-level results and summary; no recalibration or reranking occurs here.
result = {
    'protocol': 'Phase 4.1 preregistered metrics; scoring only after predictions were frozen',
    'top_k':K,
    'metric_definitions':{
        'precision_at_3':'Relevant candidate IDs among retrieved top-3 on OK queries divided by all returned top-3 candidates on OK queries.',
        'recall_at_3':'Relevant candidate IDs retrieved in top-3 on OK queries divided by all gold-relevant IDs for OK queries.',
        'mrr_at_3':'Mean reciprocal rank of first gold-relevant result across OK queries; misses score 0.',
        'pooled_fpr_at_3':'False positives / (false positives + true negatives) over all 20 queries x 13 corpus records, using top-3 membership as predicted relevance.',
        'gate_accuracy':'Exact equality of prompt-only gate label (OK if any candidates, else NO_MATCH) with gold gate labels.',
        'application_error':'Cannot be directly scored because retrieval outputs contain IDs/ranks only, not generated applications or explanations; scope-specific candidate spill is listed separately.'
    },
    'summary':summary,
    'per_case':per_case
}
(ROOT/'holdout_scored_results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
for method, s in summary.items():
    print(method,
          'P@3={:.3f}'.format(s['precision_at_3']),
          'R@3={:.3f}'.format(s['recall_at_3']),
          'MRR@3={:.3f}'.format(s['mrr_at_3']),
          'FPR@3={:.3f}'.format(s['pooled_fpr_at_3']),
          'gate={}/20'.format(s['gate_exact_matches']),
          'hits={}/18'.format(s['hit_cases_at_3']))
print('output='+str(ROOT/'holdout_scored_results.json'))
