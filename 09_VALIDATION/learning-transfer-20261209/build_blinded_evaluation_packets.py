#!/usr/bin/env python3
"""Build phase-blinded X/Y evaluator packets after outcome retrieval."""
import csv, json, random, secrets
from pathlib import Path
ROOT=Path(__file__).resolve().parent
FROZEN=ROOT/'sealed'/'frozen_analyses'
PRE=ROOT/'data'/'analyst_packets'
POST=ROOT/'data'/'outcomes_blinded'
OUT=ROOT/'data'/'evaluation_packets'
KEY=ROOT/'sealed'/'blind_assignment.json'

REPLACEMENTS=[
 ('Knowledge Transfer','current condition'),('Baseline','current condition'),
 ('transfer_additions_ar.md','supplemental knowledge note'),('baseline_knowledge_ar.md','prior knowledge note'),
 ('PR #5','supplemental material'),('DRAFT','unapproved'),('TESTABLE_HYPOTHESIS','testable hypothesis'),
 ('phase','condition'),
]
def clean(x):
    if isinstance(x,str):
        for a,b in REPLACEMENTS: x=x.replace(a,b)
        return x
    if isinstance(x,list): return [clean(v) for v in x]
    if isinstance(x,dict): return {k:clean(v) for k,v in x.items() if k not in ('phase','case_id')}
    return x

def load_csv(path):
    with path.open(newline='',encoding='utf-8') as f: return list(csv.DictReader(f))

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    case_ids=['C-A','C-B','C-C','C-D','C-E','C-F']
    seed=secrets.token_hex(32)
    rng=random.Random(seed)
    assignments=[]
    for i,cid in enumerate(case_ids,1):
        phases=['Baseline','Knowledge Transfer']; rng.shuffle(phases)
        mapping={'X':phases[0],'Y':phases[1]}
        analyses={}
        for label,phase in mapping.items():
            fn=f"{cid}_{'baseline' if phase=='Baseline' else 'transfer'}.json"
            record=json.loads((FROZEN/fn).read_text(encoding='utf-8'))
            analyses[label]=clean(record['value'])
        packet_id=f'P{i:02d}'
        precut=load_csv(PRE/cid/'case_ohlcv.csv')
        rel=load_csv(PRE/cid/'relative_context.csv')
        post={name:load_csv(POST/cid/name) for name in ('subject_daily.csv','subject_4h.csv','btc_daily.csv')}
        obj={
          'packet_id':packet_id,
          'market_source':'Bybit V5 Spot OHLCV; base volume in pre-cut packet; post-cut outcome panels contain normalized OHLC only.',
          'blind_instructions':'Do not identify or look up the asset or date. Do not access files other than this packet. Compare the two frozen analyses as X and Y without guessing which knowledge condition produced either. Use only packet data and preregistered rubric. No P&L, expectancy, drawdown, fees or slippage can be inferred because no executable entry, position sizing or cost model was registered.',
          'normalization':'Pre-cut OHLC prices are independently rebased to 100 at the first displayed close for each series and timeframe. Post-cut subject OHLC uses the exact same pre-cut normalization origin for its matching timeframe. BTC daily remains its own series. Values are relative indices, not nominal prices.',
          'pre_cut':{'subject_and_btc_ohlcv':precut,'relative_context_vs_btc':rel},
          'post_cut':{'isolation_gap':'Exclude the daily candle starting at cutoff; outcome series start after one full UTC day. Dates and symbols withheld.','daily_subject_30':post['subject_daily.csv'],'subject_4h_180':post['subject_4h.csv'],'btc_daily_30':post['btc_daily.csv'],'endpoint_class_rule':'Use the preregistered 30th daily close: up if subject return from last pre-cut daily close is greater than +2%; down if less than -2%; neutral within ±2%. Compute from matching normalized daily series if needed.'},
          'analysis_X':analyses['X'],'analysis_Y':analyses['Y']
        }
        (OUT/f'{packet_id}.json').write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        assignments.append({'packet_id':packet_id,'case_id':cid,'X':mapping['X'],'Y':mapping['Y']})
    KEY.write_text(json.dumps({'assignment_generated_utc':'2026-12-09T04:21Z','randomization':'Python OS-entropy seed; mapping withheld from evaluators','assignments':assignments},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'packet_count':len(assignments),'packets':[str(p) for p in sorted(OUT.glob('P*.json'))],'blind_map_file':str(KEY)},ensure_ascii=False,indent=2))
if __name__=='__main__': main()
