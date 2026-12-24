"""External domain audit: fixed 7-day nonoverlapping windows, k in {2,3,5}; no future bank information."""
from pathlib import Path
import hashlib, csv, json
from collections import Counter, defaultdict
import argparse
p=argparse.ArgumentParser(); p.add_argument('--data',default='data/CollegeMsg.txt');p.add_argument('--output',default='work/college');a=p.parse_args()
raw=Path(a.data).read_bytes(); assert hashlib.md5(raw).hexdigest()=='cac6751a872aa91d1d1fe24cede118dd'
records=[tuple(map(int,line.split())) for line in raw.splitlines()]
assert len(records)==59835
day0=min(t for u,v,t in records)//86400+1
dayend=max(t for u,v,t in records)//86400
windows=(dayend-day0)//7
counts=defaultdict(Counter)
for u,v,t in records:
 d=t//86400; w=(d-day0)//7
 if 0<=w<windows and u!=v:counts[w][tuple(sorted((u,v)))]+=1
def core(n,edges,k):
 adj=[[] for _ in range(n)]
 for u,v in edges:adj[u].append(v);adj[v].append(u)
 d=list(map(len,adj));live=[x>=k for x in d];q=[v for v,x in enumerate(live) if not x]
 for u in q:
  for v in adj[u]:
   if live[v]:
    d[v]-=1
    if d[v]<k:live[v]=False;q.append(v)
 return live
out=Path(a.output);out.mkdir(parents=True,exist_ok=True);rows=[];skipped=[]
for j in range(windows-1):
 c=counts[j]; nxt=counts[j+1];orig=sorted(c);ids=sorted({x for e in orig for x in e});idx={v:i for i,v in enumerate(ids)}
 edges=[tuple(idx[x] for x in e) for e in orig];n=len(ids)
 for k in [2,3,5]:
  live=core(n,edges,k); eligible=[e for e,(u,v) in enumerate(edges) if live[u] and live[v]]
  if len(eligible)<2:skipped.append((j,k,'bank too small'));continue
  B=sorted(eligible,key=lambda e:(c[orig[e]],hashlib.sha256(f'7117:CM:{j+1}:{k}:{e}'.encode()).digest()))[:512]
  held=[int(orig[e] not in nxt) for e in B]
  name=f'CM{j+1}_k{k}';path=out/f'CM{j+1}'/f'k{k}';path.mkdir(parents=True,exist_ok=True)
  with (path/'case.txt').open('w') as f:
   f.write(f'{n} {len(edges)} {k} {len(B)}\n')
   for u,v in edges:f.write(f'{u} {v}\n')
   for e,h in sorted(zip(B,held)):f.write(f'{e} {h}\n')
  rows.append(dict(case=name,dataset='CM',day=day0+7*j,next_day=day0+7*(j+1),n=n,edges=len(edges),core_n=sum(live),core_edges=len(eligible),bank=len(B),held=sum(held),records=sum(c.values()),source_sha256=hashlib.sha256(raw).hexdigest()))
with (out/'cases.csv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
(out/'skipped.json').write_text(json.dumps(skipped))
print('full windows',windows,'settings',len(rows),'skipped',len(skipped))
