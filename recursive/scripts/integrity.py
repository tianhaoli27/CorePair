"""Byte-check stored process exports and reduce the comparison to small receipts."""
from common import *
p=Path('results/stress-checks.jsonl')
checks=[]
for v in ('nested','outcycle'):
 for b in ('b2048','b32768','b153112','unit'):
  base=Path('work/spool');items={}
  for mode in ('ROLE','IMPLICIT'):
   f=base/f'stress-{v}-{b}-{mode}-0.csv'
   if f.exists():items[mode]=sha(f)
  if b=='unit':
   for mode in ('NONE','SAFE','BIT'):items[mode]=sha(base/f'abl-pokec-{v}'/(mode+'.csv'))
   for mode in ('RESIDUAL','IMPLICIT'):
    f=base/f'innov-pokec-{v}-{mode}-unit-0.csv'
    if f.exists():items['separate_'+mode]=sha(f)
  if len(set(items.values()))!=1:raise ValueError((v,b,items))
  checks.append(dict(view=v,bank=b,methods=list(items),sha256=next(iter(items.values())),distinct_hashes=1))
p.write_text(''.join(json.dumps(x,separators=(',',':'))+'\n' for x in checks))
