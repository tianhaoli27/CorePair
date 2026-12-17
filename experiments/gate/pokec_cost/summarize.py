"""Verify all three rotations against pre-timing exports and summarize them without pooling."""
from pathlib import Path
import json,statistics,csv
D=Path(__file__).resolve().parent
def records(p):return list(map(json.loads,p.read_text().splitlines()))
def write(name,table):
    with (D/name).open('w',newline='')as f:
        w=csv.DictWriter(f,fieldnames=list(table[0]),lineterminator='\n')
        w.writeheader();w.writerows(table)
data=records(D/'records.jsonl')
if (D/'retry.jsonl').is_file():
    import hashlib
    retry=records(D/'retry.jsonl')
    assert retry[0]['records_sha256']==hashlib.sha256((D/'records.jsonl').read_bytes()).hexdigest()
    assert retry[0]['binary_sha256']==data[0]['binary_sha256'] and retry[1:3]==data[1:3]
    assert len(data)==14 and data[-1]['pid']==retry[0]['excluded_pid'] and data[-1]['rep']==3
    assert len(retry)==7 and retry[-1]['stage']=='complete' and retry[-1]['timed']==3
    assert 'Guard halted: available memory floor' in (D/'status.log').read_text()
    data=data[:-1]+retry[3:]
    assert data[-1]['verified']==3
else:
    assert data[-1]['timed']==9
pre,label,norm,reference=data[:4]
assert pre['stage']=='precheck' and pre['cpu']==0 and pre['oracle_sha256']==reference['csv_sha256']
assert pre['binary_sha256']==json.loads((D.parent/'early-logs/compiler.json').read_text())['sha']['build/early']
assert label['outdegree_cut']==8 and norm['m']==label['directed_arcs']==30_622_564
assert reference['bytes']==15_087_443
assert data[-1]['stage']=='complete' and data[-1]['verified']==3
modes=('NONE','BIT','COST')
valid={r['mode']:r for r in data if r['stage']=='validated'}
assert len(valid)==3 and all(r['csv_sha256']==pre['oracle_sha256'] and r['bytes']==reference['bytes']for r in valid.values())
assert len({r['hash']for r in valid.values()})==1
z=valid['COST']
assert z['compact']==int(not z['cutoff']and z['saved2']>2*(z['group']+z['gate']))
assert z['classes']==valid['BIT'if z['compact']else 'NONE']['classes']
assert z['keys']==valid['BIT'if z['compact']else 'NONE']['keys']
assert z['active']==510665 and z['base_rows']==2214247
records=[r for r in data if r['stage']=='timing']
assert len(records)==9 and len({(r['pid'],r['start_utc_ns'])for r in records})==9
assert all(x['start_utc_ns']+x['wall_ns']<y['start_utc_ns']for x,y in zip(records,records[1:]))
for r in records:
    for k in ('compact','active','classes','dictionary','keys','base_rows','witnesses','rows','hash','sampled','duplicates','partners','saved2','group','gate','budget','cutoff','early'):
        assert r[k]==valid[r['mode']][k]
    assert r['cpu']==0 and r['gate_probe_ns']<=r['profile_ns']
    assert r['query_ns']==sum(r[k+'_ns']for k in ('setup','profile','join','replay','project'))
    r['remainder_ns']=r['wall_ns']-r['load_ns']-r['compile_ns']-r['query_ns']
    assert r['remainder_ns']>0
rows=[];paired=[];comparisons=[]
names=dict(BIT='Always',NONE='Never',COST='Gate')
for mode in modes:
    group=[r for r in records if r['mode']==mode]
    assert sorted(r['rank']for r in group)==[1,2,3] and sorted(r['rep']for r in group)==[1,2,3]
    result=dict(policy=names[mode],n=3)
    for k in ('wall','query','load','compile','setup','profile','gate_probe','join','replay','project','remainder','rss','utime','stime'):
        name=k+('_MiB' if k=='rss' else '_s' if k in ('utime','stime') else '_ms')
        arr=[r[k]if k in ('utime','stime')else r['peak_kib']/1024 if k=='rss'else r[k+'_ns']/1e6 for r in group]
        for suffix,fn in [('med',statistics.median),('min',min),('max',max)]:
            result[name+'_'+suffix]=fn(arr)
    rows.append(result)
by={r['policy']:r for r in rows}
for k in ('wall','query'):
    fixed={m:r[k+'_ms_med'] for m,r in by.items()}
    best=min(['Always','Never'],key=fixed.get)
    for policy in ('Always','Never','Gate','Oracle'):
        t=fixed[best if policy=='Oracle' else policy]
        comparisons.append(dict(metric=k,policy=policy,oracle_choice=best,median_ms=t,ratio_to_Oracle=t/fixed[best]))
    for rep in range(3):
        timed={r['mode']:r[k+'_ns']/1e6 for r in records if r['rep']==rep+1}
        assert tuple(timed)==modes[rep:]+modes[:rep]
        v=timed['COST'];u=timed['NONE'];b=timed['BIT']
        paired.append(dict(metric=k,rep=rep+1,order='-'.join(timed),always_ms=b,never_ms=u,gate_ms=v,oracle_ms=min(u,b),gate_over_always=v/b,gate_over_never=v/u,gate_over_pair_min=v/min(u,b)))
write('times.csv',rows)
write('comparison.csv',comparisons)
write('paired.csv',paired)
print('Preflight bytes:',reference['bytes'],'digests:',reference['csv_sha256'])
print('Score',z['saved2']/2,'group',z['group'],'probe',z['gate'],'sampled',z['sampled'],'duplicate',z['duplicates'],'partners',z['partners'],'cutoff',z['cutoff'])
for r in rows:print(r['policy'],*(f"{r[k]:.4f}"for k in ('wall_ms_med','query_ms_med','gate_probe_ms_med','rss_MiB_max')))
print('All nine process records verified.')

