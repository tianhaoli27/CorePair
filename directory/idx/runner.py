"""Collect every logical check before starting any scored worker."""
import os,sys,hashlib,subprocess as sp,gzip,csv,random,time,json,tempfile,contextlib,platform
from pathlib import Path as P
seed=7117
cases=[('amazon',5),('dblp',10),('pokec',8),('pokec',24)]
policies=['unit','inverse','supplied','skew']
ps=P('idx/pins')
def sha(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def load(p):return json.loads(P(p).read_text())
def save(p,obj):
    with open(p,'x') as f:print(json.dumps(obj,sort_keys=True),file=f)
def log(p,obj):
    with open(p,'a') as f:print(json.dumps(obj,separators=(',',':')),file=f)
def same(r):
    return [r['answers']]+[r[p+'_sha'] for p in policies]
def job(args,env=None,timed=False):
    assert os.sched_getaffinity(0)=={0}
    start=time.time_ns();tic=time.perf_counter_ns()
    run=sp.Popen([str(a) for a in args],env=env,stdout=sp.PIPE,stderr=sp.PIPE)
    out,err=run.communicate()
    wall=time.perf_counter_ns()-tic;end=time.time_ns()
    if run.returncode:raise RuntimeError((args,run.returncode,err[-1000:],out[-500:]))
    stats=dict(wall_ns=wall,epoch_ns=start,end_ns=end,pid=run.pid) if timed else {}
    return out.decode(),err.decode().strip(),stats
@contextlib.contextmanager
def files():
    names='nodes degrees edges single_off single_v extra_keys extra_off extra_v star_center star_member_off star_member star_loss_off star_loss'.split()
    with tempfile.TemporaryDirectory(dir='tmp') as t:
        root=P(t);target=root/'full';target.mkdir()
        fds=[]
        try:
            for name in [target/(n+'.bin') for n in names]+[root/'direct',root/'packed']:
                fd=os.memfd_create(name.name);fds.append(fd);name.symlink_to(f'/proc/{os.getpid()}/fd/{fd}')
            yield target,root/'direct',root/'packed'
        finally:
            for fd in fds:os.close(fd)
def emit(g,k,mode,target,timed=False):
    env=dict(os.environ,PAIRCORE_FACTORS=str(target))
    text,digest,clock=job(['build/'+mode,g,k,0,seed,'indexstar',1],env,timed)
    row,=csv.DictReader(text.splitlines())
    return dict(result=row,body_sha=digest,**clock)
def verify_writer(z,pin):
    r=z['result']
    assert int(r['core_e'])==pin['m'] and int(r['core_v'])==pin['n']
    assert r['answer_fingerprint']==str(pin['unit_weight_fingerprint'])
    assert r['total']==str(pin['unit_weight_total'])
def arrays(full,pin):
    sizes={p.name:p.stat().st_size for p in full.iterdir()}
    hashes={p.name:sha(p) for p in full.iterdir()}
    assert len(hashes)==14
    for name,v in pin['files'].items():
        assert hashes[name+'.bin']==v['sha256'] and sizes[name+'.bin']==v['bytes']
    return sizes,hashes
def validate(name,k):
    key=name+str(k);g='inputs/'+name+'.u32';p=ps/(key+'.manifest.json');pin=load(p)
    assert sha(g)==pin['original_graph_sha256']
    target=P('checks')/(key+'.json')
    if target.exists():
        history=load(target)
        assert history['programs']=={a:sha('build/'+a) for a in ('standard','direct','check')}
        assert sha('logs/'+key+'.trace')==history['trace_sha']
        return
    with files() as (full,direct,packed):
        before=emit(g,k,'standard',full);verify_writer(before,pin)
        after=emit(g,k,'direct',direct);verify_writer(after,pin)
        sizes,hashes=arrays(full,pin)
        trace=P('logs')/(key+'.trace')
        sp.run(['build/check','prepare',full,packed,trace],check=True)
        assert sha(direct)==after['body_sha']==sha(packed)
        with open(packed,'rb') as a,open(direct,'rb') as b:
            while True:
                aa=a.read(1<<20);bb=b.read(1<<20);assert aa==bb
                if not aa:break
        assert len(trace.read_text().splitlines())==2048
        rand=random.Random(seed)
        with open(trace,'a') as f:
            for i in range(2048):print(*rand.sample(range(pin['m']),2),file=f)
        if key!='pokec8':
            ref=load(ps/(name+'.json'))
            assert hashes==ref['arrays'] and sha(packed)==ref['packed_sha'] and sha(trace)==ref['pinned_trace_sha']
        print(key,'validated files',sum(sizes.values()),packed.stat().st_size,flush=True)
        oracle=json.loads(sp.check_output(['build/check','check',full,direct,trace]))
        assert oracle['errors']==0 and oracle['Q']==int(before['result']['synergy_pairs']) and oracle['B']==int(before['result']['extra'])
        assert oracle['pairs']==pin['pairs'] and oracle['singletons']==pin['m']
        if key!='pokec8':assert same(oracle)==ref['expected']
        state=dict(case=key,seed=seed,raw_sizes=sizes,original_bytes=sum(sizes.values()),arrays=hashes,
            compact_bytes=direct.stat().st_size,compact_sha=sha(direct),packed_sha=sha(packed),graph_sha=sha(g),trace_sha=sha(trace),
            programs={a:sha('build/'+a) for a in ('standard','direct','check')},oracle=oracle)
        save(target,state)
        print(key,'passed',oracle['Q'],oracle['canonical_sha'],flush=True)
if __name__=='__main__':
    assert os.sched_getaffinity(0)=={0}
    assert load('checks/atlas.json')['errors']==0
    assert '8573C' in P('/proc/cpuinfo').read_text()
    for g,k in cases:validate(g,k)
    if len(sys.argv)>1 and sys.argv[1]=='wait':
        for _ in range(900):
            if P('tmp/measure').exists():break
            time.sleep(1)
        else:raise TimeoutError
    if len(sys.argv)>1 and sys.argv[1]!='verify':
        sp.run([sys.executable,'idx/measure.py'],check=True)

