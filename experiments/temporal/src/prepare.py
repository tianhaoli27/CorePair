#!/usr/bin/env python3
"""Freeze a daily snapshot, choose a bank without next-day information; next day is evaluation only."""
import argparse, collections, gzip, json, random, csv, hashlib, pathlib, struct, zipfile, io
P=pathlib.Path
ROOT=P(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument("--data",type=P,default=ROOT/"data")
parser.add_argument("--work",type=P,default=ROOT/"work")
parser.add_argument("--adaptive",action="store_true",help="Exploratory thresholds based solely on training-snapshot degeneracy")
parser.add_argument("--dataset",choices=["school","workplace"],default="school")
a=parser.parse_args()
a.work.mkdir(exist_ok=True,parents=True)
def core(n,edges,k):
    adj=[set() for _ in range(n)]
    for u,v in edges: adj[u].add(v);adj[v].add(u)
    deg=list(map(len,adj));live=[True]*n
    q=[i for i,d in enumerate(deg) if d<k]
    for u in q:live[u]=False
    for u in q:
        for v in adj[u]:
            if live[v]:
                deg[v]-=1
                if deg[v]<k:live[v]=False;q.append(v)
    return live,deg
def dump_u32(path,arr):
    path.write_bytes(struct.pack("<"+"I"*len(arr),*arr))
cases=[]; skipped=[]
sources=[("HS","HighSchool2013_proximity_net.csv.gz"),("PS","primaryschool.csv.gz")] if a.dataset=="school" else [("WP","workplace_InVS_tij.dat.zip")]
for label,fname in sources:
    day_counts=collections.defaultdict(collections.Counter)
    if fname.endswith(".zip"):
        with zipfile.ZipFile(a.data/fname) as z:
            records=z.read("tij_InVS.dat").decode().splitlines()
    else:
        with gzip.open(a.data/fname,'rt') as z:records=list(z)
    for line in records:
        t,u,v,*_=line.split(); u,v=sorted([int(u),int(v)])
        if u!=v: day_counts[int(t)//86400][(u,v)]+=1
    days=sorted(day_counts)
    for i,(d,nd) in enumerate(zip(days,days[1:]),1):
        if nd!=d+1:
            skipped.append({"dataset":label,"day":d,"next_day":nd,"reason":"nonconsecutive observed days"});continue
        counts=day_counts[d]
        ids=sorted({v for e in counts for v in e}); idx={v:i for i,v in enumerate(ids)}
        orig_edges=sorted(counts);edges=[tuple(idx[v] for v in e) for e in orig_edges];n=len(ids)
        dpath=a.work/f"{label}{i}";dpath.mkdir(exist_ok=True)
        dump_u32(dpath/"graph.u32",[x for uv in edges for x in uv])
        with (dpath/"graph.txt").open("w") as f:
            for u,v in edges:f.write(f"{u} {v}\n")
        if a.adaptive:
            # Sensitivity analysis designed after the main pilot: no use of next-day data to choose k.
            maxk=0
            for probe in range(1,n):
                if not any(core(n,edges,probe)[0]):break
                maxk=probe
            thresholds=sorted({max(2,(maxk*q+99)//100) for q in (50,75,90)})
        else:
            thresholds=(3,5,8)
        for k in thresholds:
            live,deg=core(n,edges,k)
            elig=[e for e,(u,v) in enumerate(edges) if live[u] and live[v]]
            if len(elig)<2:
                skipped.append({"dataset":label,"day":d,"next_day":nd,"k":k,"reason":"fewer than two eligible edges"});continue
            # Reproducible hash-based tie ranks and seeded random control, independent of all test data.
            tie={e:hashlib.sha256(f"7117:{label}:{i}:{k}:{e}".encode()).digest() for e in elig}
            m=min(512,len(elig));bank=sorted(elig,key=lambda e:(counts[orig_edges[e]],tie[e]))[:m]
            random_bank=random.Random(7117+i*100+k).sample(elig,m)
            # Only after choosing the bank: observed next-day non-recurrence.
            absent={e for e in elig if orig_edges[e] not in day_counts[nd]}
            path=dpath/f"k{k}";path.mkdir(exist_ok=True)
            ws=[0]*len(edges);hs=[0]*len(edges)
            for e in bank:ws[e]=1;hs[e]=int(e in absent)
            dump_u32(path/"train.u32",ws);dump_u32(path/"held.u32",hs)
            with (path/"case.txt").open("w") as f:
                f.write(f"{n} {len(edges)} {k} {m}\n")
                for u,v in edges:f.write(f"{u} {v}\n")
                for e in sorted(bank):f.write(f"{e} {int(e in absent)}\n")
            cases.append(dict(case=f"{label}{i}_k{k}",dataset=label,cohort="exploratory" if a.adaptive else "fixed",day=d,next_day=nd,n=n,edges=len(edges),core_n=sum(live),core_edges=len(elig),bank=m,held=sum(hs),random_held=len(set(random_bank)&absent),all_nonrecurring=len(absent),contact_records=sum(counts.values()),source_sha256=hashlib.sha256((a.data/fname).read_bytes()).hexdigest()))
with (a.work/"cases.csv").open("w") as f:
    wr=csv.DictWriter(f,fieldnames=list(cases[0]));wr.writeheader();wr.writerows(cases)
(a.work/"skipped.json").write_text(json.dumps(skipped,indent=2))
print(json.dumps(cases,indent=1))
