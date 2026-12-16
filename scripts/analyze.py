"""Registered offline known-model assessment. Never modify learned policies."""
from pathlib import Path
import hashlib
import json
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
assert json.loads((ROOT/'analysis/independent-check.json').read_text())['passed']
cohort=json.loads((ROOT/'COHORT.json').read_text())
a=np.array([[.1,.3,.3,0],[.3,.1,0,.3],[.3,0,.1,.3],[0,.3,.3,.1]])
max_covariance_error=0.


def assess(parameters, failed=False):
    global max_covariance_error
    params=np.array(parameters);k,b=params[::2],params[1::2]
    f=a+.3*np.diag(k);eigen,u=np.linalg.eigh(f);radius=float(max(abs(eigen)))
    result={'spectral_radius':radius,'stability_margin':1-radius,'stable':radius<1-1e-10,
            'numerical_failure':bool(failed),'cost':None,'local_costs':None,
            'mean_temperatures':None,'temperature_variances':None,'mean_controls':None}
    if result['stable']:
        mean=np.linalg.solve(np.eye(4)-f,9.3+.3*b)
        cov=(u*(.009375/(1-eigen**2)))@u.T
        independent=np.linalg.solve(np.eye(16)-np.kron(f,f),(.009375*np.eye(4)).reshape(-1)).reshape(4,4)
        difference=float(np.max(abs(cov-independent)));max_covariance_error=max(max_covariance_error,difference)
        assert np.allclose(cov,independent,atol=1e-9,rtol=1e-10)
        variance=np.diag(cov);control=k*mean+b
        local=(mean-22)**2+variance+.01*(control**2+k*k*variance)
        assert np.isfinite(local).all() and (local>=0).all()
        result.update(cost=float(local.mean()),local_costs=local.tolist(),mean_temperatures=mean.tolist(),
                      temperature_variances=variance.tolist(),mean_controls=control.tolist())
    result['capped_score_cost']=1e8 if failed or not result['stable'] else min(result['cost'],1e8)
    result['capped']=failed or not result['stable'] or result['cost']>1e8
    return result


rows=[]
receipts=[json.loads(line) for line in (ROOT/'analysis/receipts.jsonl').read_text().splitlines()]
for receipt in sorted(receipts,key=lambda r:(r['seed'],r['horizon'],r['method'])):
    path=ROOT/'analysis'/receipt['file'];assert hashlib.sha256(path.read_bytes()).hexdigest()==receipt['sha256']
    run=json.loads(path.read_text());points=[]
    for c in run['checkpoints']:
        points.append({'transitions':c['transitions'],'iteration':c['iteration'],
                       'policy':c['after'],'assessment':assess(c['after'],c['failed'])})
    updates=run['checkpoints'][-1]['iteration'];used=run['realized_transitions']
    rows.append({**receipt,'method_name':cohort['methods'][run['method']],
                 'checkpoints':points,'endpoint':points[-1]['assessment'],
                 'realized_transitions':used,'maximum_transitions':150000,
                 'sphere_consensus_scalar_messages':8*run['horizon']*updates,
                 'cost_consensus_scalar_messages':None if run['method']==4 else 8*used,
                 'central_global_aggregation_unaccounted':run['method']==4,
                 'peak_training_state':run['peak_training_state'],
                 'peak_training_control':run['peak_training_control']})

bykey={(r['seed'],r['horizon'],r['method']):r for r in rows}
summary={'maximum_total_plant_transitions':cohort['max_total_plant_transitions'],
         'actual_total_plant_transitions':sum(r['realized_transitions'] for r in rows),
         'learning_runs':len(rows),'cells':[],'comparisons':[],
         'max_independent_covariance_error':max_covariance_error,
         'scope':'Published-parameter interpretation simulation; known-model offline stationary evaluation only. No real building data, author code or field safety guarantee.'}
for horizon in cohort['horizons']:
    for method,name in enumerate(cohort['methods']):
        selected=[bykey[(seed,horizon,method)] for seed in cohort['seeds']]
        endpoints=[r['endpoint'] for r in selected]
        values=np.array([r['capped_score_cost'] for r in endpoints])
        finite=[r['cost'] for r in endpoints if r['cost'] is not None]
        summary['cells'].append({'horizon':horizon,'method':name,'runs':len(selected),
                                'stable':sum(r['stable'] for r in endpoints),
                                'unstable':sum(not r['stable'] for r in endpoints),
                                'numerical_failures':sum(r['numerical_failure'] for r in endpoints),
                                'capped':sum(r['capped'] for r in endpoints),
                                'median_capped_cost':float(np.median(values)),
                                'mean_capped_cost':float(np.mean(values)),
                                'mean_finite_cost_successful_subset':float(np.mean(finite)) if finite else None,
                                'finite_costs_count':len(finite),
                                'actual_transitions':sum(r['realized_transitions'] for r in selected)})
    for control in [0,1,3,4]:
        delta=np.array([np.log10(bykey[(seed,horizon,2)]['endpoint']['capped_score_cost'])-
                        np.log10(bykey[(seed,horizon,control)]['endpoint']['capped_score_cost'])
                        for seed in cohort['seeds']])
        rng=np.random.default_rng(cohort['primary']['bootstrap_seed'])
        boot=np.median(delta[rng.integers(0,len(delta),(20000,len(delta)))],axis=1)
        summary['comparisons'].append({'horizon':horizon,'candidate':'two_point_crn',
            'control':cohort['methods'][control],'median_log10_difference':float(np.median(delta)),
            'mean_log10_difference':float(delta.mean()),'descriptive_paired_seed_bootstrap_95':np.quantile(boot,[.025,.975]).tolist(),
            'candidate_wins':int((delta < -1e-12).sum()),'ties':int((abs(delta)<=1e-12).sum()),
            'candidate_losses':int((delta>1e-12).sum()),'per_seed_differences':delta.tolist(),
            'primary':horizon==100 and control==1})
summary['primary']=next(c for c in summary['comparisons'] if c['primary'])
for name,value in [('assessment.json',{'rows':rows}),('summary.json',summary)]:
    target=ROOT/'analysis'/name;assert not target.exists(),'Preserve first analysis, do not overwrite.'
    target.write_text(json.dumps(value,indent=2)+'\n')
print(json.dumps(summary['primary'],indent=2))
print('Actual plant transitions',summary['actual_total_plant_transitions'])
for cell in summary['cells']:
    if cell['horizon']==100:print(json.dumps(cell))
