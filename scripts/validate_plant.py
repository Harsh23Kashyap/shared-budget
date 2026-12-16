"""Authored numerical fixtures before policy-learning outcomes exist."""
from pathlib import Path
import json
import numpy as np
P=Path(__file__).resolve().parents[1]
adj=np.array([[0,1,1,0],[1,0,0,1],[1,0,0,1],[0,1,1,0]],float)
a=.1*np.eye(4)+.3*adj;w=.5*np.eye(4)+.25*adj;q=.009375
assert np.allclose(a.sum(1),.7);assert np.allclose(w.sum(0),1) and np.allclose(w.sum(1),1)
assert np.allclose(np.linalg.eigvalsh(a),[-.5,.1,.1,.7])
rng=np.random.default_rng(773311);maxerr=0.;maxmoment=0.
for i in range(64):
 k=rng.uniform(-1,.25,4);b=rng.uniform(-8,0,4);f=a+.3*np.diag(k);g=9.3+.3*b
 eigen,u=np.linalg.eigh(f);assert max(abs(eigen))<1
 mean=np.linalg.solve(np.eye(4)-f,g)
 cov=(u*(q/(1-eigen**2)))@u.T
 separate=np.linalg.solve(np.eye(16)-np.kron(f,f),(q*np.eye(4)).reshape(-1)).reshape(4,4)
 maxerr=max(maxerr,float(np.max(abs(cov-separate))));assert np.allclose(cov,separate,atol=1e-12,rtol=0)
 m=np.zeros(4);s=np.zeros((4,4))
 for _ in range(1000):m=f@m+g;s=f@s@f.T+q*np.eye(4)
 maxmoment=max(maxmoment,float(np.max(abs(m-mean))),float(np.max(abs(s-cov))))
 assert np.allclose(m,mean,atol=1e-10,rtol=0) and np.allclose(s,cov,atol=1e-12,rtol=0)
 local=(mean-22)**2+np.diag(cov)+.01*((k*mean+b)**2+k*k*np.diag(cov))
 # Alternative second-moment expansion, without the centered expression.
 second=cov+np.outer(mean,mean)
 alternative=np.diag(second)-44*mean+484+.01*(k*k*np.diag(second)+2*k*b*mean+b*b)
 assert np.allclose(local,alternative,atol=1e-10,rtol=0)
# Explicit target-mean fixture, not a learned outcome.
k=np.full(4,-.1);b=np.full(4,-6.8);f=a+.3*np.diag(k);assert np.allclose(np.linalg.solve(np.eye(4)-f,9.3+.3*b),22)
# Online cost consensus equals its unrolled weighted sum and preserves global mean.
costs=rng.uniform(0,100,(300,4));mu=np.zeros(4)
for t,c in enumerate(costs,1):mu=(t-1)/t*(w@mu)+c/t
unrolled=sum(np.linalg.matrix_power(w,299-t)@costs[t] for t in range(300))/300
assert np.allclose(mu,unrolled,atol=1e-11,rtol=0);assert abs(mu.mean()-costs.mean())<1e-11
result={'authored_fixtures':64,'max_covariance_solver_difference':maxerr,'max_stationary_moment_difference':maxmoment,'plant_eigenvalues':np.linalg.eigvalsh(a).tolist(),'communication_eigenvalues':np.linalg.eigvalsh(w).tolist(),'noise_covariance_per_zone':q,'known_target_mean_fixture_passed':True,'consensus_unrolling_passed':True,'policy_learning_outcomes_inspected':False,'scope':'Authored plant/moment/consensus fixtures only. No learned outcomes, independent author-code parity or theorem validation.'}
(P/'PLANT_VALIDATION.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
