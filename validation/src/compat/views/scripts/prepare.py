"""Fetch pinned SNAP snapshots, compact identifiers and reproduce exact graph and bank bytes."""
import argparse,array,gzip,os,random,shutil,struct,subprocess,sys,tempfile,urllib.request
import numpy as np
from common import *
p=argparse.ArgumentParser();p.add_argument('graphs',nargs='*');p.add_argument('--output',type=Path,default=Path('work/data'));p.add_argument('--raw-cache',type=Path,default=Path('work/raw'));a=p.parse_args()
spec=json.loads(Path('scripts/sources.json').read_text())
def uints(path,values):np.asarray(values,dtype='<u4').tofile(path)
def small_policies(d,m):
 order=random.Random(7117).sample(range(m),min(4096,m))
 for size in [24,2048]:
  w=np.zeros(m,dtype='<u4')
  for j,e in enumerate(order[:size]):w[e]=4294967295 if j%7==0 else 1+(37*e+13*j)%251
  w.tofile(d/f'b{size}.w')
 np.ones(m,dtype='<u4').tofile(d/'unit.w')
for g in a.graphs or spec:
 s=spec[g];raw=a.raw_cache/s['file'];raw.parent.mkdir(parents=True,exist_ok=True)
 if not raw.exists():
  with tempfile.NamedTemporaryFile(dir=raw.parent,delete=False) as out:
   tmp=Path(out.name)
   try:
    with urllib.request.urlopen(s['url'],timeout=180) as f:shutil.copyfileobj(f,out,1<<20)
    out.flush()
    if sha(tmp)!=s['sha256']:raise ValueError(g+' raw checksum')
    tmp.replace(raw)
   finally:tmp.unlink(missing_ok=True)
 assert sha(raw)==s['sha256'],g
 d=a.output/g
 if d.is_symlink():raise ValueError('Choose a new --output directory. Existing read-only input link: '+str(d))
 d.mkdir(parents=True,exist_ok=True)
 if g=='pokec':
  subprocess.run(['work/bin/pokec_input',raw,d],check=True)
  m=30622564;order=np.random.Generator(np.random.PCG64(7117)).choice(m,160000,replace=False)
  for k in [24,2048,32768,153112]:
   w=np.zeros(m,dtype='<u4');w[order[:k]]=1;w.tofile(d/f'b{k}.w')
 else:
  nodes=set();edge={};signed=g in ('alpha','otc','epinions');btc=g in ('alpha','otc')
  with gzip.open(raw,'rt') as lines:
   for j,line in enumerate(lines):
    if not line.strip() or line.lstrip().startswith(('#','%')):continue
    arow=line.split(',' if btc else None);u,v=map(int,arow[:2])
    if signed:nodes.update((u,v))
    if u==v:continue
    nodes.update((u,v))
    if btc:
     ts=float(arow[3]);key=(u,v);value=(ts,j,1 if int(arow[2])>0 else 2)
     if key not in edge or value[:2]>edge[key][:2]:edge[key]=value
    elif signed:edge[u,v]=1 if int(arow[2])>0 else 2
    else:edge[min(u,v),max(u,v)]=0
  ids=sorted(nodes);ix={u:i for i,u in enumerate(ids)};uints(d/'source-ids.u32',ids)
  with (d/('graph.db' if signed else 'graph.u32')).open('wb') as f:
   if signed:f.write(struct.pack('<II',len(ids),len(edge))+bytes(4*len(ids)))
   for u,v in sorted(edge):
    if signed:f.write(struct.pack('<III',ix[u],ix[v],edge[u,v][2] if btc else edge[u,v]))
    else:f.write(struct.pack('<II',ix[u],ix[v]))
  small_policies(d,len(edge))
 for name,expected in s['derived'].items():
  if sha(d/name)!=expected:raise ValueError((g,name))
 print(g,'verified',flush=True)
