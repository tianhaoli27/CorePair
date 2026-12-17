"""Fresh-process nested-role measurement on the original Pokec bank."""
import pathlib,os,sys,json,csv,subprocess as sp,time
from pathlib import Path
os.chdir(Path(__file__).resolve().parent.parent)
sys.path.insert(0,os.getcwd())
import run as r
log=Path('pokec_cost/records.jsonl')
if log.exists():raise FileExistsError(log)
def emit(stage,**fields):
    r.log(log,stage=stage,graph='pokec',view='nested',epoch_ns=time.time_ns(),**fields)
def debug(*args):print(*args,flush=True)
sig=json.loads(Path('early-logs/compiler.json').read_text())
for p,d in sig['sha'].items():assert r.sha(p)==d
sync,counts=map(json.loads,Path('early-logs/oracle.jsonl').read_text().splitlines())
assert sync['mismatches']==0 and counts['cost_cases']==24175
assert set(os.sched_getaffinity(0))=={0}
mem={line.split(':')[0]:int(line.split()[1]) for line in open('/proc/meminfo') if line.startswith(('MemTotal:','MemAvailable:'))}
assert mem['MemAvailable']-.2*mem['MemTotal']>5_000_000
assert r.TRUTH['pokec']=='ae1d1093c4f4ab0421074e6dcc2b7f9e3c08cd94c7b11a6e689335814eb79971'
methods=('NONE','BIT','COST')
emit('precheck',cpu=0,binary_sha256=r.sha('build/early'),oracle_sha256=r.TRUTH['pokec'],source_sha256=r.sha(os.environ['GRAPH']),memory_kib=mem)
debug('Precheck passed')
with r.exclusive():
    db,n,m,w=r.prepare('pokec',log)
    assert m==30622564 and n=='1632803'
    debug('Normalization passed')
    ref=r.mem('baseline')
    sp.check_output(['build/reference','NONE',db,n,'nested',w,ref,'0','-'])
    h=r.sha(ref)
    assert h==r.TRUTH['pokec']
    emit('baseline',csv_sha256=h,bytes=os.stat(ref).st_size)
    debug('Reference matches',h)
    valid={}
    for mode in methods:
        f=r.mem('output')
        data=sp.check_output(['build/early',mode,db,n,'nested',w,f]).decode().splitlines()
        valid[mode]={k:int(v)for k,v in next(csv.DictReader(data)).items()if not k.endswith('_ns')}
        with open(ref,'rb')as a,open(f,'rb')as b:assert a.read()==b.read()
        assert r.sha(f)==h
        emit('validated',mode=mode,bytes=os.stat(f).st_size,csv_sha256=h,**valid[mode])
        debug('Matched',mode,valid[mode])
        r.close(f)
    r.close(ref)
    z=valid['COST']
    assert z['compact']==int(not z['cutoff'] and z['saved2']>2*(z['group']+z['gate']))
    assert all(z[k]==valid['BIT'if z['compact']else 'NONE'][k]for k in ('hash','keys','classes','dictionary'))
for rep in range(3):
    with r.exclusive():
        order=methods[rep:]+methods[:rep]
        for rank,mode in enumerate(order,1):
            obs=r.case(['build/early',mode,db,n,'nested',w,'-'])
            for k,v in valid[mode].items():assert obs[k]==v
            emit('timing',mode=mode,rep=rep+1,rank=rank,**obs)
            debug('Measured',rep+1,mode,obs['wall_ns'],obs['query_ns'],obs['peak_kib'])
r.close(db);r.close(w)
emit('complete',timed=9,verified=3)

