"""Refine every observed pairwise median sign change. Each comparison uses the same CPU as the original grid."""
import argparse,math,statistics,time
import numpy as np
from common import *
p=argparse.ArgumentParser();p.add_argument('--wait-primary',action='store_true');a=p.parse_args()
if a.wait_primary:
 while not (Path('results/crossover.jsonl').exists() and len({json.loads(l)['graph'] for l in Path('results/crossover.jsonl').read_text().splitlines()})==2):time.sleep(8)
cache={}
def add(r):
 if not r['exit']:cache[r['graph'],r['bank'],r['mode'],r['rep']]=r
for fn in ('density','density-extra'):
 path=Path('results')/(fn+'.jsonl')
 if path.exists():
  for l in path.read_text().splitlines():add(json.loads(l))
for g in ('otc','epinions'):
 n,m,raw=info(g);perm=np.random.Generator(np.random.PCG64(7117)).permutation(m)
 full=sorted({2048}|{max(1,int(m*x)) for x in (.005,.01,.02,.05,.1,.25,.5,1)})
 for A,B in [('ROLE','IMPLICIT'),('ROLE','WIDTH'),('IMPLICIT','WIDTH')]:
  def values(k):
   w=Path('work/policies')/g/f'n{k}.w'
   if not w.exists():
    buf=np.zeros(m,dtype='<u4');buf[perm[:k]]=1;buf.tofile(w)
   for rep in range(8):
    for j,mode in enumerate((A,B) if rep%2==0 else (B,A)):
     if (g,k,mode,rep) not in cache:
      rec=run(exe(g,'nested',mode,[w]),'results/density-extra.jsonl',0,graph=g,view='nested',mode=mode,bank=k,total=m,rep=rep,order=j);add(rec)
    assert metrics(cache[g,k,A,rep])[0]['fingerprint']==metrics(cache[g,k,B,rep])[0]['fingerprint']
   return [[cache[g,k,mode,rep]['wall_ns'] for rep in range(1,8)] for mode in (A,B)]
  def sign(k):
   x,y=values(k);return statistics.median(x)<statistics.median(y)
  grid=[(k,sign(k)) for k in full]
  for (lo,sgn),(hi,other) in zip(grid,grid[1:]):
   if sgn==other:continue
   original=[lo,hi]
   while hi-lo>max(1,math.ceil(.0005*m)):
    mid=(lo+hi)//2
    if sign(mid)==sgn:lo=mid
    else:hi=mid
   results=[]
   for k in (lo,hi):
    x,y=values(k);rat=[u/v for u,v in zip(x,y)]
    results.append(dict(bank=k,percent=100*k/m,A_wins=sum(r<1 for r in rat),ratio_medians=statistics.median(x)/statistics.median(y),paired_ratio_range=[min(rat),max(rat)]))
   log('results/phase-brackets.jsonl',dict(graph=g,A=A,B=B,original=original,lower=results[0],upper=results[1]))
  if all(s==grid[0][1] for _,s in grid):
   log('results/phase-brackets.jsonl',dict(graph=g,A=A,B=B,observed='no coarse-grid reversal',faster=A if grid[0][1] else B))
