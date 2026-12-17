#!/usr/bin/env python3
"""Verify the original and reduced directories, then rotate fresh-process measurements."""
import fcntl, json, hashlib, time, sys, tempfile, os, random, subprocess as sp, gzip, contextlib, csv
from pathlib import Path as P
L=P('logs')
G=P('../gs/results')
S=7117
labels=['unit','inverse','supplied','skew']
modes=['pack','dense','fused','support']
def sha(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def put(p,obj):
    with p.open('a') as f:f.write(json.dumps(obj,sort_keys=True)+'\n')
@contextlib.contextmanager
def inputs(name):
    fs=[]
    try:
        with tempfile.TemporaryDirectory(dir='tmp') as folder:
            p=P(folder);d=p/'base';d.mkdir()
            for field in 'nodes degrees edges single_off single_v extra_keys extra_off extra_v star_center star_member_off star_member star_loss_off star_loss'.split()+['compact']:
                fd=os.memfd_create(field);fs.append(fd)
                target=(p if field=='compact' else d)/(field+'.bin')
                target.symlink_to(f'/proc/{os.getpid()}/fd/{fd}')
            yield d,p/'compact.bin',p/'pairs'
    finally:
        for fd in fs:os.close(fd)
def samples(name,reference):
    trace=G/(name+'.trace')
    assert sha(trace)==reference['trace_sha']
    pairs=[tuple(map(int,r.split()[:2])) for r in trace.read_text().splitlines()]
    assert len(pairs)==2048
    rng=random.Random(S);m=reference['gate']['edges']
    rest=[tuple(rng.sample(range(m),2)) for _ in range(2048)]
    return ''.join(f'{a} {b}\n' for a,b in pairs+rest)
def launch(args,env=None):
    cmd=['taskset','-c','0']+list(map(str,args))
    epoch=time.time_ns();start=time.perf_counter_ns()
    child=sp.Popen(cmd,stdout=sp.PIPE,stderr=sp.PIPE,env=env)
    out,err=child.communicate()
    elapsed=time.perf_counter_ns()-start;end=time.time_ns()
    if child.returncode:raise RuntimeError([cmd,child.returncode,err[:300],out[-300:]])
    return out,dict(epoch_ns=epoch,wall_ns=elapsed,end_ns=end,pid=child.pid)
def shoot(name):
    k={'amazon':5,'dblp':10,'pokec':24}[name]
    file=L/(name+'.jsonl')
    assert not file.exists()
    ref=json.loads((G/(name+'.points.jsonl')).read_text().splitlines()[0])
    graph=os.environ['GRAPH'] if name=='pokec' else '../data/%s.u32'%name
    assert ref['k']==k and ref['seed']==S
    with inputs(name) as (src,packed,trace), open('../common/bench.lock','a') as lk:
        fcntl.flock(lk,fcntl.LOCK_EX)
        assert sha(graph)==ref['graph_sha']
        trace.write_text(samples(name,ref))
        old,_=launch(['gen/original',graph,k,0,S,'indexstar',1],dict(os.environ,PAIRCORE_FACTORS=str(src)))
        raw,=list(csv.DictReader(old.decode().splitlines()))
        files={f.name:sha(f) for f in src.iterdir()}
        assert ref['arrays']==files
        sizes={f.name:f.stat().st_size for f in src.iterdir()}
        assert len(sizes)==14 and sum(v for f,v in sizes.items() if f.endswith('.bin'))==ref['gate']['disk_arrays']
        def do(op):
            out,meta=launch(['gen/support',op,src,packed,trace])
            return json.loads(out),meta
        gate,_=do('validate')
        assert gate['errors']==0 and gate['point_checks']>=4096 and gate['ledger_checks']==5
        assert gate['m']==ref['gate']['edges']==int(raw['core_e'])
        packed_sha=sha(packed)
        receipt=dict(graph=name,k=k,seed=S,pinned_graph=ref['graph_sha'],pinned_trace_sha=sha(trace),arrays=files,bytes=sizes,
                     packed_sha=packed_sha,packed_bytes=packed.stat().st_size,gate=gate,trace_groups=[2048,2048])
        # Establish independent untimed fingerprints, confirming all CLI paths before scoring.
        expected=None
        def fingerprint(r):return [r['answers']]+[r[p+'_sha'] for p in labels]
        for route in modes:
            data,_=do(route)
            if route=='pack':assert sha(packed)==packed_sha
            else:
                assert len(data['points_ns'])==4096
                if expected is None:expected=fingerprint(data)
                assert fingerprint(data)==expected
        put(file,dict(**receipt,expected=expected))
        print(name,'gate',gate,sum(sizes.values()),receipt['packed_bytes'],flush=True)
        for rep in range(4):
            for pos,route in enumerate(modes[rep:]+modes[:rep]):
                r,meta=do(route)
                if route=='pack':assert sha(packed)==packed_sha
                else:
                    assert fingerprint(r)==expected
                    raw=r.pop('points_ns')
                    assert len(raw)==4096
                    log=L/f'{name}.{route}.{rep}.json.gz'
                    log.write_bytes(gzip.compress(json.dumps(raw,separators=(',',':')).encode(),mtime=0))
                    r.update(points_file=log.name,points_sha=sha(log))
                put(file,dict(rep=rep,pos=pos,mode=route,packed_sha=packed_sha,**meta,**r))
            print(name,'round',rep,flush=True)
        assert {f.name:sha(f) for f in src.iterdir()}==files
if __name__=='__main__':
    for line in (L/'compiler.sha256').read_text().splitlines():
        digest,path=line.split(None,1);assert sha(path)==digest
    atlas=json.loads((L/'atlas.json').read_text())
    assert atlas['graphs']==1253 and not atlas['errors']
    for graph in sys.argv[1:]:shoot(graph)
