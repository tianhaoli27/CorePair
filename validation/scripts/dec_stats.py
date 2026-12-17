"""All crossed raw rows are retained. Descriptive statistical attribution."""
from pathlib import Path as P
from itertools import permutations,product
import json,csv,math,io,statistics as stats,sys,collections
D=P(__file__).resolve().parents[1]/'results'
def save(name,rows):
 o=io.StringIO()
 y=csv.DictWriter(o,fieldnames=list(rows[0]),lineterminator='\n')
 y.writeheader()
 for d in rows:y.writerow({k:format(x,'.12g') if type(x)==float else x for k,x in d.items()})
 p=D/'processed'/(name+'.csv')
 if '--check' in sys.argv:assert p.read_text()==o.getvalue(),name
 else:p.write_text(o.getvalue())
med=stats.median
blocks={};ref={};cells={};summary=[];structure=[];contrasts=[];gaps=[];dec=[];within=[]
fields='n m size active groups profiles aa as ss scheduled acted AA AS SS Q rows arcs represented total digest bank_hash prefix compile profile prep joint finish internal rss_kib'.split()
for lab in ['D','D2']:
 for line in (D/'raw'/(lab+'.jsonl')).read_text().splitlines():
  r=json.loads(line);key=r['g']+str(r['k'])+'_'+r['bank']
  assert r['status']==0
  if r['rep']=='ref':
   ref[key]=list(map(int,r['stdout'].split(',')));continue
  h,q,num,bh=ref[key]
  z=dict(zip(fields,(int(t) if t.isdigit() else float(t) for t in r['stdout'].split(',')),strict=True))
  assert (h,q,bh)==(z['digest'],z['Q'],z['bank_hash']) and sum(z[f] for f in ['AA','AS','SS'])==q
  assert z['scheduled']==z['aa']+z['as']+z['ss']
  s=r['rule']
  if s=='X':assert z['scheduled']==num and z['represented']==q
  if s=='P':assert z['scheduled']==math.comb(z['size'],2)
  if s=='F':assert z['ss']==z['SS']
  z.update(wall=r['wall_ms'],cpu=r['cpu_ms'],service=z['profile']+z['prep']+z['joint']+z['finish'])
  qid=(key,s,r['rep'],r['exe'])
  b=blocks.setdefault(qid,{})
  assert r['block'] not in b;b[r['block']]=z
assert len(blocks)==168 and len(ref)==7
labels='P C0 F S G X'.split()
for qid,b in blocks.items():
 case,rule,rep,e=qid
 assert set(b)==set(range(5));d=dict(case=case,rule=rule,rep=rep,exe=e)
 for k in b[0]:
  v=[z[k] for z in b.values()]
  if k in fields[:21]:assert len(set(v))==1
  d[k]=med(v) if k!='rss_kib' else max(v)
  if k in ['wall','joint','service']:d[k+'_min']=min(v);d[k+'_max']=max(v)
 summary.append(d);cells[qid]=d
def cell(s,r,e):return cells[case,s,r,e]
for case in ref:
 for k in 'm size active AA AS SS Q total digest bank_hash'.split():
  assert len({cell(s,r,e)[k] for s,r,e in product(labels,'CW','EJ')})==1
 d=cell('P','C','E')
 z=dict(case=case,**{k:d[k] for k in 'm size active AA AS SS Q'.split()},AAshare=(d['AA']/d['Q'] if d['Q'] else ''),SSshare=(d['SS']/d['Q'] if d['Q'] else ''),prior_groups=cell('C0','C','E')['groups'])
 for s in labels:
  for k in ('aa','as','ss','scheduled','represented'):
   v={cell(s,r,e)[k] for r,e in product('CW','EJ')}
   assert len(v)==1
   z[s+'_'+k]=v.pop()
 assert z['F_aa']==z['S_aa'] and z['F_as']==z['S_as']
 structure.append(z)
 for s1,s2 in [('P','C0'),('P','F'),('F','S'),('S','G'),('G','X'),('P','X'),('C0','X')]:
  for r,e in product('CW','EJ'):
   a=(case,s1,r,e);b=(case,s2,r,e)
   o=dict(case=case,from_rule=s1,to_rule=s2,rep=r,exe=e)
   for met in ('wall','joint','service'):
    y=[blocks[a][i][met]/blocks[b][i][met] for i in range(5) if blocks[b][i][met]>0]
    o.update({met+'_median_ratio':cells[a][met]/cells[b][met] if cells[b][met] else '',met+'_paired':med(y) if y else '',met+'_min':min(y) if y else '',met+'_max':max(y) if y else '',met+'_wins':sum(u>1 for u in y)})
   contrasts.append(o)
 for s,r in product(labels,'CW'):
  a=cell(s,r,'E');b=cell(s,r,'J')
  z=dict(case=case,rule=s,rep=r)
  for k in ('wall','cpu','joint','service'):
   lo,hi=sorted([a[k],b[k]])
   z[k+'_spread']=hi/lo if lo else ''
   z[k+'_within10']=int(hi<=lo*1.1);z[k+'_E_over_J']=a[k]/b[k] if b[k] else ''
  gaps.append(z)
 for s in labels:
  for met in ['wall','service','joint']:
   z=[x[met+'_within10'] for x in gaps if x['case']==case and x['rule']==s]
   within.append(dict(case=case,rule=s,time=met,within=sum(z),cells=len(z)))
 for start in ('P','C0'):
  for met in ['wall','cpu','service']:
   # Three-factor log changes averaged over all six paths. Negative logs mean a slowdown.
   def f(state):return cell('X' if 0 in state else start,'C' if 1 in state else 'W','J' if 2 in state else 'E')[met]
   gain=[0.,0.,0.]
   for p in permutations(range(3)):
    X=set()
    for i in p:
     bef=f(X);X.add(i);gain[i]+=math.log(bef/f(X))/6
   overall=f(set())/f({0,1,2})
   assert abs(math.log(overall)-sum(gain))<1e-8
   dec.append(dict(case=case,start=start,metric=met,overall=overall,rule=math.exp(gain[0]),W_to_C=math.exp(gain[1]),E_to_J=math.exp(gain[2]),rule_log=gain[0],repr_log=gain[1],engine_log=gain[2]))
save('D_cells',summary);save('D_struct',structure);save('D_contrasts',contrasts);save('D_gaps',gaps);save('D_log',dec);save('D_within',within)
print('D/D2 ok',len(blocks)*5,'fresh runs',len(ref),'B references')
for s in labels:print(s,*(sum(d['within'] for d in within if d['time']==k and d['rule']==s) for k in ('wall','service','joint')),'of 14')

