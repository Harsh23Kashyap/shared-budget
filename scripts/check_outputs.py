"""Independent NumPy replay of recorded updates and first actual rollout inputs."""
from pathlib import Path
import hashlib
import json
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
cohort = json.loads((ROOT/'COHORT.json').read_text())
complete = json.loads((ROOT/'analysis/COMPLETE.json').read_text())
assert complete['complete'] and complete['learning_runs'] == 1280
receipts = [json.loads(line) for line in (ROOT/'analysis/receipts.jsonl').read_text().splitlines()]
expected = {(seed,horizon,method) for seed in cohort['seeds'] for horizon in cohort['horizons'] for method in range(5)}
assert len(receipts) == 1280
assert {(r['seed'],r['horizon'],r['method']) for r in receipts} == expected
w = np.array([[.5,.25,.25,0],[.25,.5,0,.25],[.25,0,.5,.25],[0,.25,.25,.5]])
a = np.array([[.1,.3,.3,0],[.3,.1,0,.3],[.3,0,.1,.3],[0,.3,.3,.1]])
max_error = 0.
updates = 0
replays = 0
stream_checks = {}


def close(actual, expected):
    global max_error
    error = float(np.max(np.abs(np.asarray(actual)-expected)))
    max_error = max(max_error,error)
    assert np.allclose(actual,expected,atol=1e-8,rtol=1e-11), error


def replay(policy, noise):
    f = a + .3*np.diag(policy[::2])
    g = 9.3 + .3*policy[1::2]
    x = np.zeros(4)
    mu = np.zeros(4)
    for t,z in enumerate(noise,1):
        x = f@x + g + np.sqrt(.009375)*z
        if not np.isfinite(x).all() or np.max(abs(x))>1e6:
            return mu,x,t,True
        u = policy[::2]*x + policy[1::2]
        costs = (x-22)**2 + .01*u*u
        mu = (t-1)/t*(w@mu) + costs/t
    return mu,x,len(noise),False


for receipt in receipts:
    path = ROOT/'analysis'/receipt['file']
    assert hashlib.sha256(path.read_bytes()).hexdigest() == receipt['sha256']
    assert path.stat().st_size == receipt['bytes']
    run = json.loads(path.read_text())
    seed,horizon,method = (run[k] for k in ['seed','horizon','method'])
    assert (seed,horizon,method) == (receipt['seed'],receipt['horizon'],receipt['method'])
    checkpoints = run['checkpoints']
    assert checkpoints[0]['iteration'] == checkpoints[0]['transitions'] == 0
    assert np.array_equal(checkpoints[0]['after'],np.zeros(8))
    assert checkpoints[1]['iteration'] == 1
    last_iteration = -1
    last_transitions = -1
    for c in checkpoints:
        iteration,transitions = c['iteration'],c['transitions']
        assert iteration > last_iteration and transitions > last_transitions
        last_iteration,last_transitions = iteration,transitions
        if iteration == 0:continue
        q = 2 if method in [2,3] else 1
        assert 0 < c['update_transitions'] <= horizon*q
        assert transitions == (iteration-1)*horizon*q + c['update_transitions']
        assert abs(np.dot(c['direction'],c['direction'])-1) < 1e-6
        before = np.array(c['before'])
        if c['failed']:
            assert np.array_equal(c['before'],c['after'])
            assert c is checkpoints[-1] and run['numerical_failure']
            continue
        plus = np.array(c['mu_plus'])
        minus = np.array(c['mu_minus'])
        value = np.minimum(plus,1e6)
        if method == 1:value -= np.array(c['previous'])
        if method in [2,3]:value = (value-np.minimum(minus,1e6))/2
        if method == 4:value = np.full(4,min(plus.mean(),1e6))
        gradient = 16*np.repeat(value,2)*np.array(c['direction'])
        close(c['gradient'],gradient)
        close(c['after'],before-1e-4*gradient)
        assert c['update_transitions'] == horizon*q
        updates += 1
    assert run['realized_transitions'] == checkpoints[-1]['transitions'] <= 150000
    assert run['numerical_failure'] == checkpoints[-1]['failed']
    close(run['final_policy'],checkpoints[-1]['after'])
    if not run['numerical_failure']:
        assert run['realized_transitions'] == 150000
        assert set(cohort['snapshot_transitions']).issubset(c['transitions'] for c in checkpoints)
    first = checkpoints[1]
    v = np.array(run['first_direction_gaussian'])
    norms = np.linalg.matrix_power(w,horizon)@(v.reshape(4,2)**2).sum(1)
    d = v/np.repeat(np.sqrt(4*norms),2)
    close(first['direction'],d)
    noise = np.array(run['first_noise_plus'])
    assert noise.shape == (horizon,4)
    mu,state,used,failed = replay(.5*d,noise)
    close(first['mu_plus'],mu)
    replays += 1
    if method in [2,3] and not failed:
        minus_noise = noise if method == 2 else np.array(run['first_noise_minus'])
        mm,ss,uu,ff = replay(-.5*d,minus_noise)
        close(first['mu_minus'],mm)
        used += uu
        state,failed = ss,ff
        replays += 1
    close(first['last_rollout_state'],state)
    assert first['failed'] == failed and first['update_transitions'] == used
    key = (seed,horizon)
    pair = (run['first_direction_gaussian'],run['first_noise_plus'])
    if key in stream_checks:assert pair == stream_checks[key]
    else:stream_checks[key] = pair

proof = {'passed':True,'learning_runs':len(receipts),'saved_successful_updates_checked':updates,
         'actual_first_rollouts_replayed':replays,'max_absolute_arithmetic_difference':max_error,
         'absolute_tolerance':1e-8,'relative_tolerance':1e-11,
         'scope':'All recorded checkpoint updates/budgets/receipt hashes, first actual noisy rollouts and direction-consensus arithmetic. Intermediate unrecorded rollouts and all training randomness were not independently regenerated. No endpoint efficacy comparison in this checker.'}
(ROOT/'analysis/independent-check.json').write_text(json.dumps(proof,indent=2)+'\n')
print(json.dumps(proof,indent=2))
