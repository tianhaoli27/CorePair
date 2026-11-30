"""Paired empirical prefix and mixed-session benchmarks, plus full byte controls."""
import argparse
import csv
import filecmp
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import resource
import shutil
import subprocess
import time

ROOT = Path(__file__).resolve().parents[1]
CASES = [('amazon5','amazon',5),('astro10','astro',10),('dblp10','dblp',10),
         ('youtube8','youtube',8),('wiki10','wiki',10),('pokec8','pokec',8),('pokec24','pokec',24)]
SEEDS = [17,71,997,12345,101,202,303,404]
FRACTIONS = [1,5,10,25,50,100]
POINT_SEEDS = [71,997,2027,12345]

def sha(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def save(path,rows):
    with path.open('w',newline='') as f:
        writer=csv.DictWriter(f,list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

def trace(path,rows):
    path.write_text(''.join(' '.join(map(str,r))+'\n' for r in rows))
    return path

def build_index(builder,graph,k,index,env):
    index.mkdir(parents=True,exist_ok=True)
    start=time.monotonic_ns()
    process=subprocess.run([builder,graph,str(k),'0','71','indexstar','1'],check=True,
                 env=dict(env,PAIRCORE_FACTORS=str(index)),capture_output=True,text=True)
    return time.monotonic_ns()-start,list(csv.DictReader(io.StringIO(process.stdout)))[0]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['bin','graphs','scratch','out']:
        p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--cpu',type=int,default=min(os.sched_getaffinity(0)))
    p.add_argument('--cases',nargs='+')
    p.add_argument('--trials',type=int,default=3)
    a=p.parse_args()
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
    a.scratch=a.scratch.resolve();a.scratch.mkdir(parents=True,exist_ok=True)
    session=(a.bin/'session').resolve()
    builder=(a.bin/'build_factors').resolve()
    implicit=(a.bin/'implicit').resolve()
    standalone=[(a.bin/name).resolve() for name in ('weighted_rca','weighted_file')]
    os.sched_setaffinity(0,{a.cpu})
    cap=8<<30
    resource.setrlimit(resource.RLIMIT_AS,(cap,cap))
    env=dict(os.environ)
    for key in ('PAIRCORE_NODES','PAIRCORE_FACTORS'):env.pop(key,None)
    cpuinfo=next((line.split(':',1)[1].strip() for line in Path('/proc/cpuinfo').read_text().splitlines()
                  if line.startswith('model name')), platform.machine())
    metadata=dict(cpu=cpuinfo,logical_cpu=a.cpu,as_limit=cap,compiler=subprocess.check_output(['g++','--version'],text=True).splitlines()[0],
                  kernel=platform.release(),flags='-O3 -DNDEBUG -std=c++20',clock='CLOCK_MONOTONIC',
                  rounds=a.trials,rotation=['ABC','BCA','CAB'],session_binary=sha(session),writer_binary=sha(builder),
                  startup='fresh process, operating system page cache retained; each C trial writes and closes a new index',
                  curve='one continuous 16-policy session per plan and repetition; measured prefixes',
                  mixed='unit, four nonuniform policies, four supplied bitmap requests, 1024 certified active-active pairs',
                  sha256={p.name:sha(p) for p in (session,builder,implicit,*standalone)},
                  banks='C reads each supplied bitmap and generates Boolean edge weights within the query clock')
    (out/'environment.json').write_text(json.dumps(metadata,indent=2)+'\n')
    for case,dataset,k in CASES:
        if a.cases and case not in a.cases:continue
        print('Starting',case,flush=True)
        folder=a.scratch/case;folder.mkdir(exist_ok=True)
        graph=(a.graphs/dataset/'graph.u32').resolve()
        manifest=json.loads((ROOT/'factors/results'/f'{case}.manifest.json').read_text())
        if sha(graph)!=manifest['original_graph_sha256']:raise ValueError('wrong graph')
        m=manifest['m']
        # Query predicates and IDs are common input parameters to every plan.
        draws=[]
        for pct,seed in dict.fromkeys([(f,71) for f in FRACTIONS]+[(50,s) for s in POINT_SEEDS]):
            name=f'bank{pct}_{seed}.bits';start=time.monotonic_ns()
            subprocess.run([session,'mask',str(m),str(pct),str(seed),folder/name],check=True,env=env)
            draws.append(dict(case=case,percent=pct,seed=seed,construction_wall_ns=time.monotonic_ns()-start,
                              sha256=sha(folder/name),bytes=(folder/name).stat().st_size))
        save(out/f'{case}_banks.csv',draws)
        with gzip.open(ROOT/'factors/results'/f'{case}.points.csv.gz','rt') as f:
            points=sorted((int(r['sample']),int(r['edge1']),int(r['edge2'])) for r in csv.DictReader(f)
                          if r['trial']=='0' and r['stratum']=='aa_plus')
        if [x[0] for x in points]!=list(range(1024)):raise ValueError('wrong point population')
        trace(folder/'points.txt',[x[1:] for x in points])
        curve=[]
        for j,seed in enumerate(SEEDS):
            curve += [(f'q{2*j+1:02}','inverse',512<<j,seed,'-'),(f'q{2*j+2:02}','skew',0,seed,'-')]
        bitmap=lambda pct,seed:(f'u{pct}_{seed}','bitmap',0,seed,f'bank{pct}_{seed}.bits')
        mixed=[('unit','unit',0,71,'-'),*curve[:4],*(bitmap(50,s) for s in POINT_SEEDS),('points','points',0,0,'points.txt')]
        checks=[('u100','unit',0,71,'-'),('inverse','inverse',2048,71,'-'),('skew','skew',0,71,'-'),
                *[bitmap(50,s) for s in POINT_SEEDS],mixed[-1]]
        plans={j:trace(folder/(j+'.plan'),q) for j,q in [('curve',curve),('mixed',mixed),('check',checks),
                 ('banks',[bitmap(p,71) for p in FRACTIONS])]}
        fixed=folder/'verify_index'
        _,_=build_index(builder,graph,k,fixed,env)
        for name,entry in manifest['files'].items():
            if sha(fixed/(name+'.bin'))!=entry['sha256']:raise ValueError((case,name,'frozen index mismatch'))
        def invoke(mode,source,plan,origin,export=None):
            command=[session,mode,source,str(k),plans[plan],str(origin)]
            if export:command.append(export)
            proc=subprocess.run(command,env=env,check=True,capture_output=True,text=True)
            return list(csv.DictReader(io.StringIO(proc.stdout)))
        frozen={r['id']:r for r in csv.DictReader((ROOT/'weights/results'/f'weighted_rows_{case}.csv').open())
                if r['mode']=='resident'}
        receipts=[]
        for mode in 'ABC':
            dest=folder/('check_'+mode)
            replies=invoke(mode,fixed if mode=='C' else graph,'check',time.monotonic_ns(),dest)
            for rep in replies:
                id=rep['id'];f=dest/(id+'.csv');digest=sha(f)
                old_id='u50' if id=='u50_71' else id
                if old_id in frozen and digest!=frozen[old_id]['sha256']:raise ValueError((case,mode,id,'archive mismatch'))
                reference=folder/'check_A'/(id+'.csv')
                if mode!='A' and not filecmp.cmp(reference,f,shallow=False):raise ValueError((case,mode,id,'bytes differ'))
                receipts.append(dict(case=case,plan=mode,id=id,rows=1024 if id=='points' else manifest['n'],
                                     bytes=f.stat().st_size,sha256=digest,frozen_sha256=frozen.get(old_id,{}).get('sha256',''),
                                     fingerprint=rep['fingerprint'],single=rep['single'],excess=rep['excess'],total=rep['total']))
            if mode!='A':shutil.rmtree(dest)
        # Exercise the same compiled standalone entry points against the session's unit ledger.
        weight_file=folder/'unit.u32'
        block=b'\x01\x00\x00\x00'*(1<<16)
        with weight_file.open('wb') as f:
            blocks,tail=divmod(m,1<<16)
            for _ in range(blocks):f.write(block)
            f.write(block[:4*tail])
        cross=[]
        for exe in standalone:
            output=folder/'standalone.csv'
            cmd=([exe,graph,str(k),weight_file,output] if exe.name=='weighted_rca' else
                 [exe,'resident',fixed,str(k),weight_file,output])
            subprocess.run(cmd,env=env,check=True,capture_output=True)
            if not filecmp.cmp(output,folder/'check_A/u100.csv',shallow=False):
                raise ValueError((case,exe.name,'standalone unit ledger differs'))
            cross.append(dict(case=case,program=exe.name,binary_sha256=sha(exe),rows=manifest['n'],sha256=sha(output)))
            output.unlink()
        weight_file.unlink()
        save(out/f'{case}_standalone.csv',cross)
        shutil.rmtree(folder/'check_A')
        save(out/f'{case}_ledgers.csv',receipts)
        for protocol in ('curve','mixed','banks'):
            raw=[]; builders=[]
            for trial in range(1,a.trials+1):
                modes='C' if protocol=='banks' else ('ABC','BCA','CAB')[(trial-1)%3]
                for pos,mode in enumerate(modes):
                    idx=folder/'timed_index'
                    start=time.monotonic_ns();build_ns=0
                    if mode=='C' and protocol!='banks':
                        build_ns,rec=build_index(builder,graph,k,idx,env)
                        builders.append(dict(case=case,trial=trial,wall_ns=build_ns,**rec))
                    src=(fixed if protocol=='banks' else idx) if mode=='C' else graph
                    replies=invoke(mode,src,protocol,start)
                    wall_ns=time.monotonic_ns()-start
                    if mode=='C' and protocol!='banks':shutil.rmtree(idx)
                    raw.extend(dict(case=case,protocol=protocol,trial=trial,position=pos+1,plan=mode,
                                    build_ns=build_ns,process_ns=wall_ns,**r) for r in replies)
            save(out/f'{case}_{protocol}.csv' if protocol!='banks' else out/f'{case}_bank_timing.csv',raw)
            if builders:save(out/f'{case}_{protocol}_writers.csv',builders)
            print(case,protocol,'done',flush=True)
        # Fresh standalone B includes selecting the seed-71 bank from the canonical edge array.
        # Its original in-process full-pass clock spans input through ledger finalization.
        import random
        fresh=[]
        for trial in range(1,a.trials+1):
            order=FRACTIONS.copy()
            random.Random(20261+trial).shuffle(order)
            for pct in order:
                bank=0 if pct==100 else m*pct//100
                start=time.monotonic_ns()
                proc=subprocess.run([implicit,graph,str(k),str(bank),'71','indexstar','1'],env=env,
                                    check=True,capture_output=True,text=True)
                wall=time.monotonic_ns()-start
                row,=csv.DictReader(io.StringIO(proc.stdout))
                fresh.append(dict(case=case,percent=pct,trial=trial,process_ns=wall,**row))
        save(out/f'{case}_fresh_b.csv',fresh)
        shutil.rmtree(fixed)
if __name__=='__main__':main()
