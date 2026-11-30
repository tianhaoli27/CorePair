#!/usr/bin/env python3
"""Full-bank threshold spectrum. The timed engine is compiled from the frozen ZIP."""
import argparse
import csv
from contextlib import nullcontext
import fcntl
import gzip
import hashlib
import io
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
import zipfile

from guard import measure

SPECS={
    'amazon': (334863, '1e19010993a57505c49e898ce6d9a58fae3b9cfa8b500daa3d23871b193c8468', [2,3,4,5,6]),
    'dblp': (317080, 'd25ed6a024aedc4010e9e55c4bae1bf34073de38911f17dc7da6395ab4876523', [10,40,80,112,113]),
    'pokec': (1632803, 'a12e173e859da5dfa726a6bbccefee5a9ccc0ab155e71134cfd2e3f574aa272a', [8,24,35,44,47]),
    'livejournal': (3997962, '343cd8cc0602a7e629fe338f75b023d8797d36c14b013dcdcba35c8ddb4ab55a', [8,90,180,270,360]),
    'orkut': (3072441, '14985e31134f21cfe5d646d3c111bedcfba2d4a7376756d1db54bd8bd8f46d04', [8,64,128,192,253])
}

def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def store(path,data):
    tmp=path.with_suffix(path.suffix+'.tmp')
    tmp.write_text(json.dumps(data,indent=2)+'\n')
    tmp.replace(path)

def read(path):
    with path.open() as f:return list(csv.DictReader(f))

def build(args):
    args.work.mkdir(exist_ok=True,parents=True);args.raw.mkdir(exist_ok=True,parents=True)
    with zipfile.ZipFile(args.frozen) as z:
        for fn in ['paircore_implicit.cpp','corepair_common.hpp']:
            member=next(n for n in z.namelist() if n.endswith('/code/implicit/'+fn))
            (args.work/fn).write_bytes(z.read(member))
    opts=['g++','-O3','-DNDEBUG','-std=c++17']
    subprocess.run([*opts,args.work/'paircore_implicit.cpp','-o',args.work/'frozen'],check=True)
    subprocess.run([*opts,Path(__file__).resolve().parent/'core_spectrum.cpp','-o',args.work/'core_spectrum'],check=True)
    return {'frozen_zip_sha256':digest(args.frozen),'frozen_cpp_sha256':digest(args.work/'paircore_implicit.cpp'),
            'common_hpp_sha256':digest(args.work/'corepair_common.hpp'),'compile_flags':opts,
            'compiler':subprocess.check_output(['g++','--version'],text=True).splitlines()[0]}

def node_audit(path,row):
    B=int(row['bank']);k=int(row['k']);pairs=math.comb(B,2);sha=hashlib.sha256()
    n=degrees=single=sum_b=sum_N=hidden=hidden_mass=direct=0
    prev=-1
    if hasattr(path,'read'):
        source=nullcontext(path)
    else:
        source=gzip.open(path,'rb') if path.suffix=='.gz' else path.open('rb')
    with source as f:
        head=next(f);sha.update(head)
        assert head==b'vertex,d_core,a_single,b_union_correction,all_pair_losses\n'
        for line in f:
            sha.update(line);v,d,a,b,N=map(int,line.split(b','))
            assert v>prev and d>=k and pairs>=N>=b>=0 and B>=a>=0
            assert N==pairs-math.comb(B-a,2)+b
            prev=v;n+=1;degrees+=d;single+=a;sum_b+=b;sum_N+=N
            if not a:
                inc=math.comb(k+1,2) if d==k+1 else 0
                assert d>k and b>=inc
                direct+=inc
                hidden+=(b>0);hidden_mass+=b
    assert (n,degrees,single,sum_b,sum_N,hidden,hidden_mass)==(int(row['core_v']),2*B,int(row['single_loss']),
          int(row['extra']),int(row['total']),int(row['a0_bpos_vertices']),int(row['a0_bpos_mass']))
    return dict(node_rows=n,node_csv_sha256=sha.hexdigest(),hidden_vertices=hidden,hidden_mass=hidden_mass,
                direct_hidden=direct,propagated_hidden=hidden_mass-direct)

def integer_signature(row):
    return {key:val for key,val in row.items() if not key.endswith('_s') and key not in ('maxrss_kib','mode')}

def graph_path(args,name):
    return (args.small_graphs if name in ('amazon','dblp') else args.large_graphs)/name/'graph.u32'

def single(args,name,k,phase):
    stem=f'{name}_k{k}_{phase}'
    marker=args.raw/(stem+'.json')
    if marker.exists():return json.loads(marker.read_text())
    command=[args.work/'frozen',graph_path(args,name),str(k),'0','2026','indexstar','1']
    stdout=args.raw/(stem+'.csv');stderr=args.raw/(stem+'.stderr')
    receipt=dict(graph=name,k=k,phase=phase,stdout=stdout.name,stderr=stderr.name)
    node=args.work/(stem+'.nodes.csv')
    aux={'PAIRCORE_NODES':str(node)} if phase=='nodes' else {}
    with args.lock.open('a') as lock:
        if name in ('livejournal','orkut','pokec'):fcntl.flock(lock,fcntl.LOCK_EX)
        run=measure(command,stdout,stderr,args.cpu,args.timeout,aux)
    receipt['process']=run
    if run['exit_code']==0:
        row,=read(stdout)
        assert int(row['k'])==k and int(row['core_e'])==int(row['bank'])
        if phase=='nodes':
            receipt['audit']=node_audit(node,row)
            out=args.raw/f'{name}_k{k}.nodes.csv.gz'
            with node.open('rb') as f, out.open('wb') as underlying, gzip.GzipFile(
                    mode='wb',filename='',mtime=0,compresslevel=6,fileobj=underlying) as gz:
                shutil.copyfileobj(f,gz,2**20)
            receipt['ledger']=out.name
        else:
            ref,=read(args.raw/f'{name}_k{k}_nodes.csv')
            assert integer_signature(ref)==integer_signature(row)
    node.unlink(missing_ok=True)
    store(marker,receipt)
    print(name,k,phase,run['exit_code'],round(run['wall_s'],3),run.get('guard'),flush=True)
    return receipt

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for x in ['frozen','small-graphs','large-graphs','work','raw','lock']:ap.add_argument('--'+x,type=Path,required=True)
    ap.add_argument('--cpu',type=int,default=4);ap.add_argument('--timeout',type=float,default=100)
    ap.add_argument('--rounds',type=int,default=3)
    a=ap.parse_args();a.lock.parent.mkdir(parents=True,exist_ok=True)
    design=build(a);design.update(cpu=a.cpu,timeout_per_process_s=a.timeout,
                      timed_rounds=a.rounds,graphs={})
    for name,(n,expected,ks) in SPECS.items():
        graph=graph_path(a,name)
        assert digest(graph)==expected,name
        histogram=a.raw/(name+'.cores.csv');meta=a.raw/(name+'.cores.json')
        if not meta.exists():
            with a.lock.open('a') as lock:
                if name in ('livejournal','orkut'):fcntl.flock(lock,fcntl.LOCK_EX)
                p=measure([a.work/'core_spectrum',graph,str(n)],histogram,
                          a.raw/(name+'.cores.stderr'),a.cpu,240)
            store(meta,p);assert p['exit_code']==0,p
        levels=read(histogram)
        assert len(levels)>max(ks) and (int(levels[0]['core_vertices']),int(levels[0]['core_edges']))==(n,graph.stat().st_size//8)
        design['graphs'][name]=dict(n=n,raw_edges=graph.stat().st_size//8,normalized_sha256=expected,
                                    maximum_coreness=len(levels)-1,thresholds=ks)
    store(a.raw/'design.json',design)
    # Probe exact maximum and intermediate strata early to reveal hard regimes.
    points=[(name,spec[2][level]) for level in [4,1,0,2,3] for name,spec in SPECS.items()]
    completed=[]
    for name,k in points:
        obs=single(a,name,k,'nodes')
        if obs['process']['exit_code']==0:completed.append((name,k))
    for rep in range(1,a.rounds+1):
        # Alternating forward/reverse order rotates temporal position of configurations.
        order=completed if rep%2 else list(reversed(completed))
        for name,k in order:
            single(a,name,k,f't{rep}')
if __name__=='__main__':main()
