"""Generate one representative of every unlabelled graph on at most seven vertices."""
import argparse,itertools,collections,hashlib
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('out',type=Path);p.add_argument('--networkx',action='store_true');args=p.parse_args()
def canon(n,adj):
 degree=[sum(row) for row in adj]
 bins=collections.defaultdict(list)
 for u,row in enumerate(adj):
  color=(degree[u],tuple(sorted(degree[v] for v in range(n) if row[v])))
  bins[color].append(u)
 classes=[list(itertools.permutations(bins[c])) for c in sorted(bins)]
 pairs=list(itertools.combinations(range(n),2));best=None
 for blocks in itertools.product(*classes):
  order=sum(blocks,())
  code=0
  for i,(u,v) in enumerate(pairs):code|=adj[order[u]][order[v]]<<i
  if best is None or code<best:best=code
 return best or 0
def gen():
 masks=[0]
 for n in range(8):
  pairs=list(itertools.combinations(range(n),2))
  for mask in masks:yield n,[p for i,p in enumerate(pairs) if mask>>i&1]
  if n==7:break
  nxt=set()
  for mask in masks:
   a=[[0]*(n+1) for _ in range(n+1)]
   for i,(u,v) in enumerate(pairs):a[u][v]=a[v][u]=mask>>i&1
   for neighbors in range(1<<n):
    for u in range(n):a[u][n]=a[n][u]=neighbors>>u&1
    nxt.add(canon(n+1,a))
  masks=sorted(nxt)
def nxgen():
 import networkx as nx
 for g in nx.graph_atlas_g():yield len(g),sorted(tuple(sorted(e)) for e in g.edges)
sizes=[0]*8;out=bytearray()
for n,edges in (nxgen() if args.networkx else gen()):
 sizes[n]+=1;out.extend([n,len(edges)])
 for e in edges:out.extend(e)
assert sizes==[1,1,2,4,11,34,156,1044]
args.out.write_bytes(out);print('counts',sizes,'sha256',hashlib.sha256(out).hexdigest())
