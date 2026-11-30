#!/usr/bin/env python3
"""Full-bank paired implicit/deep-shell measurements at maximum coreness."""
import argparse
from collections import defaultdict
import csv
import fcntl
import io
import json
import os
from pathlib import Path
import statistics
import subprocess
import zipfile

from guard import measure
from run_spectrum import graph_path, read, store, digest, node_audit

CAPS={'livejournal':3*2**30,'orkut':6*2**30}
MAX={'livejournal':360,'orkut':253}
COMPARE=('core_e','core_v','bank','total_pairs','base','extra','total','synergy_pairs',
         'witness_hits','corrected_group_pairs','both_silent_synergy_pairs','joint_replays',
         'silent_star_count','a0_bpos_vertices','a0_bpos_mass','global_all_edges_total','answer_fingerprint')

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for x in ['work','raw','frozen','large-graphs','lock']:ap.add_argument('--'+x,type=Path,required=True)
    ap.add_argument('--cpu',type=int,default=4)
    a=ap.parse_args();a.work.mkdir(exist_ok=True,parents=True);dest=a.raw/'max_shell';dest.mkdir(exist_ok=True)
    with zipfile.ZipFile(a.frozen) as z:
        member=next(n for n in z.namelist() if n.endswith('/code/shell_control/paircore_deep_shell.cpp'))
        (a.work/'max_shell.cpp').write_bytes(z.read(member))
    subprocess.run(['g++','-O3','-DNDEBUG','-std=c++17',a.work/'max_shell.cpp','-o',a.work/'max_shell'],check=True)
    results=[]
    for name,k in MAX.items():
        original,=read(a.raw/f'{name}_k{k}_nodes.csv')
        for rep in range(1,4):
            pair=['implicit','shell'] if rep%2 else ['shell','implicit']
            with a.lock.open('a') as lock:
                fcntl.flock(lock,fcntl.LOCK_EX)
                for mode in pair:
                    stem=f'{name}_k{k}_{mode}_{rep}';marker=dest/(stem+'.json')
                    if marker.exists():p=json.loads(marker.read_text())
                    else:
                        exe=a.work/('frozen' if mode=='implicit' else 'max_shell')
                        p=measure([exe,a.large_graphs/name/'graph.u32',str(k),'0','2026','indexstar','1'],
                                  dest/(stem+'.csv'),dest/(stem+'.stderr'),a.cpu,100,cap_ceiling=CAPS[name])
                        p.update(graph=name,k=k,layout=mode,round=rep,stdout=stem+'.csv')
                        store(marker,p)
                    if p['exit_code']==0:
                        r,=read(dest/p['stdout'])
                        assert all(r[x]==original[x] for x in COMPARE),(name,k,mode)
                        if mode=='shell':assert int(r['inert_edges'])==0
                    results.append(p)
            print(name,rep,[(p['layout'],p['exit_code'],p['wall_s']) for p in results[-2:]],flush=True)
    # Export the complete node answers independently of the twelve timing launches.
    for name,k in MAX.items():
        stem=f'{name}_k{k}_shell_nodes'; marker=dest/(stem+'.json')
        if marker.exists(): continue
        node=a.work/(stem+'.csv'); stdout=dest/(stem+'.csv')
        with a.lock.open('a') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            p=measure([a.work/'max_shell',a.large_graphs/name/'graph.u32',str(k),'0','2026','indexstar','1'],
                      stdout,dest/(stem+'.stderr'),a.cpu,100,{'PAIRCORE_NODES':str(node)},
                      cap_ceiling=CAPS[name])
        p.update(graph=name,k=k,layout='shell',phase='nodes',stdout=stdout.name)
        if p['exit_code']==0:
            row,=read(stdout);p['audit']=node_audit(node,row)
            ref=json.loads((a.raw/f'{name}_k{k}_nodes.json').read_text())
            assert p['audit']==ref['audit']
            # The matching full table ships under the implicit-run filename.
            node.unlink()
        store(marker,p)
    store(dest/'protocol.json',{'cpu':a.cpu,'flags':['-O3','-DNDEBUG','-std=c++17'],
          'shell_cpp_sha256':digest(a.work/'max_shell.cpp'),'paired_rounds':3,
          'frozen_control_zipped_member':member,'caps_bytes':CAPS,
          'layouts_pair_order':'I,S; S,I; I,S','completed':sum(r['exit_code']==0 for r in results)})

if __name__=='__main__':main()
