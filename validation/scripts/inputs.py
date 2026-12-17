"""Pinned public sources only. No writing to any source checkout."""
from pathlib import Path as P
import os,hashlib,sys,shutil,json,subprocess as sp, urllib.request
def env(x):return P(os.environ[x]).resolve()
C,D,B,N,I=map(env,['CORE','DATA','BIN','NET','IDX'])
def check(p,h):
 with p.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==h,p
raw=D/'raw';raw.mkdir(parents=True,exist_ok=True);N.mkdir(parents=True,exist_ok=True);I.mkdir(parents=True,exist_ok=True)
for d in json.loads((C/'inputs/datasets.json').read_text()):
 g=d['dataset']
 if g not in ('amazon','astro','dblp','pokec','livejournal'):continue
 p=raw/d['source_name'];out=N/g
 if not (out/'graph.u32').exists():
  if not p.exists():
   with urllib.request.urlopen(d['url'],timeout=300) as resp,p.open('xb') as f:shutil.copyfileobj(resp,f)
  check(p,d['compressed_sha256']);out.mkdir(exist_ok=True)
  z=sp.Popen(['gzip','-dc',p],stdout=sp.PIPE)
  sp.run([B/'normalize','normalize',out,'3000000',str(d['source_rows_cap'])],stdin=z.stdout,check=True)
  assert z.wait()==0
 for t,f in [('graph.u32','edge_file_sha256'),('graph.ids.u32','id_file_sha256')]:check(out/t,d[f])
 for k in ([8,24] if g=='pokec' else [dict(amazon=5,astro=10,dblp=10,livejournal=8)[g]]):
  x=I/(g+str(k))
  if not x.exists():
   sp.run([B/'exporter',out/'graph.u32',str(k),'0','71','indexstar','1'],env=dict(os.environ,PAIRCORE_FACTORS=str(x)),check=True)
sp.run([sys.executable,C/'views/scripts/prepare.py','epinions','--raw-cache',raw,'--output',D],check=True,cwd=C/'views')
