import argparse,time
from common import *
p=argparse.ArgumentParser();p.add_argument('--wait-residual',action='store_true');o=p.parse_args()
if o.wait_residual:
 while True:
  file=Path('results/residual.jsonl')
  if file.exists() and any(r['graph']=='pokec' and r['view']=='nested' and r['bank']=='unit' and r['rep']==3 and r['mode']=='IMPLICIT' for r in map(json.loads,file.read_text().splitlines())):break
  time.sleep(8)
for v in ('nested','outcycle'):
 for rep in range(4):
  path=Path('work/spool')/f'width-pokec-{v}-'
  r=run(exe('pokec',v,'WIDTH',[data('pokec')/'unit.w'],path if rep==0 else '-'),'results/pokec-width.jsonl',4,cap_s=180,cap_mb=7200,allow=True,graph='pokec',view=v,mode='WIDTH',rep=rep)
  if r['exit']:break
  if rep==0:
   h=sha(str(path)+'0.csv');assert h==sha(Path('work/spool')/f'abl-pokec-{v}'/'SAFE.csv')
   log('results/pokec-width-checks.jsonl',dict(view=v,sha256=h))
 print(v,flush=True)
