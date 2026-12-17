import numpy as np
from common import *
n,m,p=info('pokec');g='pokec'
for v in ('outcycle','nested'):
 # Degree-one source produces a nonempty singleton for outcycle when its target lies in the fixed point.
 edges=np.memmap(p,mode='r',offset=8+4*n,dtype='<u4',shape=(m,3))
 deg=np.bincount(edges[:,0],minlength=n);off=np.r_[0,deg.cumsum()];one=np.flatnonzero(deg==1);random=np.random.default_rng(7117)
 sample=list(zip(off[one[:4]],random.choice(m,4,replace=False)))
 if v=='nested':
  sample+= [(4369,4370)]  # ordinal pair, no cross-dataset identity assumed
 f=Path('results')/('pokec-points-'+v+'.csv');f.write_text('id,a,b,stratum\n'+''.join(f'{i},{e},{t},degree\n' for i,(e,t) in enumerate(sample)))
 del edges
 for ex in ('raw_points','pokec_points'):
  out=Path('work/spool')/(v+'-'+ex+'.raw')
  run(['work/bin/'+ex,p,n,v,f,out],'results/pokec-point-runs.jsonl',8,cap_mb=4000,graph=g,view=v,mode=ex)
  h=sha(out)
  if ex=='raw_points':want=h
  else:assert h==want
 log('results/pokec-point-checks.jsonl',dict(graph=g,view=v,requests=len(sample),bytes=out.stat().st_size,sha256=h,mismatches=0))
