"""Exhaustive check of the six-vertex example in Figure 1 (standard library only)."""
import itertools as it, json
V=set('vawybx')
di={'av','aw','ax'}
dj={'bv','by','bx'}
E=di|dj|{'vw','vy','wx','xy','wy'}
def core(deleted):
    # Enumerate induced subgraphs and take the union of all feasible subsets.
    def feasible(S):
        return all(sum(t in edge and set(edge)<=S for edge in E-deleted)>=3 for t in S)
    subsets=[set(q) for j in range(7) for q in it.combinations(sorted(V),j)]
    U=set.union(*(S for S in subsets if feasible(S)))
    assert feasible(U)
    return U
def n(t):return set.union(*(set(e) for e in E if t in e))-{t}
s={t:len(n(t))-3 for t in sorted(V)}
assert core(set())==V and s=={'a':0,'b':0,'v':1,'w':1,'x':1,'y':1}
F={e:V-core({e}) for e in E}
assert all(F[i]=={'a'} for i in di) and all(F[j]=={'b'} for j in dj)
assert all(not F[e] for e in E-di-dj)
def loss(t,e):
    assert t not in F[e]
    return n(t)&(F[e]|(set(e) if t in e else set()))
for t in 'vx':
    assert all(loss(t,i)=={'a'} for i in di)
    assert all(loss(t,j)=={'b'} for j in dj)
def hit(e,f):return {t for t in V-F[e]-F[f] if len(loss(t,e)|loss(t,f))>s[t]}
def excess(e,f):return V-core({e,f})-F[e]-F[f]
sv={e for e in E-di-dj if 'v' in e}
assert sv=={'vw','vy'}
pairs=list(it.combinations(sorted(E),2))
for e,f in pairs:assert bool(hit(e,f))==bool(excess(e,f))
examples={'AA':list(it.product(sorted(di),sorted(dj))),'AS':list(it.product(sorted(di),['vy'])),'SS':list(it.combinations(sorted(sv),2))}
classes={k:{frozenset(x) for x in v} for k,v in examples.items()}
assert [len(c) for c in classes.values()]==[9,3,1] and len(set.union(*classes.values()))==13
results={}
for typ,ps in examples.items():
    outs={''.join(sorted(excess(e,f))) for e,f in ps}
    first={''.join(sorted(hit(e,f))) for e,f in ps}
    assert first==({'vx'} if typ=='AA' else {'v'}) and len(outs)==1 and '' not in outs
    results[typ]=dict(pairs=len(ps),first=next(iter(first)),excess=next(iter(outs)))
print(json.dumps(dict(k=3,D=sorted(E),D_i=sorted(di),D_j=sorted(dj),slack=s,
  postings={t:['a','b'] for t in 'vx'},checked_pairs=len(pairs),examples=results,
  description='Figure 1 shows the AA key. AS and SS are additional controls on the same graph.',mismatches=0),indent=2))
