"""Repeat the entire interrupted third rotation, without modifying the earlier records."""
import csv,json,time,os,sys
from pathlib import Path
os.chdir(Path(__file__).resolve().parent.parent)
sys.path.insert(0,os.getcwd())
import run as r
root=Path('pokec_cost')
log=root/'retry.jsonl'
if log.exists():raise FileExistsError(log)
def emit(stage,**fields):
    r.log(log,stage=stage,graph='pokec',view='nested',epoch_ns=time.time_ns(),**fields)
previous=list(map(json.loads,(root/'records.jsonl').read_text().splitlines()))
assert [v['mode'] for v in previous if v['stage']=='timing']==['NONE','BIT','COST','BIT','COST','NONE','COST']
assert r.sha('build/early')==previous[0]['binary_sha256']
assert r.sha(os.environ['GRAPH'])==previous[0]['source_sha256']
assert r.TRUTH['pokec']==previous[0]['oracle_sha256']
assert set(os.sched_getaffinity(0))=={0}
sig=json.loads(Path('early-logs/compiler.json').read_text())
for p,d in sig['sha'].items():assert r.sha(p)==d
valid={row['mode']:row for row in previous if row['stage']=='validated'}
assert len(valid)==3 and all(v['csv_sha256']==r.TRUTH['pokec']for v in valid.values())
assert 'Guard halted: available memory floor' in (root/'status.log').read_text()
mem={line.split(':')[0]:int(line.split()[1]) for line in open('/proc/meminfo') if line.startswith(('MemAvailable:','MemTotal:'))}
assert mem['MemAvailable']-.20*mem['MemTotal']>5_000_000
emit('resume',memory_kib=mem,records_sha256=r.sha(root/'records.jsonl'),source_sha256=r.sha(os.environ['GRAPH']),binary_sha256=r.sha('build/early'),excluded_pid=previous[-1]['pid'],reason='Entire third rotation excluded after memory guard interruption')
with r.exclusive():
    db,n,m,w=r.prepare('pokec',log)
    check=list(map(json.loads,log.read_text().splitlines()))
    assert check[1:3]==previous[1:3]
    print('Same inputs and executable, starting full replacement rotation.',flush=True)
    for rank,mode in enumerate(('COST','NONE','BIT'),1):
        obs=r.case(['build/early',mode,db,n,'nested',w,'-'])
        for k,v in valid[mode].items():
            if k not in ('graph','stage','mode','csv_sha256','bytes','epoch_ns','view'):assert obs[k]==v
        emit('timing',mode=mode,rep=3,rank=rank,**obs)
        print('Measured',3,mode,obs['wall_ns'],obs['query_ns'],obs['peak_kib'],flush=True)
r.close(db);r.close(w)
emit('complete',timed=3,verified=3)

