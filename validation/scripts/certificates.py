"""Small witnesses checked by recomputation. No third-party libraries."""
from itertools import combinations,product
from collections import Counter,defaultdict
import json,sys
from pathlib import Path
def core(G,k,S):
 V=set(sum((list(e) for e in G),[]))
 while True:
  d=Counter(v for j,e in enumerate(G) if j not in S and set(e)<=V for v in e)
  W={v for v in V if d[v]>=k}
  if W==V:return W
  V=W
def inspect(G,k):
 V=core(G,k,set())
 if len(V)!=len(set(sum((list(e) for e in G),[]))):return
 H=range(len(G));F=[V-core(G,k,{j}) for j in H]
 D=[sum(v in e for e in G) for v in sorted(V)]
 universe=sorted(V-set.union(set(),*F));B={v:0 for v in universe}
 for i,j in combinations(H,2):
  for v in set(universe)-core(G,k,{i,j}):B[v]+=1
 return dict(edges=G,k=k,degree=D,single=[sorted(f) for f in F],immune_b=B)
def find():
 # Preserve every active edge, degree and singleton exit vector. Switch two silent edges.
 for n in range(4,8):
  ids=range(n);E=list(combinations(ids,2))
  for m in range(n,min(len(E)+1,n+6)):
   for G in combinations(E,m):
    d=Counter(v for e in G for v in e)
    if min(d[v] for v in ids)<2:continue
    S=[i for i,e in enumerate(G) if all(d[v]>2 for v in e)]
    if len(S)<2 or len(S)==m:continue
    for i,j in combinations(S,2):
     (a,b),(c,dv)=G[i],G[j]
     if len({a,b,c,dv})<4:continue
     for x,y in ((c,dv),(dv,c)):
      H=list(G);H[i]=tuple(sorted([a,x]));H[j]=tuple(sorted([b,y]))
      if len(set(H))<m:continue
      r=inspect(G,2);s=inspect(H,2)
      if r and s and r['single']==s['single'] and r['immune_b']!=s['immune_b']:
       assert r['degree']==s['degree'];return [r,s]
def test():
 pair=json.loads((Path(__file__).resolve().parents[1]/'counterexamples/fixtures.json').read_text())['switch'] if '--verify' in sys.argv else find()
 assert pair
 r,s=[inspect(tuple(tuple(e) for e in g['edges']),g['k']) for g in pair]
 assert r['single']==s['single'] and r['degree']==s['degree'] and r['immune_b']!=s['immune_b']
 # D inequality does not preclude equality of every subsequent row outcome.
 def ids(S):
  return {i for i,q in enumerate(['e','f','g','e','g']) if q not in S}
 def sol(S):
  I=ids(S);return {v for v,p in [('x',{0,1}<=I),('y',2 in I and bool({3,4}&I))] if p}
 assert (ids({'e'})^ids({'f'}))&{2,3,4}=={3}
 for z in range(8):
  Z={x for i,x in enumerate('efg') if (z>>i)&1};assert sol(Z|{'e'})==sol(Z|{'f'})
 # Truss k=3. Repeated hits to a single triangle are not two losses.
 E=list(combinations(range(4),2));T=[set(combinations(t,2)) for t in combinations(range(4),3)]
 def lose(d):return sorted(set(E)-set.union(set(),*(t for t in T if not t&d)))
 for e in E:assert lose({e})==[e]
 same=lose({(0,1),(0,2)});opp=lose({(0,1),(2,3)})
 assert len(same)==3 and (1,2) not in same and len(opp)==6
 # Surviving witnesses can be disjoint but redundant. A shared two-input witness defeats an emptiness test.
 # A single hidden ID can depend disjunctively on two facts. No singleton hit, one pair hit.
 assert all({'a','b'}-S for S in [{'a'},{'b'}]) and not {'a','b'}-{'a','b'}
 # Pair-specific edge identity test and containment.
 G=[(0,1),(0,2),(1,2),(3,4),(3,5),(4,5),(0,3)]
 assert core(G,2,{0})==core(G,2,{0,6})=={3,4,5}
 return dict(switch=[r,s],truss_k3_K4={'same_triangle':same,'opposite':opp},covered_masks_checked=8,overlap_graph=G)
if __name__=='__main__':
 out=test()
 if '--verify' in sys.argv:
  assert json.loads(json.dumps(out))==json.loads((Path(__file__).resolve().parents[1]/'counterexamples/fixtures.json').read_text())
  print("Certificates verified")
 else:print(json.dumps(out,indent=1))
