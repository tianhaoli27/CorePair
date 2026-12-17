"""Open the saved factor file in a different process without a usable graph path."""
from common import *
for g in ('otc','epinions'):
 n,m,graph=info(g);idx=Path('work')/(g+'-point.idx');pols=sorted((Path('work/policies')/(g+'-sessions')).glob('w*.w'))
 assert idx.is_file() and len(pols)==16;nonexistent=Path('work/spool/nonexistent-input-graph')
 assert not nonexistent.exists();ref={r['request']:r['sha256'] for r in map(json.loads,Path('results/independent-session-checks.jsonl').read_text().splitlines()) if r['graph']==g}
 for rep in range(8):
  prefix='work/spool/reader-'+g+'-' if rep==0 else '-';cmd=['work/bin/engine','OPEN',nonexistent,n,'nested',idx,prefix,*pols]
  r=run(cmd,'results/reader.jsonl',3,graph=g,rep=rep)
  assert len(metrics(r))==16
  if rep==0:
   for i in range(16):
    h=sha(prefix+str(i)+'.csv');assert h==ref[i+1]
    log('results/reader-checks.jsonl',dict(graph=g,request=i+1,sha256=h,index_sha256=sha(idx)))
