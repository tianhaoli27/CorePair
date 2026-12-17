"""Test two edge cases of the active guard using direct pair-by-pair peeling."""
import itertools, json
from check_plan import query, peel, sha, stats
def complete(start,n):
    return set(itertools.combinations(range(start,start+n),2))
def verify(name,n,k,E,bank,field):
    V=set(range(n))
    assert peel(V,E,k)==V
    t={e:bank.get(e,0)for e in E}
    stats.clear()
    observed=query(V,E,k,t)
    F={e:V-peel(V,E-{e},k)for e in bank}
    out='vertex,d_core,a_single,b_union_correction,all_pair_losses\n'
    for v in range(n):
        deg=sum(v in e for e in E)
        a=sum(t[e]for e in bank if v in F[e])
        b=total=0
        for e,f in itertools.combinations(bank,2):
            if v not in peel(V,E-{e,f},k):
                total+=t[e]*t[f]
                if v not in F[e]|F[f]:b+=t[e]*t[f]
        out+=f'{v},{deg},{a},{b},{total}\n'
        assert b==0
    assert sha(out.encode())==observed and stats[field]>0
    print(json.dumps(dict(name=name,n=n,m=len(E),k=k,bank=[[*e,w]for e,w in bank.items()],single_exits=[sorted(F[e]) for e in bank],stats=stats,sha256=observed,wrong_rows=0),sort_keys=True))
# Losing the first triangle removes the entire middle path.
E=complete(0,3)|complete(4,3)|{(2,3),(3,4)}
verify('lost_seed',7,2,E,{(0,1):7,(2,3):11},'seed_skipped')
# Each K4 closure removes its two buffers and their common neighbor 12.
# The other K4 survives. Row 13 loses only the common neighbor in either closure.
E=complete(0,4)|complete(4,4)|complete(14,6)
for v in range(8):E.add((v,8+v//2))
for b in range(8,12):E.update({(b,12),(b,14),(b,15)})
E.add((12,13));E.update((13,v)for v in range(14,18))
verify('overlapping_loss',20,4,E,{(0,1):7,(4,5):11},'zero_net_member')

