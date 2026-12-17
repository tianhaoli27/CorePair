#!/usr/bin/env python3
"""Point and bank campaigns, with mandatory untimed differential gates."""
from pathlib import Path as P
import subprocess as sp, fcntl, json, csv, io, hashlib, time, os, tempfile, sys, gzip
import contextlib
D=P('results')
D.mkdir(exist_ok=True)
SEED=7117
NPOINT=2048
REPS=3
@contextlib.contextmanager
def lock():
    with open('../common/bench.lock','a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        yield
def sha(p):
    with open(p,'rb') as stream:
        h=hashlib.sha256()
        for chunk in iter(lambda:stream.read(1<<20),b''):h.update(chunk)
        return h.hexdigest()
def save(p,record):
    with p.open('a') as stream:stream.write(json.dumps(record,sort_keys=True)+'\n')
def run(args,n=1,env=None,timeout=180):
    cmd=['taskset','-c',('0' if n==1 else '0-'+str(n-1))]+list(map(str,args))
    extra=dict(OMP_DYNAMIC='false',OMP_PROC_BIND='false',OMP_WAIT_POLICY='active',OMP_NUM_THREADS=str(n),**(env or {}))
    t=time.perf_counter_ns()
    r=sp.run(cmd,env={**os.environ,**extra},capture_output=True,timeout=timeout)
    dt=time.perf_counter_ns()-t
    if r.returncode:
        raise RuntimeError([*cmd,r.returncode,r.stdout[-512:],r.stderr[-1024:]])
    return r.stdout.decode().strip().splitlines(),dt
@contextlib.contextmanager
def memdir():
    arrays='nodes degrees edges single_off single_v extra_keys extra_off extra_v star_center star_member_off star_member star_loss_off star_loss'.split()
    with tempfile.TemporaryDirectory(dir='tmp') as temp:
        fds=[]
        try:
            for array in arrays:
                fd=os.memfd_create(array)
                fds.append(fd)
                (P(temp)/(array+'.bin')).symlink_to('/proc/%d/fd/%d'%(os.getpid(),fd))
            yield P(temp)
        finally:
            for fd in fds:os.close(fd)
def graph(name):
    return os.environ['GRAPH'] if name=='pokec' else '../data/%s.u32'%name
def points(name,k):
    g=graph(name)
    file=D/(name+'.points.jsonl')
    trace=D/(name+'.trace')
    assert not file.exists(), file
    with memdir() as td, lock():
        graph_sha=sha(g)
        if name=='pokec':assert graph_sha==os.environ['GRAPH_SHA256']
        def build():
            log,dt=run(['build/build_factors',g,k,0,SEED,'indexstar',1],env={'PAIRCORE_FACTORS':str(td)})
            result,=list(csv.DictReader(log))
            fingerprints={f.name:sha(f) for f in td.iterdir()}
            assert len(fingerprints)==14
            return fingerprints,result,dt
        fp,_,_=build()
        logs,_=run(['build/bench','trace',g,k,td,trace,NPOINT,SEED])
        gate=json.loads(logs[0])
        assert gate['queries']==NPOINT and not gate['errors']
        print(name,'gate',gate,flush=True)
        save(file,dict(dataset=name,k=k,graph_sha=graph_sha,seed=SEED,trace_sha=sha(trace),arrays=fp,gate=gate))
        for rep in range(REPS):
            check,metadata,elapsed=build()
            assert fp==check
            save(file,dict(rep=rep,operation='build',wall_ns=elapsed,stages=metadata,arrays_identical=True))
            order=None
            for route in (['planC','callback'] if rep%2==0 else ['callback','planC']):
                data,elapsed=run(['build/bench',route,g,k,td,trace,rep,0])
                rr=json.loads(data[0])
                assert rr['sha256']==gate['sha256']
                obs=[tuple(map(int,x.split(','))) for x in data[1:]]
                ix=[(i,z) for i,_,_,_,z in obs]
                assert sorted(i for i,z in ix)==list(range(NPOINT)) and (order==None or order==ix)
                order=ix
                raw=D/f'{name}.{route}.{rep}.csv.gz'
                content='id,update_ns,project_ns,reset_ns,rows\n'+'\n'.join(data[1:])+'\n'
                raw.write_bytes(gzip.compress(content.encode(),mtime=0))
                save(file,dict(rep=rep,operation=route,wall_ns=elapsed,csv=raw.name,csv_sha=sha(raw),**rr))
            print(name,'point round',rep,flush=True)
if __name__=='__main__':
    if sys.argv[1]=='points':
        for i in range(2,len(sys.argv),2): points(sys.argv[i],int(sys.argv[i+1]))
