"""Cross-language authored one-update replay, before learned outcomes."""
from pathlib import Path
import json,subprocess
import numpy as np
P=Path(__file__).resolve().parents[1];folder=P/'fixtures-final';folder.mkdir(exist_ok=True)
w=np.array([[.5,.25,.25,0],[.25,.5,0,.25],[.25,0,.5,.25],[0,.25,.25,.5]])
a=np.array([[.1,.3,.3,0],[.3,.1,0,.3],[.3,0,.1,.3],[0,.3,.3,.1]])
rng=np.random.default_rng(124433);errors=[]
for h in [25,100]:
 for method in range(5):
  k=np.array([-.15,-6.7,-.2,-6.5,-.1,-7,-.25,-6.2]);prev=np.array([5.,7.,9.,11.]);v=rng.normal(size=8);plus=rng.normal(size=(h,4));minus=rng.normal(size=(h,4));name=f'{h}-{method}';file=folder/(name+'.txt');file.write_text(' '.join(map(str,[method,h,*k,*prev,*v,*plus.ravel(),*minus.ravel()]))+'\n');output=folder/(name+'.json');subprocess.run([str(P/'collector'),'--fixture',str(file),str(output)],check=True)
  actual=json.loads(output.read_text());q=np.linalg.matrix_power(w,h)@(v.reshape(4,2)**2).sum(1);d=v/np.repeat(np.sqrt(4*q),2)
  def rollout(params,noise):
   f=a+.3*np.diag(params[::2]);g=9.3+.3*params[1::2];x=np.zeros(4);mu=np.zeros(4)
   for t,z in enumerate(noise,1):
    x=f@x+g+np.sqrt(.009375)*z;u=params[::2]*x+params[1::2];c=(x-22)**2+.01*u*u;mu=(t-1)/t*(w@mu)+c/t
   return mu
  p=rollout(k+.5*d,plus);m=rollout(k-.5*d,plus if method==2 else minus) if method in [2,3] else np.zeros(4);value=np.minimum(p,1e6)
  if method==1:value-=prev
  if method in [2,3]:value=(value-np.minimum(m,1e6))/2
  if method==4:value=np.full(4,min(p.mean(),1e6))
  grad=16*np.repeat(value,2)*d;after=k-1e-4*grad
  for key,expected in [('direction',d),('mu_plus',p),('mu_minus',m),('gradient',grad),('after',after)]:
   error=float(np.max(abs(np.array(actual[key])-expected)));errors.append(error);assert np.allclose(actual[key],expected,atol=1e-9,rtol=1e-12),(name,key,error)
  assert actual['update_transitions']==h*(2 if method in [2,3] else 1) and not actual['failed']
result={'passed':True,'authored_updates':10,'max_absolute_difference':max(errors),'tolerance_absolute':1e-9,'tolerance_relative':1e-12,'scientific_collection_started':False,'scope':'Separate NumPy matrix/power simulation and one-update arithmetic versus C++ on supplied authored noise/direction fixtures; not learned-run validation.'};(P/'COLLECTOR_FIXTURES_FINAL.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
