"""Fixed post-training demonstration traces, separate from efficacy assessment."""
from pathlib import Path
import hashlib,json
import numpy as np
P=Path(__file__).resolve().parents[1];out=P/'evaluation';assert not out.exists(),'Preserve first demonstration outputs.';out.mkdir();(out/'noise').mkdir();(out/'traces').mkdir()
a=np.array([[.1,.3,.3,0],[.3,.1,0,.3],[.3,0,.1,.3],[0,.3,.3,.1]])
cohort=json.loads((P/'COHORT.json').read_text());noises={};noise_receipts={}
for seed in cohort['seeds']:
 noise=np.random.default_rng(900000+seed).normal(size=(600,4));file=f'noise/{seed}.npz';np.savez_compressed(out/file,noise=noise);noises[seed]=noise;noise_receipts[seed]={'file':file,'sha256':hashlib.sha256((out/file).read_bytes()).hexdigest()}
rows=[]
for r in sorted([json.loads(x)for x in (P/'analysis/receipts.jsonl').read_text().splitlines()],key=lambda r:(r['seed'],r['horizon'],r['method'])):
 raw=P/'analysis'/r['file'];assert hashlib.sha256(raw.read_bytes()).hexdigest()==r['sha256'];run=json.loads(raw.read_text());params=np.array(run['final_policy']);k,b=params[::2],params[1::2];f=a+.3*np.diag(k);g=9.3+.3*b;x=np.full(4,30.);states=[x.copy()];controls=[k*x+b];failed=False
 for z in noises[r['seed']]:
  x=f@x+g+np.sqrt(.009375)*z
  if not np.isfinite(x).all() or max(abs(x))>1e6:failed=True;break
  states.append(x.copy());controls.append(k*x+b)
 file=f'traces/{r["seed"]}-{r["horizon"]}-{r["method"]}.npz';np.savez_compressed(out/file,temperatures=np.array(states),controls=np.array(controls),policy=params)
 rows.append({**r,'trace_file':file,'trace_sha256':hashlib.sha256((out/file).read_bytes()).hexdigest(),'noise':noise_receipts[r['seed']],'realized_transitions':len(states)-1,'numerical_termination':failed,'initial_temperature':30})
(out/'manifest.json').write_text(json.dumps({'numpy_version':np.__version__,'engine':'PCG64 default_rng','noise_seed_offset':900000,'horizon':600,'rows':rows},indent=2)+'\n');(out/'COMPLETE.json').write_text(json.dumps({'terminal':True,'traces':len(rows),'shared_noise_inputs':len(noises),'training_rerun':False},indent=2)+'\n');print('Terminal',len(rows),'demonstration traces,64shared noise streams; no training.')
