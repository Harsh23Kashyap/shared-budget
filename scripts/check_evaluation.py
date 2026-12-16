"""Scalar-neighbor reconstruction of every recorded demonstration transition."""
from pathlib import Path
import hashlib,json
import numpy as np
P=Path(__file__).resolve().parents[1];out=P/'evaluation';assert json.loads((out/'COMPLETE.json').read_text())['terminal'];m=json.loads((out/'manifest.json').read_text());assert len(m['rows'])==1280
neighbors=[[1,2],[0,3],[0,3],[1,2]];transitions=0;maxerr=0.;keys=set()
for r in m['rows']:
 path=out/r['trace_file'];assert hashlib.sha256(path.read_bytes()).hexdigest()==r['trace_sha256'];noise_path=out/r['noise']['file'];assert hashlib.sha256(noise_path.read_bytes()).hexdigest()==r['noise']['sha256'];raw=P/'analysis'/r['file'];assert hashlib.sha256(raw.read_bytes()).hexdigest()==r['sha256'];source=json.loads(raw.read_text())
 with np.load(path,allow_pickle=False) as data,np.load(noise_path,allow_pickle=False) as supplied:
  x=data['temperatures'];u=data['controls'];k=data['policy'];assert np.array_equal(k,source['final_policy']);assert np.array_equal(x[0],np.full(4,30));assert len(x)==r['realized_transitions']+1;assert u.shape==x.shape and np.isfinite(x).all() and np.isfinite(u).all();assert len(x)<=601
  noise=supplied['noise'];assert noise.shape==(600,4);expected=np.random.default_rng(900000+r['seed']).normal(size=(600,4));assert np.array_equal(noise,expected)
  for i,nb in enumerate(neighbors):
   following=.1*x[:-1,i]+.3*(x[:-1,nb[0]]+x[:-1,nb[1]])+9.3+.3*(k[2*i]*x[:-1,i]+k[2*i+1])+np.sqrt(.009375)*noise[:len(x)-1,i];maxerr=max(maxerr,float(np.max(abs(following-x[1:,i]))));assert np.allclose(following,x[1:,i],atol=1e-9,rtol=1e-12)
   assert np.allclose(u[:,i],k[2*i]*x[:,i]+k[2*i+1],atol=1e-9,rtol=1e-12)
  if not r['numerical_termination']:assert len(x)==601
  transitions+=len(x)-1;keys.add((r['seed'],r['horizon'],r['method']))
assert len(keys)==1280
for name,digest in json.loads((P/'SCIENTIFIC_SEALS.json').read_text())['files'].items():assert hashlib.sha256((P/name).read_bytes()).hexdigest()==digest
proof={'passed':True,'cases':len(keys),'all_recorded_vector_transitions_checked':transitions,'max_absolute_transition_difference':maxerr,'source_and_noise_hashes_checked':True,'original_scientific_seals_unchanged':1303,'scope':'Separate scalar-neighbor arithmetic and control reconstruction for every saved demonstration transition; no field data or efficacy-metric change.'};(out/'independent-check.json').write_text(json.dumps(proof,indent=2)+'\n');print(json.dumps(proof,indent=2))
