#!/usr/bin/env python3
"""Validate Phase 4.2.6 evidence-manifest integrity; this does not validate claim truth."""
from pathlib import Path
from collections import Counter
import csv, hashlib, json, subprocess, sys

ROOT = Path(__file__).resolve().parents[4]
PHASE = ROOT / 'phase4.2/provenance/phase4.2.6'
MIGRATION = ROOT / 'phase4.2/migration'
ALLOWED = {'VERIFIED_AND_RECOVERED', 'PARTIALLY_RECOVERED', 'UNRECOVERABLE_WITH_CURRENT_EVIDENCE'}

def fail(errors, message): errors.append(message)
def sha(b): return hashlib.sha256(b).hexdigest()
def git_show(rev, path): return subprocess.check_output(['git','show',f'{rev}:{path}'],cwd=ROOT)

def main():
    errors=[]; checks={}
    manifest=json.loads((PHASE/'source_outcome_manifest.json').read_text())
    base=manifest['base']['commit']
    entries=manifest['entries']; ids=[e['source_id'] for e in entries]
    checks['unique_17_source_entries']=(len(entries)==17 and len(set(ids))==17)
    if not checks['unique_17_source_entries']: fail(errors,'expected 17 unique source entries')
    if any(e['phase4_2_6_outcome'] not in ALLOWED for e in entries): fail(errors,'invalid source outcome')
    counts=Counter(e['phase4_2_6_outcome'] for e in entries)
    expected={'VERIFIED_AND_RECOVERED':12,'PARTIALLY_RECOVERED':5}
    checks['source_outcome_counts_match']=(dict(counts)==expected)
    if not checks['source_outcome_counts_match']: fail(errors,f'source outcome counts differ: {dict(counts)}')
    prior_verified=[e for e in entries if e['phase4_2_5_outcome']=='VERIFIED_AND_RECOVERED']
    checks['all_nine_prior_verified_preserved']=(len(prior_verified)==9 and all(e['phase4_2_6_outcome']=='VERIFIED_AND_RECOVERED' for e in prior_verified))
    if not checks['all_nine_prior_verified_preserved']: fail(errors,'a prior verified outcome was changed')
    changes={e['source_id'] for e in entries if e['phase4_2_5_outcome']!=e['phase4_2_6_outcome']}
    checks['only_three_evidence_supported_status_changes']=(changes=={'S-P4-01','S-P4-07','S-P4-09'})
    if not checks['only_three_evidence_supported_status_changes']: fail(errors,f'unexpected outcome changes: {sorted(changes)}')
    with (PHASE/'reference_recovery_matrix.csv').open(newline='') as f:
        reader=csv.DictReader(f); rows=list(reader)
    checks['146_reference_occurrences']=(len(rows)==146)
    if len(rows)!=146: fail(errors,f'expected 146 rows, got {len(rows)}')
    id_map={e['source_id']:e for e in entries}
    if set(r['source_id'] for r in rows)!=set(id_map): fail(errors,'matrix source IDs do not equal manifest source IDs')
    else: checks['matrix_source_set_matches_manifest']=True
    row_counts=Counter(r['source_id'] for r in rows)
    for sid,e in id_map.items():
        if row_counts[sid]!=e['affected_reference_count']: fail(errors,f'{sid}: occurrence count mismatch')
        if any(r['recovery_outcome']!=e['phase4_2_6_outcome'] for r in rows if r['source_id']==sid): fail(errors,f'{sid}: matrix outcome mismatch')
    matrix_counts=Counter(r['recovery_outcome'] for r in rows)
    checks['reference_outcome_counts_match']=(dict(matrix_counts)=={'VERIFIED_AND_RECOVERED':84,'PARTIALLY_RECOVERED':62})
    if not checks['reference_outcome_counts_match']: fail(errors,f'reference outcomes differ: {dict(matrix_counts)}')
    artifact_count=0
    declared_artifact_paths=[]
    for e in entries:
        assessment=e['phase4_2_6_assessment']
        for a in assessment.get('evidence_files',[]):
            declared_artifact_paths.append(a['path'])
            p=ROOT/a['path']
            if not p.is_file(): fail(errors,f'missing evidence file {a["path"]}'); continue
            b=p.read_bytes(); artifact_count+=1
            if len(b)!=a['bytes'] or sha(b)!=a['sha256']: fail(errors,f'evidence fingerprint mismatch {a["path"]}')
        for rel in assessment.get('prior_evidence_files',[]):
            if not (ROOT/rel).is_file(): fail(errors,f'missing carried-forward evidence {rel}')
    checks['all_manifest_evidence_files_exist_and_hash_match']=(not errors)
    checks['evidence_files_checked']=artifact_count
    actual_artifact_paths={str(p.relative_to(ROOT)) for p in (PHASE/'evidence').glob('*') if p.is_file()}
    declared_artifact_set=set(declared_artifact_paths)
    checks['manifest_evidence_paths_unique']=(len(declared_artifact_paths)==len(declared_artifact_set))
    checks['evidence_directory_matches_manifest']=(actual_artifact_paths==declared_artifact_set)
    checks['unindexed_evidence_files']=sorted(actual_artifact_paths-declared_artifact_set)
    checks['manifest_paths_without_evidence_file']=sorted(declared_artifact_set-actual_artifact_paths)
    if not checks['manifest_evidence_paths_unique']: fail(errors,'duplicate evidence path in manifest')
    if not checks['evidence_directory_matches_manifest']: fail(errors,'evidence directory and manifest paths differ')
    record_paths=['phase4.2/migration/canonical_records.jsonl']+[f'phase4.2/migration/records/K-P4-{i:03d}.json' for i in range(1,14)]
    unchanged=True; lifecycle=Counter(); approval=Counter()
    for rel in record_paths:
        local=(ROOT/rel).read_bytes()
        if git_show(base,rel)!=local: unchanged=False; fail(errors,f'canonical candidate record changed from base: {rel}')
    for p in sorted((MIGRATION/'records').glob('K-P4-*.json')):
        d=json.loads(p.read_text()); lifecycle[d.get('knowledge_state')]+=1; approval[d.get('approval_state')]+=1
    checks['canonical_records_unchanged_from_base']=unchanged
    checks['candidate_lifecycle_counts']={'knowledge_state':dict(lifecycle),'approval_state':dict(approval)}
    checks['all_13_records_remain_draft_pending']=(lifecycle==Counter({'DRAFT':13}) and approval==Counter({'PENDING':13}))
    if not checks['all_13_records_remain_draft_pending']: fail(errors,'candidate records are not all DRAFT/PENDING')
    result={'validator':'Phase 4.2.6 provenance manifest and evidence-integrity check','scope_limit':'Verifies manifest/reference consistency, local file fingerprints, carried-forward artifact presence, and unchanged candidate records. Does not validate claim correctness, source semantics beyond documented identity checks, approval authenticity, or trading performance.','base_commit':base,'status':'PASS' if not errors else 'FAIL','checks':checks,'errors':errors}
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return 0 if not errors else 1

if __name__=='__main__': raise SystemExit(main())
