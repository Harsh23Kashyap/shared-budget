"""Verify every public case against preserved policy assessments and traces."""
from pathlib import Path
import hashlib,json
import numpy as np
P=Path(__file__).resolve().parents[1]
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
index=json.loads((P/'site/data.json').read_text());assert sha(P/'site/data.json')==(P/'site/data.sha256').read_text().strip()
rows={(r['seed'],r['horizon'],r['method']):r for r in json.loads((P/'analysis/assessment.json').read_text())['rows']}
traces={(r['seed'],r['horizon'],r['method']):r for r in json.loads((P/'evaluation/manifest.json').read_text())['rows']};seen=set();points=0
for meta in index['cases']:
 key=(meta['seed'],meta['horizon'],meta['method']);assert key not in seen;seen.add(key);source=rows[key];trace=traces[key];path=P/'site'/meta['file'];assert sha(path)==meta['sha256'];block=json.loads(path.read_text());assert block['checkpoints']==source['checkpoints'];assert block['endpoint']==source['endpoint'];assert block['result_sha256']==source['sha256'];assert block['trace_sha256']==trace['trace_sha256'];assert block['noise_sha256']==trace['noise']['sha256'];assert block['realized_transitions']==source['realized_transitions'];assert block['sphere_messages']==source['sphere_consensus_scalar_messages'];assert block['cost_messages']==source['cost_consensus_scalar_messages'];assert block['trace_transitions']==trace['realized_transitions'];assert block['trace_terminated']==trace['numerical_termination']
 with np.load(P/'evaluation'/trace['trace_file'],allow_pickle=False) as z:
  for name in ['temperatures','controls']:assert np.allclose(block[name],z[name],atol=5.1e-9,rtol=0)
  points+=len(z['temperatures'])
 assert meta['cost']==source['endpoint']['cost'] and meta['score_cost']==source['endpoint']['capped_score_cost']
assert len(seen)==1280;assert index['summary']==json.loads((P/'analysis/summary.json').read_text());assert index['primary_default']=={'seed':20261217,'horizon':100,'method':2,'compare':1};assert index['cohort_sha256']==sha(P/'COHORT.json');assert index['assessment_sha256']==sha(P/'analysis/assessment.json')
for seal in ['SCIENTIFIC_SEALS.json','APPLICATION_EVIDENCE_SEALS.json']:
 for name,digest in json.loads((P/seal).read_text())['files'].items():assert sha(P/name)==digest,name
print('PASS: all1280case projections;',points,'saved room-state vectors; all policy/cost/message/source fields and both seal inventories unchanged.')
