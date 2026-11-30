#!/usr/bin/env python3
"""Verify every measured deep-interior size using independent frozen fixed-k peeling."""
import argparse,fcntl,json,subprocess
from pathlib import Path
from run_spectrum import SPECS,graph_path,read,store
from guard import measure

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for x in ['work','raw','small-graphs','large-graphs','lock']:
        ap.add_argument('--'+x,type=Path,required=True)
    ap.add_argument('--cpu',type=int,default=4)
    a=ap.parse_args();src=Path(__file__).resolve().parent/'check_deep.cpp'
    subprocess.run(['g++','-O3','-DNDEBUG','-std=c++17','-I',a.work,src,'-o',a.work/'check_deep'],check=True)
    for name,(n,_,ks) in SPECS.items():
        marker=a.raw/(name+'.deepcheck.json')
        if marker.exists():continue
        out=a.raw/(name+'.deepcheck.csv')
        with a.lock.open('a') as lock:
            if name in ('orkut','livejournal','pokec'):fcntl.flock(lock,fcntl.LOCK_EX)
            p=measure([a.work/'check_deep',graph_path(a,name),str(n),*[str(k+2) for k in ks]],
                out,a.raw/(name+'.deepcheck.stderr'),a.cpu,120)
        hist=read(a.raw/(name+'.cores.csv'))
        assert p['exit_code']==0,(name,p)
        for r in read(out):
            t=int(r['k'])
            expected=(0,0) if t>=len(hist) else (int(hist[t]['core_vertices']),int(hist[t]['core_edges']))
            assert tuple(int(r[x]) for x in ('core_vertices','core_edges'))==expected
        p.update(verification='Unchanged frozen induced_core(full,k+2) matches bucket decomposition',
                 checked_thresholds=[k+2 for k in ks])
        store(marker,p)
if __name__=='__main__':main()
