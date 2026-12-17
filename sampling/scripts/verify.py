"""Rebuild all headline statistics from the retained process logs without timing code."""
from pathlib import Path
import csv,io,hashlib,json,statistics as st,math,sys
from collections import defaultdict
root=Path(__file__).resolve().parents[1]
old=root/'reference';new=root/'results'
def rows(p):return list(csv.DictReader(p.open()))
def records(p):
 for line in p.read_text().splitlines():
  r=json.loads(line);assert r['status']==0
  yield r
def near(x,y):assert math.isclose(float(x),float(y),rel_tol=1e-8,abs_tol=1e-9),(x,y)
def emit(path,txt):
 if '--check' in sys.argv:assert path.read_text()==txt,path
 else:path.write_text(txt)
def scorefiles(p):
 r={}
 for g in records(p):
  k=g['g']+str(g['k']); assert k not in r
  lines=list(csv.reader(io.StringIO(g['stdout'])))
  assert g['mode']=='suite'
  r[k]=lines
 return r
v=scorefiles(new/'raw/V.jsonl')
base=scorefiles(old/'V.jsonl')
ref={a['case']:a for a in rows(old/'B_census.csv')}
assert v.keys()==base.keys()==ref.keys() and len(v)==6
summ={(z['case'],z['method'],int(z['pct'])):z for z in rows(new/'processed/V.csv')}
phout=[];checks=0;paired=0;hits=0
seeds=[7117+101*i for i in range(7)]
for k,lines in v.items():
 oldlines=base[k]
 def unique(name,ls):return next(l for l in ls if l[0]==name)
 assert unique('exact',lines)[2]==unique('exact',oldlines)[2]==ref[k]['digest']
 sizes=list(map(int,unique('support',lines)[1:4]))
 assert sizes==[int(ref[k][f]) for f in ['AA','AS','SS']]
 assert unique('census',lines)==unique('census',oldlines)
 def scored(ls):
  return {(l[1],int(l[2]),int(l[-1])):l for l in ls if l[0]=='score' and l[1] in ('control','seedonly')}
 obs=scored(lines);bl=scored(oldlines)
 assert len(obs)==len(bl)==29
 ties=lambda ls:[l for l in ls if l[0]=='tie' and l[1] in ('control','seedonly')]
 assert ties(lines)==ties(oldlines) and len(ties(lines))==29
 phases={(int(l[1]),int(l[2])):l for l in lines if l[0]=='phases'}
 assert len(phases)==28
 for key,t in obs.items():
  # Ignore clock and memory fields. Compare every emitted accuracy field.
  u=bl[key];assert t[:4]+t[7:]==u[:4]+u[7:],(k,key)
  checks+=1
 for pct in (1,10,50,100):
  data=[]
  for sd in seeds:
   raw=obs['control',sd,pct];t=phases[sd,pct];q=sum((x*pct+99)//100 for x in sizes)
   assert int(t[3])==int(raw[3])==q
   prep,extra=map(float,raw[4:6]);pick,replay,other=map(float,t[4:7])
   assert abs(extra-pick-replay-other)<.000001 and min(pick,replay,other)>=0
   rec=float(raw[11]);below=int(next(l for l in ties(lines) if l[1:4]==['control',str(sd),str(pct)])[7])
   if pct==100:assert float(raw[9])==0 and rec==1 and below==0
   data.append([prep,pick,replay,other,extra,prep+extra,rec,below]);paired+=1
  z=dict(case=k,pct=pct,q=q,seeds=len(seeds))
  for col,a in zip('prep_ms select_sort_ms replay_loop_ms other_ms extra_ms cost_ms recall below'.split(),zip(*data)):
   z[col]=round(st.median(a),9)
  for col in ['prep','extra','cost','recall','below']:near(z.get(col+'_ms',z.get(col)),summ[k,'control',pct][col])
  phout.append(z)
 for field in ('disc','recall','hL1'):
  near(obs['seedonly',0,-1][dict(disc=7,recall=11,hL1=8)[field]],summ[k,'seedonly',-1][field])
s=io.StringIO();w=csv.DictWriter(s,fieldnames=phout[0],lineterminator='\n');w.writeheader();w.writerows(phout)
emit(new/'processed/phase-medians.csv',s.getvalue())
# Independent rescan of fixed-rule experiments. No ordered-sampler clock is used here.
g=defaultdict(dict)
for f in ['D','D2']:
 for z in records(old/(f+'.jsonl')):
  if z['rep']=='ref':continue
  k=z['g']+str(z['k'])+'_'+z['bank']
  a=z['stdout'].split(',')
  key=(k,z['rule'],z['rep'],z['exe'])
  assert z['block'] not in g[key]
  g[key][z['block']]=[z['wall_ms'],sum(map(float,a[23:27])),float(a[25]),int(a[9]),int(a[10]),int(a[14])]
assert len(g)==168 and all(sorted(b)==list(range(5)) for b in g.values())
meds={k:list(map(st.median,zip(*r.values()))) for k,r in g.items()}
for r in rows(old/'D_cells.csv'):
 vals=meds[tuple(r[f] for f in ['case','rule','rep','exe'])]
 for a,b in zip(vals,'wall service joint scheduled acted Q'.split()):near(a,r[b])
gap={}
for rule in ['P','X']:
 a=[0,0,0]
 for r in rows(old/'D_gaps.csv'):
  if r['rule']!=rule:continue
  hits+=1
  for j,metric in enumerate(('wall','service','joint')):
   pair=[meds[r['case'],rule,r['rep'],e][j] for e in 'EJ']
   ok=max(pair)<=1.10*min(pair)
   assert int(r[metric+'_within10'])==int(ok)
   a[j]+=int(ok)
 gap[rule]=a
assert hits==28 and gap=={'P':[4,1,1],'X':[12,9,3]}
am={s:meds['amazon5_mix',s,'C','J'] for s in ('P','C0','G','X')}
assert am['G'][3:]==[1513403,1513381,56] and am['X'][3:]==[52,52,56]
ratio=am['G'][0]/am['X'][0]
assert round(ratio,2)==2.65
report=dict(cores=len(v),digests_matched=len(v),sample_runs=paired,accuracy_and_tie_rows_matched=checks,per_core_percentage_grid=[1,10,50,100],seeds=seeds,agreement_counts=gap,controlled_cells=len(g),old_timing_inputs_to_Figure3=0,amazon_speedup=ratio)
emit(new/'checks.json',json.dumps(report,indent=2)+'\n')
print(json.dumps(report))
