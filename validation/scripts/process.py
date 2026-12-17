"""CPython 3.12.16. All frequencies/times from retained raw records."""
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
def cat(R,names):
 z=defaultdict(list)
 for v in R:z[tuple(v[k] for k in names)].append(v)
 return z
af='rows m bank visits blocks checks load compile select profile work project kernel finish points elapsed peak hash phash'
cf='m triangles core bank groups postings tests witnesses keys replay interacting excess total load enum compile select profile join replay_ms scans4 npoints points elapsed peak hash phash'
for labset,out in [(['A','A2'],'A'),(['C','C2','C3'],'C')]:
 allrows=[]
 for f in labset:
  d=read(f)
  for r in d:
   r['batch']=f
   r.update(zip((af if out=='A' else cf).split(),map(numeric,r['stdout'].split(',')),strict=True))
  for k,v in cat(d,['g','k','b']).items():
   for field in ('phash','hash','bank','m'):
    assert len(set(z[field] for z in v))==1,(field,k)
   if out!='A':
    for field in ('total','interacting','excess','triangles','core'):assert len(set(z[field] for z in v))==1
    for z in v:
     if z['mode'] in ('explicit','factor'):assert z['keys']==z['replay']<=z['witnesses']
     if z['mode']=='explicit':assert z['keys']==z['interacting']
  for k,v in cat(d,['g','k','b','mode']).items():
   assert sorted(x['rep'] for x in v)==[0,1,2]
   rec=dict(zip(['g','k','requested','mode'],k),batch=f)
   for field in ['wall_ms','cpu_ms']+(af if out=='A' else cf).split():
    l=[z[field] for z in v];rec[field]=max(l) if field=='peak' else med(l)
    if field=='wall_ms':rec.update(wall_min=min(l),wall_max=max(l))
   if out!='A':
    rec.update(group_pct=100*(1-rec['groups']/rec['bank']),raw_per_key=rec['interacting']/rec['keys'] if rec['keys'] else '',mean_scan=rec['scans4']/4)
   allrows.append(rec)
 dump(out,allrows)
print('A and C checks passed')
def boot(x):
 if len(x)==1:return (x[0],x[0],x[0])
 assert len(x)==7
 y=sorted(sum(x[i] for i in a)/7 for a in bootidx)
 return sum(x)/len(x),y[99],y[3899]
rng=random.Random(50217);bootidx=[[rng.randrange(7) for _ in range(7)] for _ in range(4000)]
def need(p):return math.ceil(math.log(.05)/math.log1p(-p))
def hit(p,q=1048576):return -math.expm1(q*math.log1p(-p))
cold=[];truth=[];est=[];targets=[];bud=[]
for (g,),batch in cat(read('B'),['case']).items():
 scores=[];resident=[];digests=set();tbase=None;raw=defaultdict(list)
 for r in batch:
  k=r['mode'];hdr={};kk=0
  for line in r['stdout'].splitlines():
   tag,*a=line.split(',')
   if tag=='score':
    method=a.pop(0)
    rec=dict(zip('seed q prep ms rss disc hL1 bL1 nL1 recall nonzero jac rbo mass precision cov'.split(),map(numeric,a),strict=True))
    rec['cost']=rec['ms']+rec['prep']
    rec['method']=method;rec['budget']=rec['cov'] if method in ('stratified','boundaryIS') else rec['q']
    scores.append(rec);continue
   if tag=='isolated':
    kk+=sum(map(float,a[3:5]));continue
   a=list(map(numeric,a))
   if tag=='resident':
    i,op,sc,h,memory,size=a;digests.add(h)
    if i:resident.append(sc)
    hdr.update(open_ms=op,bytes=size)
   if tag=='prefix':
    lt,core,prof,_,n,m,active=a;hdr.update(load_ms=lt,core_ms=core,profile_ms=prof,prefix_ms=sum(a[:3]))
   if tag=='exact':
    kk,h,_,Q,K,btot,probes=a;digests.add(h)
   if tag=='census':hidden,H,N,T,bmin,b10,v,b90,b99,vmax=a
   if tag=='support':
    aa,ass,ss,_=a;assert aa+ass+ss==K
  if k!='suite':
   if k!='resident':hdr['marginal_ms']=kk
   else:hdr['scan_ms']=med(resident[-3:])
   raw[k].append(dict(**hdr,cpu_ms=r['cpu_ms'],wall_ms=r['wall_ms'],peak_kib=r['rss_kib']))
 assert len(digests)==1 and len(resident)==9 and len(scores)==103
 P=math.comb(m,2)
 truth.append(dict(case=g,n=n,m=m,P=P,active_groups=active,K=K,AA=aa,AS=ass,SS=ss,Q=Q,p=Q/P,q95=need(Q/P),hit1M=hit(Q/P),hidden=hidden,H=int(H),B=btot,N_float=N,T=int(T),B_over_N=btot/N,**{f'b{p}':x for p,x in enumerate([bmin,b10,v,b90,b99,vmax])},q95median=need(v/P),q95min=need(bmin/P),q95max=need(vmax/P),hitmedian=hit(v/P),digest=next(iter(digests))))
 for k,vv in raw.items():
  assert len(vv)==3
  z={x:(max if x=='peak_kib' else med)([row[x] for row in vv]) for x in vv[0]}
  if k=='exact':tbase=z['marginal_ms']
  if k=='resident':z.update(hot9_ms=med(resident))
  cold.append(dict(case=g,mode=k,**z))
 for (method,budget),rr in cat(scores,['method','budget']).items():
  z=dict(case=g,method=method,budget=budget,q=rr[0]['q'],trials=len(rr))
  if len(rr)>1:assert [x['seed'] for x in rr]==[7117+i*101 for i in range(7)]
  for col in 'prep ms cost disc hL1 bL1 nL1 recall nonzero jac rbo mass precision cov'.split():
   x=[a[col] for a in rr]
   if x[0]<0:continue
   z[col]=med(x)
   if col in ('cost','disc','hL1','recall','nonzero','rbo'):
    z[col+'_avg'],z[col+'_lo'],z[col+'_hi']=boot(x)
  if method=='stratified' and budget==100:assert all(a['hL1']==a['bL1']==0 for a in rr)
  est.append(z)
 for (method,),vlist in cat([z for z in est if z['case']==g],['method']).items():
  vlist=sorted(vlist,key=lambda x:x['budget'])
  for tp,th,dr in [('disc',.9,1),('recall',.9,1),('hL1',.1,-1)]:
   x=next((z for z in vlist if tp in z and z[tp]*dr>=th*dr),{})
   targets.append(dict(case=g,method=method,metric=tp,grid=x.get('budget','NA'),q=x.get('q',''),median=x.get(tp,''),ms=x.get('cost',''),definition='first preset checkpoint'))
  for frac in [.5,1]:
   x=next((z for z in reversed(vlist) if (z['cost'] if method!='exact' else tbase)<=tbase*frac),{})
   row=dict(case=g,budget_fraction=frac,ms_limit=tbase*frac,method=method,grid=x.get('budget','NA'))
   if x:row.update(cost=x['cost'] if method!='exact' else tbase,**{k:x.get(k,'') for k in ('q','disc','recall','hL1','rbo','mass')})
   bud.append(row)
for name,rows in zip('B_census B_process B_scores B_targets B_budget'.split(),[truth,cold,est,targets,bud]):dump(name,rows)
print('B checks passed',len(est),'checkpoints')


views=read('R')
out=[]
for x in views:
 x.update(zip('prepare q1 q2 q3 q4 elapsed hash'.split(),map(numeric,x['stdout'].split(',')),strict=True))
for (g,k),vv in cat(views,['g','k']).items():
 assert {x['hash'] for x in vv}=={x['hash'] for x in allrows if x['g']==g and x['k']==k and x['bank']==4096}
for (g,k,m),vv in cat(views,['g','k','mode']).items():
 assert len(vv)==4
 out.append(dict(g=g,k=k,method=m,**{t:med([x[t] for x in vv]) for t in 'prepare q1 q2 q3 q4 elapsed wall_ms cpu_ms'.split()}))
dump('R',out)
for fn in ('A2','B2'):
 def key(x):return tuple(x[t] for t in ('g','k','mode','rep'))
 def fingerprint(r):
  if fn=='A2':return r['stdout'].split(',')[-2:]
  if r['mode']=='exact':return r['stdout'].splitlines()[1].split(',')[2]
  return r['stdout'].split(',')[-1]
 fingerprints={key(x):fingerprint(x) for x in read(fn)}
 for r in read(fn+'.overlap'):assert fingerprints[key(r)]==fingerprint(r)
t2=read('B2')
for r in t2:
 prefix,*ans=r['stdout'].splitlines();kernel=0;g=r['case']=r['g']+str(r['k'])
 r['pre']=sum(map(float,prefix.split(',')[1:4]))
 for a in ans:
  z=a.split(',')
  if z[0]=='exact':kernel=float(z[1]);dg=int(z[2]);r['peak']=int(z[3])
  elif z[0]=='isolated':kernel=sum(map(float,z[4:6]));r['peak']=int(z[6])
  elif z[0]=='verify':dg=int(z[1])
 if r['mode']!='seedonly':assert dg==next(v['digest'] for v in truth if v['case']==g)
 r['kernel']=kernel
table=[]
for (g,m),vv in cat(t2,['case','mode']).items():
 assert len(vv)==3
 table.append(dict(case=g,mode=m,**{f:med([x[f] for x in vv]) for f in 'pre kernel cpu_ms wall_ms'.split()},peak=max(x['peak'] for x in vv)))
dump('B2',table)
for (g,k,b),vv in cat(allrows,['g','k','bank']).items():
 assert len(set((x['hash'],x['phash']) for x in vv))==1
assert len(read('A2'))==30 and len(read('A'))==120 and len(read('B2'))==54
assert len(read('C3'))==72 and len(read('C'))==147 and len(read('C2'))==108 and len(read('R'))==64
# Overlapping measurements for the five Table 2 snapshots. Values transcribed from the polished source.
for case,m,Q,B,H0,pct,pr in [('astro10',158774,30545,43405,327,80.35,51.75),('amazon5',208384,630799,3678352,8597,41.73,94.69),('dblp10',180276,507447,1528781,1750,42.37,86.36),('pokec8',20181409,1978517,2446422,38770,82.12,30.68),('pokec24',11722411,17094172,42495471,12446,44.11,80.44)]:
 z=next(x for x in truth if x['case']==case)
 assert (z['m'],z['Q'],z['B'],z['hidden'])==(m,Q,B,H0)
 assert round(100*z['H']/B,2)==pct
 sl=next(x for x in est if x['case']==case and x['method']=='slack')
 assert round(100*sl['hL1'],2)==pr
print('Secondary cohorts, R, Table 2 overlap and incident digests passed.')


arr=read('N')
assert len(arr)==89
for x in arr:x.update(zip('n m bank groups replay Q B digest prefix profile query total peak'.split(),map(numeric,x['stdout'].split(',')),strict=True))
for (g,k,b),v in cat(arr,['g','k','b']).items():
 for t in 'Q B digest m n'.split():assert len({x[t] for x in v})==1,(g,k,b,t)
 if b==0 and k!=50:
  assert next(z['digest'] for z in truth if z['case']==g+str(k))==v[0]['digest']
nt=[]
for (g,k,b,mode),v in cat(arr,['g','k','b','mode']).items():
 assert len(v)==(3 if g=='amazon' and not b else 4)
 nt.append(dict(g=g,k=k,b=b,mode=mode,trials=len(v),**{f:(max if f in ('peak','digest') else med)([x[f] for x in v]) for f in 'n m bank groups replay Q B digest prefix profile query total wall_ms cpu_ms peak'.split()}))
dump('N',nt)
tri=list(csv.reader((D/'raw'/'triple.csv').open()))[1:]
assert [int(t[4]) for t in tri]==[1,1,0,1,2]
print('N passed. Scored timing records:',sum(len(read(t)) for t in ('A','A2','N','B','B2','C','C2','C3','R')))


vr=[]
for r in read('V'):
 g=r['g']+str(r['k'])
 agg=defaultdict(list)
 for line in r['stdout'].splitlines():
  z=line.split(',')
  if z[0]=='exact':
   t=float(z[1]);assert int(z[2])==next(v['digest'] for v in truth if v['case']==g)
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
print('V passed, 6 more suites, 840 scored processes in total.')

