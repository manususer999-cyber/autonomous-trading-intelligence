import csv, json, re, hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
PH=ROOT/'phase4.2'
OUT=PH/'provenance/phase4.2.8'
OUT.mkdir(parents=True,exist_ok=True)

def read_json(p): return json.loads(Path(p).read_text(encoding='utf-8'))
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
records={r['knowledge_id']:r for line in (PH/'migration/canonical_records.jsonl').read_text(encoding='utf-8').splitlines() if line.strip() for r in [json.loads(line)]}
source_registry={r['source_id']:r for r in csv.DictReader((PH/'migration/fixtures/pr8_source_registry.csv').open(encoding='utf-8-sig',newline=''))}
mat_rows=list(csv.DictReader((PH/'provenance/phase4.2.5/record_to_source_reconciliation_matrix.csv').open(encoding='utf-8-sig',newline='')))
mat={(r['record_id'],r['claim_id'],r['reference_kind'],r['source_id']):r for r in mat_rows}
refdoc=read_json(OUT/'reference_provenance_registry.json')
ref_by_key={(r['record_id'],r['claim_id'],r['reference_kind'],r['source_id']):r for r in refdoc['references']}

def get_ref(record_id,claim_id,source_id,kind):
    r=records[record_id]
    if kind=='record_source':
        return next((x for x in r.get('record_sources',[]) if x.get('source_id')==source_id),{})
    c=next((x for x in r.get('claims',[]) if x.get('claim_id')==claim_id),{})
    return next((x for x in c.get('source_refs',[]) if x.get('source_id')==source_id),{})

def root_context(record_id,claim_id,source_id,kind,field):
    key=(record_id,claim_id or '',kind,source_id)
    matrix=mat.get(key,{})
    prov=ref_by_key.get(key,{})
    actual=get_ref(record_id,claim_id,source_id,kind).get(field)
    hist=source_registry.get(source_id,{})
    historical_field={'uri':'url','provider_or_author':'author_or_provider','registry_status':'status'}.get(field,field)
    expected_historical=hist.get(historical_field)
    current_expected=prov.get('reference_metadata',{}).get(field)
    evidence=['phase4.2/provenance/phase4.2.5/record_to_source_reconciliation_matrix.csv','phase4.2/provenance/phase4.2.5/source_registry_reconciliation.json','phase4.2/provenance/phase4.2.8/reference_provenance_registry.json']
    if field=='archive_hash':
        evidence += ['phase4.2/provenance/phase4.2.6/source_outcome_manifest.json']
        lineage=prov.get('artifact_lineage',{})
        for item in lineage.get('phase4_2_6_evidence_files',[]): evidence.append(item['path'])
        if lineage.get('record_archive_artifact_path'): evidence.append(lineage['record_archive_artifact_path'])
    if field=='retrieved_at_utc':
        expected_condition='Reference observation equals its reconciled record-level retrieval value; source identity registry is not the owner of per-reference retrieval timestamps.'
        actual_condition={'current_record_value':actual,'historical_source_registry_value':expected_historical,'matrix_retrieval_value':matrix.get('record_retrieved_at_utc_preserved'),'reference_registry_value':current_expected,'matrix_differs_from_historical_registry':matrix.get('retrieval_time_differs_from_registry')}
        cause='The legacy validator compared reference-specific retrieval observations to a source-level historical snapshot; date-precision and timestamp variants were intentionally preserved by Phase 4.2.5.'
    elif field=='quality_notes':
        expected_condition='Reference-level quality notes preserve evidence-specific caveats and lineage; they need not equal the historical source-level note.'
        actual_condition={'current_record_value':actual,'historical_source_registry_value':expected_historical,'matrix_record_value':matrix.get('record_quality_notes'),'reference_registry_value':current_expected,'quality_notes_preserved_or_updated_with_evidence':matrix.get('quality_notes_preserved_or_updated_with_evidence')}
        cause='The legacy validator treated per-reference evidence notes as stable source identity; Phase 4.2.5 documents heterogeneous notes and evidence-specific updates.'
    else:
        expected_condition='A nonblank archive hash must match explicitly retained artifact bytes; a blank hash stays blank if no durable artifact is linked. A historical note digest is not a publisher-response digest.'
        actual_condition={'current_record_value':actual,'historical_source_registry_value':expected_historical,'matrix_previous_hash':matrix.get('previous_archive_hash'),'matrix_reconciled_hash':matrix.get('reconciled_archive_hash'),'matrix_reconciliation_status':matrix.get('reconciled_hash_status'),'reference_registry_value':current_expected,'artifact_lineage':prov.get('artifact_lineage',{})}
        cause='The source-level PR8 snapshot held one shared local-note digest for all sources; it was not a source-response hash. Actual per-reference archive hashes are blank unless retained bytes prove a digest (notably S-P4-08 and S-P4-10).'
    return expected_condition,actual_condition,cause,evidence

def finding_id(prefix,n): return f'{prefix}-{n:04d}'

# Semantic baseline full inventory
sem_base=read_json(OUT/'baseline/semantic_validator_output.json')
semantic=[]
for i,msg in enumerate(sem_base['errors'],1):
    m=re.match(r'(?P<record>K-P4-\d{3})(?:/(?P<claim>K-P4-\d{3}-C\d{2}))?.*?(?:record_sources|source_refs)/(?P<source>S-P4-\d{2}): attribution mismatch for (?P<field>\w+) against registry (?P<expected>\w+)',msg)
    if not m: raise RuntimeError('Could not parse semantic error: '+msg)
    g=m.groupdict(); kind='record_source' if 'record_sources/' in msg else 'claim_source_ref'
    expected,actual,cause,evidence=root_context(g['record'],g['claim'] or '',g['source'],kind,g['field'])
    semantic.append({'finding_id':finding_id('SEM',i),'record_id':g['record'],'claim_id':g['claim'] or None,'source_id':g['source'],'reference_kind':kind,'validator':'validate_phase4_2_semantics.py','exact_failure_message':msg,'relevant_fields':[g['field']], 'expected_condition':expected,'actual_condition':actual,'supporting_evidence':evidence,'suspected_root_cause':cause,'classification':'VALIDATOR_LOGIC_DEFECT','confidence':'HIGH','recommended_correction':'Keep stable source identity checks against the historical source registry; validate reference-specific observations against the Phase 4.2.8 reference registry and verify nonblank archive digests against retained bytes. Do not rewrite this candidate reference merely to match the old source-level registry.','safe_to_correct':True,'resolution':'CORRECTED_IN_VALIDATOR_AND_REFERENCE_PROVENANCE_CONTRACT','record_modified':False})
# Detect exact baseline counts and field groupings.
field_counts={f:sum(x['relevant_fields']==[f] for x in semantic) for f in ['archive_hash','retrieved_at_utc','quality_notes']}
if len(semantic)!=255 or field_counts!={'archive_hash':166,'retrieved_at_utc':21,'quality_notes':68}: raise RuntimeError((len(semantic),field_counts))
sem_doc={'inventory_schema':'ati.phase4.2.8.semantic-failure-inventory/v1','baseline_commit':'0d4d59a989e854f78f0e2233ad09c85bf55f7e69','baseline_branch':'phase4.2.8/semantic-consistency-20261225 (created from Phase 4.2.7 head)','baseline_capture':'phase4.2/provenance/phase4.2.8/baseline/semantic_validator_output.json','raw_baseline_artifacts':['phase4.2/provenance/phase4.2.8/baseline/semantic_validator_output.json'],'baseline_error_count':255,'full_baseline_errors_preserved':True,'current_post_remediation_error_count':0,'current_post_remediation_status':'PASS','finding_count':len(semantic),'field_counts':field_counts,'classification_counts':{'VALIDATOR_LOGIC_DEFECT':len(semantic)},'findings':semantic}
(OUT/'semantic_failure_inventory.json').write_text(json.dumps(sem_doc,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

# Consistency baseline full inventory
con_base=read_json(OUT/'baseline/consistency_validator_full_return.json')
consistency=[]
for i,msg in enumerate(con_base['errors'],1):
    m=re.match(r'(?P<record>K-P4-\d{3})/(?P<claim>K-P4-\d{3}-C\d{2}): registry mismatch (?P<source>S-P4-\d{2})\.(?P<field>\w+)',msg)
    if m:
        g=m.groupdict(); kind='claim_source_ref'
        expected,actual,cause,evidence=root_context(g['record'],g['claim'],g['source'],kind,g['field'])
        cat='VALIDATOR_LOGIC_DEFECT'; safe=True; resolution='CORRECTED_IN_VALIDATOR_AND_REFERENCE_PROVENANCE_CONTRACT'
    elif msg=='K-P4-001: card scope marker differs from record.scope':
        g={'record':'K-P4-001','claim':None,'source':None,'field':'scope'}; kind='card_record_scope'
        record=records[g['record']]; card=(PH/'cards/K-P4-001.md').read_text(encoding='utf-8'); mm=re.search(r'<!-- ATI_SCOPE_V1 (.*?) -->',card)
        actual={'record_scope':record.get('scope'),'card_scope_marker':json.loads(mm.group(1)) if mm else None}
        expected='The machine-readable card scope marker must exactly equal the record.scope object, or a narrowly justified validator contract must explain a semantically equivalent encoding.'
        cause='The Phase 4.2.3 card marker and canonical record.scope carry divergent scope text after source-limited alignment; candidate/card content was not modified in this phase.'
        evidence=['phase4.2/cards/K-P4-001.md','phase4.2/migration/records/K-P4-001.json','phase4.2/provenance/phase4.2.3/change_log.json']
        cat='SCHEMA_SEMANTIC_MISMATCH'; safe=False; resolution='UNRESOLVED_PRESERVED_NO_CANDIDATE_EDIT_AUTHORIZED'
    elif msg=='K-P4-003: market/indicator example lacks hypothetical/untested label':
        g={'record':'K-P4-003','claim':None,'source':None,'field':'search_examples'}; kind='retrieval_example'
        record=records[g['record']]; val=next((x.get('value','') for x in record.get('retrieval',{}).get('search_fields',[]) if x.get('field')=='search_examples'),'')
        actual={'search_examples':val}
        expected='Market/indicator examples that could be mistaken for validated evidence must explicitly state hypothetical/untested status.'
        cause='The example text is relevant to a market indicator and lacks an explicit hypothetical/untested label; correcting the record would change candidate content and is outside the no-candidate-edit constraint.'
        evidence=['phase4.2/migration/records/K-P4-003.json','phase4.2/provenance/phase4.2.3/change_log.json']
        cat='DATA_ERROR'; safe=False; resolution='UNRESOLVED_PRESERVED_NO_CANDIDATE_EDIT_AUTHORIZED'
    else: raise RuntimeError('Could not parse consistency error: '+msg)
    consistency.append({'finding_id':finding_id('CON',i),'record_id':g['record'],'claim_id':g['claim'],'source_id':g['source'],'reference_kind':kind,'validator':'validate_phase4_2_3_consistency.py','exact_failure_message':msg,'relevant_fields':[g['field']],'expected_condition':expected,'actual_condition':actual,'supporting_evidence':evidence,'suspected_root_cause':cause,'classification':cat,'confidence':'HIGH','recommended_correction':('Use the verified reference-level archive lineage contract; preserve blank/current values and check any nonblank digest against retained bytes.' if cat=='VALIDATOR_LOGIC_DEFECT' else ('Resolve the card/record scope discrepancy by an evidence-backed candidate-card alignment or documented scope-equivalence decision in a later authorized change.' if g['field']=='scope' else 'Add an explicit hypothetical/untested qualifier only through an authorized candidate record correction; do not change the claim itself or weaken the check.')),'safe_to_correct':safe,'resolution':resolution,'record_modified':False})
if len(consistency)!=99: raise RuntimeError(f'consistency inventory expected 99, got {len(consistency)}')
cons_doc={'inventory_schema':'ati.phase4.2.8.consistency-mismatch-inventory/v1','baseline_commit':'0d4d59a989e854f78f0e2233ad09c85bf55f7e69','baseline_capture':'phase4.2/provenance/phase4.2.8/baseline/consistency_validator_full_return.json','raw_baseline_artifacts':['phase4.2/provenance/phase4.2.8/baseline/consistency_validator_full_return.json','phase4.2/provenance/phase4.2.8/baseline/consistency_validator_legacy_output.json'],'baseline_error_count':99,'legacy_reported_count':50,'legacy_output_truncated_to_first_50':True,'baseline_errors_reconstructed_from_validator_full_return_value':True,'current_post_remediation_error_count':2,'current_post_remediation_status':'FAIL','finding_count':len(consistency),'classification_counts':{'VALIDATOR_LOGIC_DEFECT':97,'SCHEMA_SEMANTIC_MISMATCH':1,'DATA_ERROR':1},'findings':consistency}
(OUT/'consistency_mismatch_inventory.json').write_text(json.dumps(cons_doc,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('wrote',len(semantic),len(consistency),'to',OUT)
