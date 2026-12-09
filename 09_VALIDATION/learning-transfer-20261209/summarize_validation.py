#!/usr/bin/env python3
"""Summarize frozen blind scores after joining the sealed X/Y mapping."""
import csv, json, statistics
from pathlib import Path
ROOT=Path(__file__).resolve().parent
ASSIGN=json.loads((ROOT/'sealed'/'blind_assignment.json').read_text(encoding='utf-8'))['assignments']
OUT=ROOT/'results'; OUT.mkdir(exist_ok=True)
DIMS=['structure','scenario_paths','invalidation','levels_and_triggers','volume_obv','risk_rr','knowledge_retrieval','incremental_analytical_value']
manifest=json.loads((ROOT/'sealed'/'postcut_raw'/'postcut_data_manifest.json').read_text(encoding='utf-8'))
bycase={x['case_id']:x for x in manifest['cases']}
case_rows=[]; phase_scores={p:{d:[] for d in DIMS} for p in ['Baseline','Knowledge Transfer']}
for a in ASSIGN:
    v=json.loads((ROOT/'sealed'/'blind_evaluations'/f"{a['packet_id']}.json").read_text(encoding='utf-8'))
    b_label='X' if a['X']=='Baseline' else 'Y'; t_label='X' if a['X']=='Knowledge Transfer' else 'Y'
    b_scores=v[f'score_{b_label}']; t_scores=v[f'score_{t_label}']
    b_trace=v[f'trace_{b_label}']; t_trace=v[f'trace_{t_label}']
    dat=bycase[a['case_id']]
    for d in DIMS:
        phase_scores['Baseline'][d].append(b_scores[d]['score'])
        phase_scores['Knowledge Transfer'][d].append(t_scores[d]['score'])
    case_rows.append({
      'packet_id':a['packet_id'],'case_id':a['case_id'],'symbol':dat['subject_symbol'],'cutoff_utc':dat['cutoff_utc'],
      'endpoint_class':v['endpoint_outcome_class'],'subject_return_pct':dat['subject_return_pct'],'btc_return_pct':dat['btc_return_pct'],'relative_return_pct':dat['relative_return_pct'],
      'baseline_alignment':b_trace['endpoint_direction_match'],'transfer_alignment':t_trace['endpoint_direction_match'],
      'blind_pairwise_verdict':v['blind_pairwise_verdict'],'review_confidence':v['review_confidence']})
with (OUT/'comparison_by_case.csv').open('w',newline='',encoding='utf-8') as f:
    w=csv.DictWriter(f,fieldnames=list(case_rows[0]),lineterminator='\n'); w.writeheader(); w.writerows(case_rows)
summary=[]
for d in DIMS:
    b=phase_scores['Baseline'][d]; t=phase_scores['Knowledge Transfer'][d]
    dif=[y-x for x,y in zip(b,t)]
    summary.append({'dimension':d,'baseline_mean':sum(b)/len(b),'transfer_mean':sum(t)/len(t),'median_paired_difference_transfer_minus_baseline':statistics.median(dif),'transfer_better_cases':sum(x>0 for x in dif),'equal_cases':sum(x==0 for x in dif),'transfer_worse_cases':sum(x<0 for x in dif)})
with (OUT/'comparison_by_dimension.csv').open('w',newline='',encoding='utf-8') as f:
    w=csv.DictWriter(f,fieldnames=list(summary[0]),lineterminator='\n'); w.writeheader(); w.writerows(summary)
out={'study_id':'ATI-KARIM-XFER-20261209-v1.0','evaluation_freeze':'2026-12-09T04:26:25Z','case_count':len(case_rows),'blind_pairwise_verdict_counts':{k:sum(x['blind_pairwise_verdict']==k for x in case_rows) for k in sorted({x['blind_pairwise_verdict'] for x in case_rows})},'directional_alignment':{'baseline_aligned':sum(x['baseline_alignment']=='aligned' for x in case_rows),'transfer_aligned':sum(x['transfer_alignment']=='aligned' for x in case_rows),'baseline_not_aligned':sum(x['baseline_alignment']!='aligned' for x in case_rows),'transfer_not_aligned':sum(x['transfer_alignment']!='aligned' for x in case_rows)},'dimension_summary':summary,'case_summary':case_rows,'limits':['descriptive n=6 only','two cutoff dates, repeated assets and shared BTC windows are not independent','no calibrated probability model','no entries, position sizing, fees, slippage or execution model; no P&L/expectancy/max drawdown']}
(OUT/'phase_summary.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(out,ensure_ascii=False,indent=2))
