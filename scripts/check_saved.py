"""Read-only publication checks. No collection, training or evidence rewriting."""
from pathlib import Path
import hashlib,json,subprocess,sys
import numpy as np
P=Path(__file__).resolve().parents[1]
counts=[]
for seal in ['SCIENTIFIC_SEALS.json','APPLICATION_EVIDENCE_SEALS.json']:
 files=json.loads((P/seal).read_text())['files'];counts.append(len(files))
 for name,digest in files.items():assert hashlib.sha256((P/name).read_bytes()).hexdigest()==digest,name
cohort=json.loads((P/'COHORT.json').read_text());rows=json.loads((P/'analysis/assessment.json').read_text())['rows'];summary=json.loads((P/'analysis/summary.json').read_text());A=np.eye(4)*.1
for i,j in [(0,1),(0,2),(1,3),(2,3)]:A[i,j]=A[j,i]=.3
checked=0
for row in rows:
 source=P/'analysis'/row['file'];assert hashlib.sha256(source.read_bytes()).hexdigest()==row['sha256'];original=json.loads(source.read_text());assert len(original['checkpoints'])==len(row['checkpoints'])
 for point,raw in zip(row['checkpoints'],original['checkpoints']):
  assert point['policy']==raw['after'];params=np.array(point['policy']);k,b=params[::2],params[1::2];F=A+.3*np.diag(k);radius=float(max(abs(np.linalg.eigvals(F))));expected=point['assessment'];assert abs(radius-expected['spectral_radius'])<1e-10
  if radius<1-1e-10:
   mean=np.linalg.solve(np.eye(4)-F,9.3+.3*b);cov=np.linalg.solve(np.eye(16)-np.kron(F,F),(.009375*np.eye(4)).ravel()).reshape(4,4);second=np.diag(cov)+mean*mean;costs=second-44*mean+484+.01*(k*k*second+2*k*b*mean+b*b);assert np.allclose(costs,expected['local_costs'],atol=1e-9,rtol=1e-11);assert abs(float(costs.mean())-expected['cost'])<1e-9
  else:assert expected['cost'] is None
  checked+=1
keys={(r['seed'],r['horizon'],r['method']):r for r in rows};assert len(keys)==1280
for cell in summary['cells']:
 method=cohort['methods'].index(cell['method']);selected=[keys[(s,cell['horizon'],method)]['endpoint'] for s in cohort['seeds']];values=[r['capped_score_cost'] for r in selected];assert abs(np.median(values)-cell['median_capped_cost'])<1e-12;assert abs(np.mean(values)-cell['mean_capped_cost'])<1e-12
for comparison in summary['comparisons']:
 h=comparison['horizon'];control=cohort['methods'].index(comparison['control']);delta=np.array([np.log10(keys[(s,h,2)]['endpoint']['capped_score_cost'])-np.log10(keys[(s,h,control)]['endpoint']['capped_score_cost'])for s in cohort['seeds']]);difference=float(np.max(abs(delta-np.asarray(comparison['per_seed_differences']))));print('Recomputed log delta max difference',h,control,difference,flush=True);assert np.allclose(delta,comparison['per_seed_differences'],atol=8*np.finfo(float).eps,rtol=0);assert abs(np.median(delta)-comparison['median_log10_difference'])<1e-12;rng=np.random.default_rng(20261217);boot=np.median(delta[rng.integers(0,64,(20000,64))],axis=1);assert np.allclose(np.quantile(boot,[.025,.975]),comparison['descriptive_paired_seed_bootstrap_95'],atol=1e-12,rtol=0)
subprocess.run([sys.executable,str(P/'scripts/check_projection.py')],check=True)
print('PASS: seal inventories',counts,';',checked,'checkpoint costs; all20cells/all16paired comparisons. Saved-only verification, no training.')
