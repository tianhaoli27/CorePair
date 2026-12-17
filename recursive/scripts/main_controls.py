from common import *
for g in ('alpha','otc','epinions'):
 modes=['ROLE','IMPLICIT0','IMPLICIT','WIDTH'] if g=='alpha' else ['IMPLICIT0']
 for rep in range(8):
  for j,mode in enumerate(modes[rep%len(modes):]+modes[:rep%len(modes)]):
   prefix='work/spool/main-'+g+'-'+mode+'-' if rep==0 else '-'
   r=run(exe(g,'nested',mode,[data(g)/'unit.w'],prefix),'results/main-controls.jsonl',7,graph=g,view='nested',mode=mode,rep=rep,order=j)
   if rep==0:
    h=sha(prefix+'0.csv');assert h==sha(Path('work/spool')/f'abl-{g}-nested'/'SAFE.csv')
    log('results/main-checks.jsonl',dict(graph=g,mode=mode,sha256=h))
