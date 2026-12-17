"""Run after build/check directed. Supply GRAPH as the verified compressed Pokec stream."""
from pathlib import Path
import os,sys,time,resource,subprocess as sp,json,hashlib,contextlib,csv,struct,gzip,fcntl,itertools,random,array
DATA=Path('../data')
SRC=Path('../base/recursive')
SPEC=json.loads((SRC/'scripts/sources.json').read_text())
STAMP=json.loads(Path('logs/compiler.json').read_text())
TRUTH={row['graph']:row['oracle_sha256'] for row in map(json.loads,(SRC/'results/ablation-errors.jsonl').read_text().splitlines()) if row['view']=='nested' and row['mode']=='NONE'}
RUNS=(('NONE','BIT','GATE'),('BIT','GATE','NONE'),('GATE','NONE','BIT'))
PIN=0
def sha(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
for key,expect in STAMP['executables'].items():assert sha('build/'+key)==expect
for path,expect in STAMP['source'].items():assert sha(path)==expect
sync,coverage=map(json.loads,Path('logs/oracle.jsonl').read_text().splitlines())
assert sync['mismatches']==0 and sync['view_cases']==coverage['tested']==24175 and coverage['group']>0
assert sys.byteorder=='little'
os.sched_setaffinity(0,{PIN})
def mem(tag):
    n=os.memfd_create(tag);return f'/proc/{os.getpid()}/fd/{n}'
def close(p):os.close(int(p.rsplit('/',1)[1]))
def log(path,**fields):
    with open(path,'a') as f:
        print(json.dumps(fields,sort_keys=True),file=f)
def loadsmall(g,idx,db,unit):
    if g=='rings':
        # Positive cycles with two negative backups at each vertex.
        # A watcher has one positive successor in each adjacent cycle.
        # A positive four-clique keeps both negative targets live in R0.
        length,rings=16,64
        edge={};anchor=(length+1)*rings
        for i in range(rings):
            u=length*rings+i
            edge[u,length*i]=1;edge[u,length*((i+1)%rings)]=1
            for j in range(length):edge[i*length+j,i*length+(j+1)%length]=1
        for u in range(anchor):
            for q in (anchor,anchor+1):edge[u,q]=2
        for u in range(anchor,anchor+4):
            for v in range(anchor,anchor+4):
                if u!=v:edge[u,v]=1
        nodes=set(range(anchor+4));btc=False
    else:
        src=DATA/SPEC[g]['file'];assert sha(src)==SPEC[g]['sha256']
        nodes=set();edge={};btc=g in ('alpha','otc')
        with gzip.open(src,'rt') as rows:
            for j,line in enumerate(rows):
                if not line.strip() or line.lstrip().startswith(('#','%')):continue
                fields=line.split(',' if btc else None);u,v=map(int,fields[:2])
                nodes.update((u,v))
                if u==v:continue
                sign=1 if int(fields[2])>0 else 2
                if btc:
                    rec=(float(fields[3]),j,sign)
                    if (u,v) not in edge or rec[:2]>edge[u,v][:2]:edge[u,v]=rec
                else:edge[u,v]=sign
    ids=sorted(nodes);ix={v:i for i,v in enumerate(ids)}
    with open(idx,'wb') as f:array.array('I',ids).tofile(f)
    with open(db,'wb') as f:
        f.write(struct.pack('<II',len(nodes),len(edge))+bytes(4*len(ids)))
        for u,v in sorted(edge):
            sign=edge[u,v][2] if btc else edge[u,v]
            f.write(struct.pack('<III',ix[u],ix[v],sign))
    with open(unit,'wb') as f:f.write(struct.pack('<I',1)*len(edge))
def prepare(g,path):
    idx,db,unit=[mem(k) for k in ('ids','db','bank')]
    if g=='pokec':
        src=os.environ['GRAPH'];assert sha(src)==SPEC[g]['sha256']
        info=json.loads(sp.check_output(['build/input',src,idx,db,unit]));log(path,stage='label',graph=g,**info)
    else:loadsmall(g,idx,db,unit)
    hashes={k:sha(p) for k,p in zip(('source-ids.u32','graph.db','unit.w'),(idx,db,unit))}
    if g!='rings':
        for k,h in hashes.items():assert h==SPEC[g]['derived'][k],(g,k,h)
    with open(db,'rb') as f:n,m=struct.unpack('<II',f.read(8))
    close(idx);log(path,graph=g,stage='normalized',hashes=hashes,n=n,m=m)
    return db,str(n),m,unit
@contextlib.contextmanager
def exclusive():
    with open('../common/bench.lock','a') as f:
        fcntl.flock(f,fcntl.LOCK_EX)
        try:yield
        finally:fcntl.flock(f,fcntl.LOCK_UN)
def case(cmd):
    t0=time.time_ns();start=time.monotonic_ns()
    p=sp.Popen(cmd,stdout=sp.PIPE)
    pid,status,u=os.wait4(p.pid,0)
    elapsed=time.monotonic_ns()-start
    p.returncode=os.waitstatus_to_exitcode(status)
    data=p.stdout.read().decode();p.stdout.close()
    if p.returncode:raise RuntimeError((cmd[0],p.returncode))
    result={k:int(v) for k,v in next(csv.DictReader(data.splitlines())).items()}
    return dict(pid=pid,start_utc_ns=t0,wall_ns=elapsed,peak_kib=u.ru_maxrss,utime=u.ru_utime,stime=u.ru_stime,vol_cs=u.ru_nvcsw,invol_cs=u.ru_nivcsw,cpu=PIN,**result)
def run(g):
    p=Path('logs')/(g+'.jsonl')
    if p.exists():raise FileExistsError(p)
    with exclusive():db,n,m,unit=prepare(g,p)
    with exclusive():
        # Independent synchronous oracle on a restricted weighted bank.
        if g!='pokec':
            choice=random.Random(7117).sample(range(m),8);small=mem('small')
            w=array.array('I',[0])*m
            for i,e in enumerate(choice):w[e]=2**32-1 if i%4==0 else i+13
            with open(small,'wb') as f:w.tofile(f)
            raw=sp.check_output(['build/check','public',db,n,'nested',small]).decode()
            syn,check=map(json.loads,raw.splitlines())
            assert syn['mismatches']==0
            log(p,stage='oracle',graph=g,inputs=choice,sync=syn,choices=check,bank_hash=sha(small))
            close(small)
        baseline=mem('reference')
        cmd=['build/reference','NONE',db,n,'nested',unit,baseline,'0','-']
        res=sp.check_output(cmd);h=sha(baseline)
        if g in TRUTH:assert h==TRUTH[g],(g,h,TRUTH[g])
        if g=='rings':
            inc=mem('independent')
            sp.run(['build/independent',db,n,unit,inc],check=True)
            assert sha(inc)==h;close(inc)
        log(p,stage='reference',graph=g,mode='unmodified NONE',bytes=os.stat(baseline).st_size,csv_sha256=h)
        print(g,'reference SHA',h,flush=True)
        canonical=None;verified={}
        for mode in RUNS[0]:
            trial=mem('trial')
            res=sp.check_output(['build/run',mode,db,n,'nested',unit,trial])
            schema={k:int(v)for k,v in next(csv.DictReader(res.decode().splitlines())).items()}
            with open(baseline,'rb') as a,open(trial,'rb') as b:
                assert a.read()==b.read(),(g,mode)
            assert sha(trial)==h
            if canonical is None:canonical=schema['hash']
            assert schema['hash']==canonical
            verified[mode]=schema
            log(p,stage='validated',graph=g,mode=mode,csv_sha256=h,bytes=os.stat(trial).st_size,
                **{k:v for k,v in schema.items()if not k.endswith('_ns')})
            close(trial)
        close(baseline)
        a,b,c=[verified[k]for k in RUNS[0]]
        assert a['classes']-b['classes']<=c['upper']
        assert c['classes']==(b if c['compact'] else a)['classes']
        assert c['keys']==(b if c['compact'] else a)['keys']
        print(g,'validated',c['active'],b['classes'],c['upper'],c['compact'],flush=True)
    orders=RUNS if g=='pokec' else (*RUNS,*(tuple(reversed(t)) for t in RUNS))
    for rep,order in enumerate(orders,1):
        with exclusive():
            for rank,mode in enumerate(order,1):
                res=case(['build/run',mode,db,n,'nested',unit,'-'])
                if res['hash']!=canonical:raise RuntimeError('fingerprint mismatch')
                for k in ('active','classes','base_rows','rows','keys','upper','compact'):assert res[k]==verified[mode][k]
                log(p,graph=g,stage='timing',mode=mode,rep=rep,rank=rank,**res)
                print(g,rep,mode,round(res['wall_ns']/1e6,3),res['peak_kib'],flush=True)
    close(db);close(unit)
for arg in sys.argv[1:]:run(arg)

