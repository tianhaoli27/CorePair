#!/usr/bin/env python3
"""Enumerate first-wave loss and every possible one-pin counterfactual on the frozen Atlas."""
import argparse
import csv
import gzip
import hashlib
import io
import itertools
import json
import math
from collections import Counter
from pathlib import Path
from zipfile import ZipFile

ATLAS_GZ_SHA='73fc416df0164923607751cb759f4ae81deb5f6550bf25be59c86de3b747e41d'


def graphs(frozen):
    with ZipFile(frozen) as z:
        member,=(name for name in z.namelist() if name.endswith('/analysis/atlas/input/atlas.dat.gz'))
        b=z.read(member)
    if hashlib.sha256(b).hexdigest()!=ATLAS_GZ_SHA: raise ValueError('Unexpected Atlas data')
    result=[]
    for line in gzip.decompress(b).decode().splitlines():
        x,y=line.split()
        if x=='GRAPH':
            if int(y)!=len(result): raise ValueError('Atlas ordering')
            result.append([])
        elif x=='NODES': result[-1]=[0]*int(y)
        else:
            u,v=int(x),int(y);result[-1][u]|=1<<v;result[-1][v]|=1<<u
    return result


def survivors(adj, live, k, pin=0):
    first=0; started=False
    while True:
        gone=0
        for v,a in enumerate(adj):
            if (1<<v)&live&~pin and (a&live).bit_count()<k: gone|=1<<v
        if not gone: return live,first
        if not started: first=gone;started=True
        live ^= gone


def scaffold_survivors(adj, v, k):
    # Original vertices 0,...,n-1; one pin linked to k+2 of the k+3 new support vertices.
    n=len(adj); s=k+3; support=((1<<s)-1)<<n; augmented=adj.copy()
    augmented[v]|=((1<<(k+2))-1)<<n
    augmented.extend((support ^ (1<<(n+i))) | (1<<v if i<k+2 else 0) for i in range(s))
    live,_=survivors(augmented,(1<<(n+s))-1,k)
    if live&support!=support:raise ValueError('Synthetic scaffold vertex was lost')
    return live&((1<<n)-1)


def run(frozen,out):
    all_graphs=graphs(frozen); rows=[]; totals=Counter(); fields=('nonempty','vertices','pairs','all_exits','immediate_all',
        'hidden_exits','immediate_hidden','pin_pair_replays','saved_all','saved_all_on_pins','saved_propagated',
        'saved_hidden','saved_hidden_on_pins','saved_propagated_hidden','bystander_immediate_rescues','explicit_scaffold_replays')
    for graph,adj in enumerate(all_graphs):
        n=len(adj)
        for k in range(1,max(1,n-1)+1):
            core,_=survivors(adj,(1<<n)-1,k); vs=[v for v in range(n) if core&(1<<v)]
            es=[(u,v) for u,v in itertools.combinations(vs,2) if adj[u]&(1<<v)]; m=len(es)
            c=Counter({f:0 for f in fields}); c.update(nonempty=int(bool(core)),vertices=len(vs),pairs=math.comb(m,2))
            immediate_counter=Counter(); seen_single=0
            for u,v in es:
                after=adj.copy();after[u]^=1<<v;after[v]^=1<<u
                live,_=survivors(after,core,k); seen_single|=core&~live
            immune=core&~seen_single
            for (u,v),(x,y) in itertools.combinations(es,2):
                broken=adj.copy();broken[u]^=1<<v;broken[v]^=1<<u;broken[x]^=1<<y;broken[y]^=1<<x
                live,first=survivors(broken,core,k); lost=core&~live; hidden=lost&immune
                c.update(all_exits=lost.bit_count(),immediate_all=first.bit_count(),hidden_exits=hidden.bit_count(),immediate_hidden=(first&immune).bit_count())
                for pin in vs:
                    bit=1<<pin; immediate_counter[pin]+=bool(first&bit)
                    kept,_=survivors(broken,core,k,bit); rescued=kept&lost; rescued_hidden=rescued&immune
                    if live&~kept or not kept&bit: raise ValueError('Pin monotonicity')
                    direct_pinned=(bit&first).bit_count(); h_direct_pinned=(bit&first&immune).bit_count()
                    later=(rescued&~first).bit_count(); hlater=(rescued_hidden&~first).bit_count()
                    if rescued.bit_count()-direct_pinned!=later or rescued_hidden.bit_count()-h_direct_pinned!=hlater:
                        raise ValueError('Pin/round attribution mismatch')
                    c.update(pin_pair_replays=1,saved_all=rescued.bit_count(),saved_all_on_pins=(bit&rescued).bit_count(),saved_propagated=later,
                             saved_hidden=rescued_hidden.bit_count(),saved_hidden_on_pins=(bit&rescued_hidden).bit_count(),saved_propagated_hidden=hlater,
                             bystander_immediate_rescues=(rescued&first&~bit).bit_count())
                    if n<=5:
                        if scaffold_survivors(broken,pin,k)!=kept: raise ValueError('Augmented graph differs from direct pinning')
                        c['explicit_scaffold_replays']+=1
            for v in vs:
                d=(adj[v]&core).bit_count()
                formula=math.comb(m,2)-math.comb(m-d,2) if d==k else (math.comb(d,2) if d==k+1 else 0)
                if formula!=immediate_counter[v]: raise ValueError('Per-vertex first-wave formula')
            totals.update(c); rows.append({'graph':graph,'k':k,**{f:c[f] for f in fields}})
    if totals['pairs']!=157886 or totals['hidden_exits']!=43167 or totals['immediate_hidden']!=15682 or totals['bystander_immediate_rescues']:
        raise ValueError('Atlas release or mechanism mismatch')
    buf=io.StringIO(newline='');writer=csv.DictWriter(buf,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
    raw=buf.getvalue().encode('ascii');out.mkdir(parents=True,exist_ok=True)
    with (out/'atlas_round_checks.csv.gz').open('wb') as file, gzip.GzipFile(fileobj=file,filename='',mode='wb',mtime=0) as gz:gz.write(raw)
    summary={'atlas_sha256':ATLAS_GZ_SHA,'graphs':len(all_graphs),'graph_thresholds':len(rows),'all_threshold_rows_csv_sha256':hashlib.sha256(raw).hexdigest(),
             'scope':'All core edge pairs, all single-vertex pins on every nonempty graph threshold; additionally direct support-clique simulation on all graphs through 5 vertices.',**dict(totals)}
    (out/'atlas_round_checks.json').write_text(json.dumps(summary,indent=2)+'\n'); print(json.dumps(summary,indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('frozen',type=Path);p.add_argument('output',type=Path);args=p.parse_args();run(args.frozen,args.output)
