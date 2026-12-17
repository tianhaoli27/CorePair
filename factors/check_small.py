#!/usr/bin/env python3
"""Exhaustively compare decoded sets with synchronous peeling on generated small graphs."""
import argparse, csv, itertools, json, os, random, struct, subprocess, tempfile
from pathlib import Path


def survivors(vertices, edges, k):
    keep=set(vertices)
    while True:
        deg=dict.fromkeys(keep,0)
        for a,b in edges:
            if a in keep and b in keep:deg[a]+=1;deg[b]+=1
        nxt={v for v,d in deg.items() if d>=k}
        if nxt==keep:return keep
        keep=nxt


def fixtures():
    for n in range(2,5):
        es=list(itertools.combinations(range(n),2))
        for mask in range(1<<len(es)):
            yield n,mask,tuple(e for i,e in enumerate(es) if mask>>i&1)
    rng=random.Random(77951)
    for n in range(5,11):
        es=list(itertools.combinations(range(n),2))
        for p in [.18,.35,.55,.75,.92,1.0]:
            mask=sum(1<<i for i in range(len(es)) if rng.random()<p)
            yield n,mask,tuple(e for i,e in enumerate(es) if mask>>i&1)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--solver',type=Path,required=True);p.add_argument('--point',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True);p.add_argument('--cpu',type=int,default=1)
    args=p.parse_args();solver=args.solver.resolve();point=args.point.resolve()
    args.out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as td,(args.out/'small_points.csv').open('w',newline='') as log:
        tmp=Path(td);g=tmp/'graph.u32';ix=tmp/'index';env=dict(os.environ,PAIRCORE_FACTORS=str(ix))
        def bind(): os.sched_setaffinity(0,{args.cpu})
        writer=csv.writer(log);writer.writerow(('n','mask','k','core_n','core_m','pairs','different_sets'))
        ngraphs=0;cores=pairs=0
        for n,mask,edges in fixtures():
            ngraphs+=1;g.write_bytes(b''.join(struct.pack('<II',*e) for e in edges))
            for k in range(1,min(4,n-1)+1):
                vertices=survivors(range(n),edges,k);core=[e for e in edges if set(e)<=vertices];m=len(core)
                subprocess.run([solver,g,str(k),'0','71','indexstar','1'],env=env,preexec_fn=bind,
                               check=True,capture_output=True)
                lines=subprocess.check_output([point,'enumerate',ix],preexec_fn=bind,text=True).splitlines()
                if len(lines)!=m*(m-1)//2:raise RuntimeError("Unexpected number of pairs")
                for (i,j),line in zip(itertools.combinations(range(m),2),lines):
                    a,b,*decoded=map(int,line.split(','))
                    surviving=survivors(vertices,[e for ei,e in enumerate(core) if ei not in (i,j)],k)
                    if (a,b)!=(i,j) or decoded!=sorted(vertices-surviving):
                        raise RuntimeError(f"Independent mismatch for n={n},mask={mask},k={k},i={i},j={j}")
                writer.writerow((n,mask,k,len(vertices),m,len(lines),0));cores+=1;pairs+=len(lines)
        bad=subprocess.run([solver,g,'2','1','71','indexstar','1'],env=env,capture_output=True,text=True)
        assert bad.returncode==2 and 'full canonical' in bad.stderr
        (args.out/'small_points.json').write_text(json.dumps(dict(generated_graphs=ngraphs,graph_k_cells=cores,
            complete_set_comparisons=pairs,mismatches=0,partial_export_exit=bad.returncode,seed=77951),indent=2)+'\n')
    print(ngraphs,cores,pairs)

if __name__=='__main__':main()
