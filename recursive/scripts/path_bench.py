from common import *
for g in ('alpha','otc'):
 n,m,p=info(g);modes=['WIDTH','PATH-ROW','SPLIT-IMPLICIT','SPLIT-ROLE']
 for rep in range(8):
  for j,mode in enumerate(modes[rep%4:]+modes[:rep%4]):
   pref='work/spool/path-'+g+'-'+mode+'-' if rep==0 else '-'
   cmd=['work/bin/'+('width' if mode=='WIDTH' else 'path'),mode,p,n,'path','-',pref,data(g)/'unit.w']
   r=run(cmd,'results/path.jsonl',7,graph=g,view='path',mode=mode,rep=rep,order=j)
   if rep==0:
    digest=sha(pref+'0.csv')
    if j==0:want=digest
    assert want==digest
    log('results/path-checks.jsonl',dict(graph=g,mode=mode,sha256=digest))
