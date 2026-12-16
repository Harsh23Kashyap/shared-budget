"""Project every frozen controller and demonstration into a hash-bound case."""
from pathlib import Path
import hashlib,json
import numpy as np
P=Path(__file__).resolve().parents[1]
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
for seal in ['SCIENTIFIC_SEALS.json','APPLICATION_EVIDENCE_SEALS.json']:
 for name,digest in json.loads((P/seal).read_text())['files'].items():assert sha(P/name)==digest,name
assess=json.loads((P/'analysis/assessment.json').read_text())['rows']
traces={(r['seed'],r['horizon'],r['method']):r for r in json.loads((P/'evaluation/manifest.json').read_text())['rows']}
meta=[]
for row in assess:
 key=(row['seed'],row['horizon'],row['method']);source=traces[key];file=f'blocks/{key[0]}-{key[1]}-{key[2]}.json';path=P/'evaluation'/source['trace_file'];assert sha(path)==source['trace_sha256']
 with np.load(path,allow_pickle=False) as z:
  body={'seed':row['seed'],'horizon':row['horizon'],'method':row['method'],'method_name':row['method_name'],'result_sha256':row['sha256'],'trace_sha256':source['trace_sha256'],'noise_sha256':source['noise']['sha256'],'temperatures':np.round(z['temperatures'],8).tolist(),'controls':np.round(z['controls'],8).tolist(),'trace_transitions':source['realized_transitions'],'trace_terminated':source['numerical_termination'],'checkpoints':row['checkpoints'],'endpoint':row['endpoint'],'realized_transitions':row['realized_transitions'],'maximum_transitions':row['maximum_transitions'],'sphere_messages':row['sphere_consensus_scalar_messages'],'cost_messages':row['cost_consensus_scalar_messages'],'central_overhead_unaccounted':row['central_global_aggregation_unaccounted'],'peak_training_state':row['peak_training_state'],'peak_training_control':row['peak_training_control']}
 target=P/'site'/file;target.write_text(json.dumps(body,separators=(',',':'))+'\n')
 meta.append({'seed':row['seed'],'horizon':row['horizon'],'method':row['method'],'file':file,'sha256':sha(target),'cost':row['endpoint']['cost'],'score_cost':row['endpoint']['capped_score_cost'],'stable':row['endpoint']['stable'],'failed':row['endpoint']['numerical_failure']})
assert len(meta)==1280
cohort=json.loads((P/'COHORT.json').read_text());index={'cases':meta,'methods':cohort['methods'],'seeds':cohort['seeds'],'horizons':cohort['horizons'],'summary':json.loads((P/'analysis/summary.json').read_text()),'cohort_sha256':sha(P/'COHORT.json'),'paper_sha256':cohort['source_pdf_sha256'],'assessment_sha256':sha(P/'analysis/assessment.json'),'primary_default':{'seed':20261217,'horizon':100,'method':2,'compare':1},'license':'Our code and authored simulation evidence: MIT. Paper is cited, not redistributed.'}
target=P/'site/data.json';target.write_text(json.dumps(index,separators=(',',':'))+'\n');(P/'site/data.sha256').write_text(sha(target)+'\n');print('Projected1280controller cases; bytes',sum(p.stat().st_size for p in (P/'site').rglob('*')if p.is_file()))
