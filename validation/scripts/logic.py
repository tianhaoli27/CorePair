"""Exhaustive raw deletion subsets for finite systems with several recursive prerequisites."""
from collections import Counter
from itertools import combinations,product
import json,random
rng=random.Random(7117)
counts=Counter()
def check(obligations,rows,atoms):
    def witness(w,removed,live):
        b,p=w
        return b&removed==0 and p&live==p
    def step(removed,live):
        result=live
        for owner,tau,body in obligations:
            if sum(witness(w,removed,live) for w in body)<tau:
                result &= ~(1<<owner)
        return result
    def fixed(removed,upper):
        while True:
            after=step(removed,upper)
            if after==upper:return upper
            upper=after
    full=(1<<rows)-1; universe=range(1<<atoms)
    answers={s:fixed(s,full) for s in universe}
    base=answers[0]
    if "antichain_test" in globals():antichain_test(obligations,rows,atoms,answers)
    active={i for i in range(atoms) if answers[1<<i]!=base}
    counts['systems']+=1;counts['all_deletion_subsets']+=len(answers)
    counts['multi_recursive_live_witness_ids']+=sum(1 for r,t,body in obligations for w in body if w[1].bit_count()>1 and base&(1<<r) and witness(w,0,base))
    def scar(i):
        live=answers[1<<i]
        return frozenset((c,j) for c,(r,t,body) in enumerate(obligations) for j,(b,p) in enumerate(body)
                         if live&(1<<r) and p&live==p and b&(1<<i))
    for i,j in combinations(range(atoms),2):
        e,f=1<<i,1<<j;both=e|f
        left,right=answers[e],answers[f];upper=left&right
        start=upper
        for c,(r,t,body) in enumerate(obligations):
            if not upper&(1<<r):continue
            common=sum(witness(w,e,left) and witness(w,f,right) for w in body)
            direct=sum(witness(w,both,upper) for w in body)
            assert common==direct
            if common<t:start&=~(1<<r)
            counts['surviving_clause_meets']+=1
        assert fixed(both,start)==answers[both]
        assert (start==upper)==(answers[both]==upper)
        counts['pair_certificates']+=1
        if left==right and scar(i)==scar(j):
            counts['equal_signatures']+=1
            counts['active_equal_signatures']+=i in active
            for other in universe:
                if other&both:continue
                assert answers[e|other]==answers[f|other]
                counts['conditional_substitutions']+=1
            assert answers[both]==left
        elif left==right and any(answers[e|t]!=answers[f|t] for t in universe if not t&both):
            counts['equal_exit_but_distinguished']+=1
    quiet=set(range(atoms))-active
    for r,t,body in obligations:
        if not base&(1<<r):continue
        live=[w for w in body if witness(w,0,base)]
        width=max((w[0].bit_count() for w in live),default=0)
        def cert(ws):
            mask=0
            for b,_ in ws[:t]:mask|=b
            return {e for e in range(atoms) if mask&(1<<e)}
        root=cert(live)
        candidates=set()
        for e in root&quiet:
            rest=[w for w in live if not w[0]&(1<<e)]
            for f in cert(rest)&quiet-{e}:candidates.add(tuple(sorted((e,f))))
        actual={(e,f) for e,f in combinations(sorted(quiet),2) if sum(not w[0]&((1<<e)|(1<<f)) for w in live)<t}
        assert actual<=candidates and len(candidates)<=(t*width)**2
        counts['quiet_clause_bounds']+=1;counts['true_quiet_pair_clause_seeds']+=len(actual)
        for e in active:
            residual=answers[1<<e]
            if not residual&(1<<r):continue
            enabled=[w for w in body if witness(w,1<<e,residual)]
            if len(enabled)==len(live):continue
            tested=cert(enabled)&quiet
            actual={f for f in quiet if sum(not w[0]&(1<<f) for w in enabled)<t}
            assert actual<=tested and len(tested)<=t*width
            counts['mixed_clause_bounds']+=1;counts['true_mixed_pair_clause_seeds']+=len(actual)
for b in product(range(4),repeat=2):
    for p in product(range(2),repeat=2):
        for t in [1,2]:check([(0,t,list(zip(b,p)))],1,2)
for _ in range(4000):
    n=rng.randint(2,5);m=rng.randint(3,6);obligations=[]
    for r in range(n):
        for _ in range(rng.randint(0,2)):
            count=rng.randint(1,5)
            def mask(size,maximum):
                return sum(1<<v for v in rng.sample(range(size),rng.randint(0,min(size,maximum))))
            ws=[(mask(m,3),mask(n,3)) for _ in range(count)]
            obligations.append((r,rng.randint(1,min(3,count)),ws))
    check(obligations,n,m)
for truth in range(256):
    val=lambda s:bool(truth&(1<<s))
    if any(val(x) and not val(y) for x in range(8) for y in range(8) if x&y==x):continue
    meet=all(val(x&y)==(val(x) and val(y)) for x in range(8) for y in range(8))
    conjunctive=truth==0 or any(all(val(s)==(s&b==b) for s in range(8)) for b in range(8))
    assert meet==conjunctive
    counts['monotone_arity3_truth_tables']+=1;counts['meet_preserving_truth_tables']+=meet
print(json.dumps({'seed':7117,**counts,'mismatches':0},sort_keys=True))
