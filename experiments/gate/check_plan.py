"""Executable transcription of the ten-line residual algorithm against original weighted receipts."""
import json,sys,hashlib,csv
from pathlib import Path
from collections import Counter,defaultdict
ROOT=Path('../base')
sys.path.insert(0,str(ROOT/'weights'))
from oracle_weighted import atlas,MODELS,skew_weight
stats=Counter()
def sha(x):return hashlib.sha256(x).hexdigest()
def peel(V,E,k):
    V=set(V)
    while True:
        deg=Counter(u for e in E if set(e)<=V for u in e)
        rem={v for v in V if deg[v]<k}
        if not rem:return V
        V-=rem
def tight_components(V,E,k):
    d={v:sum(v in e and set(e)<=V for e in E)for v in V}
    c={v:v for v in V if d[v]==k}
    for u,v in E:
        if u in c and v in c and c[u]!=c[v]:
            a,b=c[u],c[v]
            for w in c:
                if c[w]==b:c[w]=a
    return d,c
def pairs(m):return (m[0]**2-m[1])//2
def mass(D,t):return sum(t[e]for e in D),sum(t[e]**2 for e in D)
def query(V,E,k,t):
    # 1: all original core edges, with weights only on the bank
    deg,root=tight_components(V,E,k)
    D={e for e in E if t[e]};S=set();A=defaultdict(list);seed={}
    for e in sorted(D):
        u,v=e;x=u if u in root else v
        if x not in root:S.add(e);continue
        A[root[x]].append(e);seed.setdefault(root[x],x)
    # 2: active component profile and singleton moments
    a={v:[0,0]for v in V};b=Counter();F={};L={};weight={}
    neigh={v:set(u for u in V if tuple(sorted((v,u))) in E)for v in V}
    for i,members in A.items():
        F[i]=V-peel(V,E-{members[0]},k)
        L[i]={v:len(neigh[v]&F[i])for v in V-F[i]}
        weight[i],sq=mass(members,t)
        for v in F[i]:
            a[v][0]+=weight[i];a[v][1]+=sq
    rank={i:j for j,i in enumerate(A)}
    for i in A:
        # 3,4: rebuild small residual components directly
        R=V-F[i];remaining,cc=tight_components(R,E,k);T=defaultdict(list)
        # 5: each distinct surviving second active group gets one credit
        for j in A:
            if rank[i]>=rank[j]:continue
            crossing=sum(L[i][v]+L[j][v]>deg[v]-k for v in R-F[j])
            if not crossing:continue
            if seed[j] in F[i]:stats['seed_skipped']+=1;continue
            assert set(A[j][0])<=R
            T[cc[seed[j]]].append((A[j][0],weight[j],j))
            stats['extra_guard_hits_removed']+=crossing-1
        # 6: assign each surviving, newly tight silent edge to one endpoint
        seen=set()
        for v in R:
            if v not in cc or deg[v]<=k:continue
            for e in S:
                if v not in e or not set(e)<=R:continue
                u,=set(e)-{v}
                if u not in cc or v<u:
                    assert e not in seen
                    seen.add(e)
                    T[cc[v]].append((e,t[e],None))
                else:stats['two_tight_endpoints']+=1
        # 7,8: pay once per bucket, cancel each surviving single deletion
        for members in T.values():
            stats['residual_peels']+=1;stats['coalesced_members']+=len(members)-1
            Y=R-peel(R,E-{members[0][0]},k)
            for v in Y:b[v]+=weight[i]*sum(w for _,w,_ in members)
            for e,w,j in members:
                assert R-peel(R,E-{e},k)==Y
                if j is not None:
                    assert F[j]&R<=Y
                    if F[j]&R==Y:stats['zero_net_member']+=1
                    for v in F[j]&R:
                        b[v]-=weight[i]*w;assert b[v]>=0
                        stats['row_subtractions']+=1
    # 9: every unordered distinct silent pair at a slack-one center
    for v in V:
        if deg[v]!=k+1:continue
        edges=sorted(e for e in S if v in e)
        if len(edges)<2:continue
        Z=pairs(mass(edges,t))
        for w in V-peel(V,E-set(edges[:2]),k):b[w]+=Z
        stats['star_peels']+=1
    # 10: complement of the remaining pair mass, plus excess
    all_mass=mass(D,t)
    out='vertex,d_core,a_single,b_union_correction,all_pair_losses\n'
    for v in sorted(V):
        n=pairs(all_mass)-pairs((all_mass[0]-a[v][0],all_mass[1]-a[v][1]))+b[v]
        stats['above_u64']+=int(n>2**64-1)
        out+=f'{v},{deg[v]},{a[v][0]},{b[v]},{n}\n'
    return sha(out.encode())
def main():
    manifest=ROOT/'mixed/results/atlas_ledgers.csv'
    info=ROOT/'mixed/results/atlas.json'
    graph_file=ROOT/'weights/atlas/atlas.dat.gz'
    ref=json.loads(info.read_text())
    assert sha(graph_file.read_bytes())==ref['source_sha256']
    g=atlas(graph_file)
    checks=vertices=0
    with manifest.open()as f:
        for row in csv.DictReader(f):
            n,edges=g[int(row['atlas_id'])];k=int(row['k'])
            V=peel(range(n),edges,k);E={e for e in edges if set(e)<=V}
            assert len(V)==int(row['rows'])
            name,mode,scale,seed,_=next(m for m in MODELS if m[0]==row['policy'])
            d={v:sum(v in e for e in E)for v in V}
            t={e:(1 if mode=='unit' else max(1,scale//(d[e[0]]+d[e[1]]))if mode=='inverse' else skew_weight(i,seed))for i,e in enumerate(sorted(E))}
            assert query(V,E,k,t)==row['rca_sha256']==row['oracle_sha256']==row['factor_sha256']
            checks+=1;vertices+=len(V)
    assert checks==ref['ledger_files'] and vertices==ref['vertex_triples'] and stats['above_u64']==ref['totals_above_uint64']
    hist=dict(stats)
    E=[(0,1),(0,2),(0,3),(1,2),(2,3)]
    for trial in ref['bitmap_tests']:
        mask=trial['bitmap']
        w=[2**32-1,0,2**32-1,19,7]
        t={e:(w[i] if mask>>i&1 else 0)for i,e in enumerate(E)}
        assert query(set(range(4)),set(E),2,t)==trial['sha256']
    deps=[manifest,info,graph_file,ROOT/'mixed/weighted_rca.cpp',ROOT/'mixed/guarded_primitives.hpp',ROOT/'weights/oracle_weighted.py']
    print(json.dumps(dict(ledgers=checks,rows=vertices,bitmap_cases=len(ref['bitmap_tests']),mismatches=0,regular=hist,input_sha256={str(f):sha(f.read_bytes())for f in deps}),indent=2))
if __name__=='__main__':main()

