#!/usr/bin/env python3
"""Independent Phase 4.2.3 consistency validator; not a content-truth test."""
from __future__ import annotations
import copy, csv, hashlib, json, re, sys
from pathlib import Path
from provenance_contract import archive_reference_errors, load_reference_registry
ROOT=Path(__file__).resolve().parents[2]
PH=ROOT/'phase4.2'; CARDS=PH/'cards'; RECS=PH/'migration'/'records'
CAN=PH/'migration'/'canonical_records.jsonl'; REG=PH/'migration'/'fixtures'/'pr8_source_registry.csv'
REFERENCE_REGISTRY=PH/'provenance'/'phase4.2.8'/'reference_provenance_registry.json'
PROV=PH/'provenance'/'phase4.2.3'; BEFORE=PROV/'before'; REVIEW=PH/'provenance'/'reviewer'/'phase4.2.3_initial_independent_reviews.json'; LOG=PROV/'change_log.json'

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def canon(s): return re.sub(r'[^a-z0-9]+','',str(s).lower())
def load():
    records=[json.loads(x) for x in CAN.read_text(encoding='utf-8').splitlines() if x.strip()]
    registry={r['source_id']:r for r in csv.DictReader(REG.open(encoding='utf-8-sig',newline=''))}
    cards={}
    for r in records:
        text=(CARDS/f"{r['knowledge_id']}.md").read_text(encoding='utf-8')
        m=re.search(r'<!-- ATI_SCOPE_V1 (.*?) -->',text)
        cards[r['knowledge_id']]=json.loads(m.group(1)) if m else None
    manifest=json.loads((BEFORE/'manifest.json').read_text(encoding='utf-8'))
    log=json.loads(LOG.read_text(encoding='utf-8'))
    reviews=json.loads(REVIEW.read_text(encoding='utf-8'))
    return records,registry,cards,manifest,log,{r['id']:r for r in reviews['reviews']}

def validate(records,registry,cards,manifest,log,reviews):
    errors=[]; byid={r['knowledge_id']:r for r in records}
    reference_registry,reference_registry_errors=load_reference_registry(); errors.extend(reference_registry_errors)
    # 1. Scope-gated retrieval; every gate must name real registered sources.
    for r in records:
        kid=r['knowledge_id']; allowed={x['source_id'] for x in r.get('record_sources',[])}
        fields=r.get('retrieval',{}).get('search_fields',[])
        names=[f.get('field') for f in fields]
        required={'search_title','search_tags','search_definition','search_application_conditions','search_limitations','search_examples'}
        if set(names)!=required or len(names)!=len(required): errors.append(f'{kid}: retrieval fields incomplete or duplicated')
        for f in fields:
            gate=f.get('scope_gate','')
            ids=set(re.findall(r'S-P4-\d{2}',gate))
            if not gate.strip() or not ids or not ids<=allowed: errors.append(f"{kid}: missing/out-of-scope gate for {f.get('field')}")
            if not f.get('value','').strip(): errors.append(f"{kid}: empty active retrieval field {f.get('field')}")
        # Duplicate legacy paths are prohibited unless separately justified; Phase 4.2.3 chose one active path.
        if r.get('retrieval',{}).get('search_terms') or r.get('retrieval',{}).get('field_metadata'):
            errors.append(f'{kid}: duplicate/unjustified legacy retrieval path remains active')
    # 2. Every active claim needs resolved and adequately locatable source attribution.
    for r in records:
        kid=r['knowledge_id']
        for c in r.get('claims',[]):
            if c.get('review_disposition') in {'SUSPEND','REJECT'}: continue
            refs=c.get('source_refs',[])
            if not refs: errors.append(f"{kid}/{c.get('claim_id')}: active claim has no source refs"); continue
            if not c.get('evidence_rationale','').strip(): errors.append(f"{kid}/{c.get('claim_id')}: active claim has empty rationale")
            for ref in refs:
                sid=ref.get('source_id'); reg=registry.get(sid)
                if not reg: errors.append(f"{kid}/{c.get('claim_id')}: unresolved source {sid}"); continue
                if not ref.get('claim_locator','').strip(): errors.append(f"{kid}/{c.get('claim_id')}: empty locator for {sid}")
                for field,expected in [('uri',reg['url']),('title',reg['title']),('registry_status',reg['status'])]:
                    if ref.get(field)!=expected: errors.append(f"{kid}/{c.get('claim_id')}: registry mismatch {sid}.{field}")
                errors.extend(f"{kid}/{c.get('claim_id')}: {e}" for e in archive_reference_errors(
                    ref,kid,c.get('claim_id',''),'claim_source_ref',reference_registry))
    # 3. Suspended/rejected claims may not be presented as active retrieval facts.
    for r in records:
        searchable=' '.join(f.get('value','') for f in r.get('retrieval',{}).get('search_fields',[])).lower()
        for c in r.get('claims',[]):
            if c.get('review_disposition') in {'SUSPEND','REJECT'}:
                cid=c['claim_id']
                if cid.lower() in searchable or c.get('text','').strip().lower() in searchable:
                    errors.append(f"{r['knowledge_id']}/{cid}: suspended/rejected claim appears in active retrieval")
    # 4. Card machine-readable scope exactly equals record scope.
    for r in records:
        kid=r['knowledge_id']
        if cards.get(kid)!=r.get('scope'): errors.append(f'{kid}: card scope marker differs from record.scope')
    # 5. Market examples that could be confused with evidence must be explicitly hypothetical/untested.
    for r in records:
        kid=r['knowledge_id']; ex=next((f.get('value','') for f in r.get('retrieval',{}).get('search_fields',[]) if f.get('field')=='search_examples'),'')
        if re.search(r'\b(bybit|rsi|obv)\b|كريبتو|مؤشر',ex,re.I):
            if not re.search(r'hypothetical|untested|افتراضي|غير مختبر',ex,re.I):
                errors.append(f'{kid}: market/indicator example lacks hypothetical/untested label')
    # 6. No unreasoned active duplication across retrieval fields or records.
    seen={}
    for r in records:
        for f in r.get('retrieval',{}).get('search_fields',[]):
            value=canon(f.get('value',''))
            if value and value in seen and seen[value]!=r['knowledge_id']:
                errors.append(f"duplicate active retrieval text across {seen[value]} and {r['knowledge_id']}")
            elif value: seen[value]=r['knowledge_id']
    # 7. Exact history, review provenance, and active retrieval deltas are retained.
    entries=log.get('changes',[]); changed={}
    for e in entries:
        kid=e.get('knowledge_id'); path=e.get('path','')
        if path.startswith('retrieval.') or path.startswith('scope.') or path.startswith('claims.') or path.startswith('record_sources.'):
            changed.setdefault(kid,set()).add(path)
    for kid,r in byid.items():
        old=manifest.get(kid); review=reviews.get(kid)
        if not old or not review: errors.append(f'{kid}: before/reviewer manifest missing'); continue
        bcard=BEFORE/'cards'/f'{kid}.md'; brec=BEFORE/'records'/f'{kid}.json'
        if not bcard.exists() or not brec.exists() or sha(bcard)!=old['card_sha256'] or sha(brec)!=old['record_sha256']:
            errors.append(f'{kid}: exact pre-edit snapshot hash mismatch')
        if old['card_sha256']!=review['card_sha256'] or old['record_sha256']!=review['record_sha256']:
            errors.append(f'{kid}: snapshot does not match initial review hash')
        current_card=CARDS/f'{kid}.md'; current_rec=RECS/f'{kid}.json'
        if not any(e.get('knowledge_id')==kid and e.get('path')==f'phase4.2/cards/{kid}.md' for e in entries): errors.append(f'{kid}: card before/after hashes not logged')
        if not changed.get(kid): errors.append(f'{kid}: no field-level change provenance')
        event=next((e for e in r.get('review_history',[]) if e.get('event_id')==f'{kid}-P423-ALIGN-20261214'),None)
        if not event or not event.get('reference','').startswith('phase4.2/provenance/phase4.2.3/change_log.json#'):
            errors.append(f'{kid}: missing linked change-history event')
        if r.get('knowledge_state')!='DRAFT' or r.get('approval_state')!='PENDING': errors.append(f'{kid}: state changed')
    if len(byid)!=13 or len(entries)<13: errors.append('record/change log cardinality mismatch')
    return errors

def main():
    records,registry,cards,manifest,log,reviews=load()
    base=validate(records,registry,cards,manifest,log,reviews)
    tests=[]
    def neg(name,mutator):
        rs=copy.deepcopy(records); rg=copy.deepcopy(registry); cs=copy.deepcopy(cards); mf=copy.deepcopy(manifest); lg=copy.deepcopy(log)
        mutator(rs,rg,cs,mf,lg)
        failed=validate(rs,rg,cs,mf,lg,reviews)
        tests.append({'name':name,'expected':'REJECT','result':'PASS' if failed else 'FAIL','detected_errors':failed[:3]})
    neg('01 retrieval field missing scope gate',lambda rs,rg,cs,mf,lg: rs[0]['retrieval']['search_fields'][0].update({'scope_gate':''}))
    neg('02 active claim without attribution',lambda rs,rg,cs,mf,lg: rs[0]['claims'][0].update({'source_refs':[]}))
    def suspended(rs,rg,cs,mf,lg):
        c=next(c for c in rs[0]['claims'] if c.get('review_disposition')=='SUSPEND')
        rs[0]['retrieval']['search_fields'][2]['value']+=' '+c['text']
    neg('03 suspended claim promoted into retrieval',suspended)
    neg('04 card/record scope mismatch',lambda rs,rg,cs,mf,lg: cs.update({rs[0]['knowledge_id']:{'asset_or_domain':'all_assets'}}))
    def unmarked(rs,rg,cs,mf,lg):
        f=next(f for f in rs[8]['retrieval']['search_fields'] if f['field']=='search_examples'); f['value']='Example: Bybit RSI/OBV results prove market independence.'
    neg('05 hypothetical market example unlabelled',unmarked)
    neg('06 duplicate retrieval path',lambda rs,rg,cs,mf,lg: rs[0]['retrieval'].update({'search_terms':['OHLC','bar charts']}))
    neg('07 missing before/change history',lambda rs,rg,cs,mf,lg: mf.pop(rs[0]['knowledge_id']))
    def bad_archive_hash(rs,rg,cs,mf,lg):
        rs[0]['claims'][0]['source_refs'][0]['archive_hash']='sha256:'+'f'*64
    neg('08 archive hash not linked to retained bytes',bad_archive_hash)
    failed=[t for t in tests if t['result']!='PASS']
    out={'validator':'Phase 4.2.3 cross-artifact/retrieval consistency; separate from JSON Schema, semantic, and migration validators','positive_dataset_status':'PASS' if not base else 'FAIL','total_error_count':len(base),'displayed_error_count':len(base),'positive_errors':base,'negative_tests':{'passed':len(tests)-len(failed),'total':len(tests),'cases':tests},'checks':{'retrieval_scope_gates':'covered','active_claim_attribution':'covered','reference_level_archive_lineage':'covered','suspended_rejected_retrieval':'covered','card_record_scope_alignment':'covered','hypothetical_example_labels':'covered','duplicate_retrieval':'covered','history_and_provenance':'covered'},'interpretation_limit':'Passing these consistency checks does not establish source truth, conceptual correctness, predictive ability, or trading performance.'}
    print(json.dumps(out,ensure_ascii=False,indent=2))
    return 1 if base or failed else 0
if __name__=='__main__': sys.exit(main())
