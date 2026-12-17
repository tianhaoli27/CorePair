"""Check each sampled bank size for six or seven paired wins in both cohorts."""
import math,random,statistics
import numpy as np
from common import *
for g,grid in [('otc',[.5,5,8,9,10,11,12,13,14,15,18,20,25]),('epinions',[1,2,2.5,3,3.25,3.5,3.75,4,4.5,5,7.5,10])]:
 n,m,raw=info(g);ks=[int(m*x/100) for x in grid];perm=np.random.Generator(np.random.PCG64(7117)).permutation(m)
 saved={}
 for cohort in (1,2):
  ordered=ks[:];random.Random(8117+cohort).shuffle(ordered)
  for k in ordered:
   bank=Path('work/policies')/g/f'n{k}.w'
   if not bank.exists():
    w=np.zeros(m,dtype='<u4');w[perm[:k]]=1;w.tofile(bank)
   sample={mode:[] for mode in ('ROLE','IMPLICIT','WIDTH')}
   seq=list(sample);random.Random(9117+cohort+k).shuffle(seq)
   for rep in range(8):
    for j,mode in enumerate(seq[rep%3:]+seq[:rep%3]):
     r=run(exe(g,'nested',mode,[bank]),'results/phase-validation.jsonl',0,graph=g,total=m,view='nested',mode=mode,cohort=cohort,rep=rep,order=j,bank=k)
     h=metrics(r)[0]['fingerprint']
     if j==0:want=h
     assert h==want
     if rep:sample[mode].append(r['wall_ns'])
   for mode in ('IMPLICIT','WIDTH'):
    saved[k,cohort,mode]=sum(x<y for x,y in zip(sample['ROLE'],sample[mode]))
   log('results/phase-validation-metrics.jsonl',dict(graph=g,bank=k,percent=100*k/m,cohort=cohort,role_wins={a:saved[k,cohort,a] for a in ('IMPLICIT','WIDTH')},median_ms={a:statistics.median(x)/1e6 for a,x in sample.items()}))
 for mode in ('IMPLICIT','WIDTH'):
  left=[];right=[]
  for k in ks:
   if min(saved[k,c,mode] for c in (1,2))>=6:left.append(k)
   else:break
  for k in reversed(ks):
   if max(saved[k,c,mode] for c in (1,2))<=1:right.append(k)
   else:break
  lo=left[-1] if left else None;hi=right[-1] if right else None
  log('results/phase-envelope.jsonl',dict(graph=g,mode=mode,role_through_edges=lo,competitor_from_edges=hi,role_through_pct=100*lo/m if lo else None,competitor_from_pct=100*hi/m if hi else None,rule='monotone observed prefix/suffix, at least six of seven wins in both cohorts at every listed grid point in that prefix/suffix'))
 print(g,flush=True)
