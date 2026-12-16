"""Independent saved-policy stationary-cost and primary-statistic reconstruction."""
from pathlib import Path
import hashlib,json,statistics
import numpy as np
P=Path(__file__).resolve().parents[1]
cohort=json.loads((P/'COHORT.json').read_text());report=json.loads((P/'analysis/summary.json').read_text());rows=json.loads((P/'analysis/assessment.json').read_text())['rows'];assert len(rows)==1280
A=np.eye(4)*.1
for i,j in [(0,1),(0,2),(1,3),(2,3)]:A[i,j]=A[j,i]=.3
all_values={};checked=0;maxerr=0.
for row in rows:
 raw=P/'analysis'/row['file'];assert hashlib.sha256(raw.read_bytes()).hexdigest()==row['sha256'];source=json.loads(raw.read_text());assert len(row['checkpoints'])==len(source['checkpoints'])
 for point,original in zip(row['checkpoints'],source['checkpoints']):
  assert point['policy']==original['after'];assert point['transitions']==original['transitions'];parameters=np.asarray(original['after']);k,b=parameters[::2],parameters[1::2];F=A+.3*np.diag(k);radius=float(max(abs(np.linalg.eigvals(F))));r=point['assessment'];assert abs(radius-r['spectral_radius'])<1e-12
  stable=radius<1-1e-10;assert stable==r['stable']
  if stable:
   m=np.linalg.solve(np.eye(4)-F,9.3+.3*b);S=np.linalg.solve(np.eye(16)-np.kron(F,F),(.009375*np.eye(4)).ravel()).reshape(4,4);second=np.diag(S)+m*m
   costs=second-44*m+484+.01*(k*k*second+2*k*b*m+b*b);value=float(np.mean(costs));maxerr=max(maxerr,abs(value-r['cost']));assert np.allclose(costs,r['local_costs'],atol=1e-9,rtol=1e-11)
   capped=1e8 if original['failed'] else min(value,1e8);assert abs(capped-r['capped_score_cost'])<1e-9
  else:assert r['cost'] is None and r['capped_score_cost']==1e8
  checked+=1
 endpoint=row['checkpoints'][-1]['assessment'];assert row['endpoint']==endpoint
 assert row['realized_transitions']==source['realized_transitions'];all_values[(row['seed'],row['horizon'],row['method'])]=endpoint['capped_score_cost']
for cell in report['cells']:
 method=cohort['methods'].index(cell['method']);values=[all_values[(seed,cell['horizon'],method)]for seed in cohort['seeds']];assert abs(statistics.median(values)-cell['median_capped_cost'])<1e-12;assert abs(statistics.mean(values)-cell['mean_capped_cost'])<1e-12
for comparison in report['comparisons']:
 c=cohort['methods'].index(comparison['control']);h=comparison['horizon'];delta=np.array([np.log10(all_values[(seed,h,2)])-np.log10(all_values[(seed,h,c)]) for seed in cohort['seeds']]);assert np.array_equal(delta,comparison['per_seed_differences']);assert statistics.median(delta)==comparison['median_log10_difference'];rng=np.random.default_rng(20261217);samples=delta[rng.integers(0,64,(20000,64))];ordered=np.sort(samples,axis=1);medians=(ordered[:,31]+ordered[:,32])/2;assert np.array_equal(np.quantile(medians,[.025,.975]),comparison['descriptive_paired_seed_bootstrap_95'])
assert sum(r['realized_transitions'] for r in rows)==report['actual_total_plant_transitions']==192000000
proof={'passed':True,'runs':len(rows),'checkpoint_costs_checked':checked,'max_cost_difference':maxerr,'all_cell_medians_and_means_checked':True,'all16paired_comparisons_and_bootstraps_checked':True,'actual_plant_transitions':192000000,'scope':'Raw saved policies and separate Kronecker covariance/expanded-moment cost calculation; all aggregates/paired statistics. Not a field test, theorem proof or independent retraining.'};(P/'analysis/assessment-check.json').write_text(json.dumps(proof,indent=2)+'\n');print(json.dumps(proof,indent=2))
