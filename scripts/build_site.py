"""Publish only the explicit runtime allowlist, never scientific/private directories."""
from pathlib import Path
import hashlib,json,shutil
P=Path(__file__).resolve().parents[1];out=P/'_site'
if out.exists():shutil.rmtree(out)
out.mkdir();index=json.loads((P/'site/data.json').read_text());names=['index.html','style.css','app.mjs','data.json','data.sha256']+[c['file'] for c in index['cases']];manifest={}
for name in names:
 assert not Path(name).is_absolute() and '..' not in Path(name).parts
 body=(P/'site'/name).read_bytes();target=out/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(body);manifest[name]=hashlib.sha256(body).hexdigest()
(out/'publication-manifest.json').write_text(json.dumps({'files':manifest},indent=2)+'\n');print('Built',len(names)+1,'runtimefiles')
