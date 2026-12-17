"""V processor only. The column definitions and bootstrap are from the sampling study."""
import os,statistics as s, math, json, sys, random, csv, io
from collections import defaultdict, Counter
from pathlib import Path
D=Path(__file__).resolve().parents[1]/'results'
check='--check' in sys.argv
def read(x):
 a=list(map(json.loads,(D/'raw'/(x+'.jsonl')).read_text().splitlines()))
 for r in a:assert r['status']==0 and r['wall_ms']>0
 return a
def dump(f,data):
 h=io.StringIO()
 fields=list(dict.fromkeys(x for d in data for x in d))
 w=csv.DictWriter(h,fields,lineterminator='\n');w.writeheader()
 for d in data:w.writerow({k:(format(v,'.11g') if type(v)==float else v) for k,v in d.items()})
 dest=D/'processed'/(f+'.csv')
 if check:assert h.getvalue()==dest.read_text(),f
 else:dest.write_text(h.getvalue())
def med(v):return s.median(v)
def numeric(x):return int(x) if x.lstrip('-').isdigit() else float(x)
def boot(x):
 if len(x)==1:return (x[0],x[0],x[0])
 assert len(x)==7
 y=sorted(sum(x[i] for i in a)/7 for a in bootidx)
 return sum(x)/len(x),y[99],y[3899]
rng=random.Random(50217);bootidx=[[rng.randrange(7) for _ in range(7)] for _ in range(4000)]
truth=list(csv.DictReader((D.parent/'reference/B_census.csv').open()))
vr=[]
for r in read('V'):
 g=r['g']+str(r['k'])
 agg=defaultdict(list)
 for line in r['stdout'].splitlines():
  z=line.split(',')
  if z[0]=='exact':
   t=float(z[1]);assert int(z[2])==next(int(v['digest']) for v in truth if v['case']==g)
  if z[0]=='tie':
   tie=list(map(numeric,z[4:]))
  if z[0]=='score' and z[1] in ('control','seedonly','slack'):
   d=dict(zip('seed q prep extra rss disc hL1 bL1 nL1 recall nonzero jac rbo mass precision cov'.split(),map(numeric,z[2:]),strict=True))
   d.update(zip('cut strict tied below lo_hits hi_hits'.split(),tie,strict=True));d['cost']=d['prep']+d['extra']
   if z[1]=='control' and d['cov']==100:assert not d['bL1']
   assert d['lo_hits']-.0001<=100*d['recall']<=d['hi_hits']+.0001
   agg[z[1],d['cov']].append(d)
 for (me,pc),vv in agg.items():
  z=dict(case=g,method=me,pct=pc,trials=len(vv),suite_exact_ms=t)
  for col in vv[0]:
   if col in ('seed','rss','cov'):continue
   a=[row[col] for row in vv]
   z[col]=med(a)
   if col in ('recall','disc','hL1','cost'):
    z[col+'_avg'],z[col+'_lo'],z[col+'_hi']=boot(a)
  vr.append(z)
assert len(vr)==36
dump('V',vr)
print('V: 36 rows across six cores, reference digests and census checks passed.')
