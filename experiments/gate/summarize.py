"""Offline checks and complete-case summaries. No synthetic filling or outlier removal."""
import json,csv,math,statistics,itertools
from pathlib import Path
def read(name):
    return list(map(json.loads,(Path('logs')/(name+'.jsonl')).read_text().splitlines()))
def write(name,rows):
    with open(name+'.csv','w',newline='') as file:
        table=csv.DictWriter(file,fieldnames=list(rows[0]),lineterminator='\n')
        table.writeheader();table.writerows(rows)
def median(rows,key):
    return statistics.median(row[key] for row in rows)
models=('NONE','BIT','GATE')
summary=[];struct=[];pairs=[];deltas=[];exact=[]
sync,choices=read('oracle')
assert sync['mismatches']==0 and sync['graphs']==4835 and sync['view_cases']==choices['tested']==24175
assert 0<choices['group']<choices['tested']
anti=read('counter')
assert [v['cycle'] for v in anti]==[3,16,64]
for x in anti:
    assert x['synchronous']['mismatches']==0
    assert x['methods']['GATE']['upper']==x['cycle']-1 and x['methods']['GATE']['classes']==x['cycle']
all_records=[]
for g in ('alpha','otc','epinions','pokec','rings'):
    n=3 if g=='pokec' else 6
    data=read(g)
    assert all(r['graph']==g for r in data)
    norm,=[r for r in data if r['stage']=='normalized']
    reference,=[r for r in data if r['stage']=='reference']
    small=[r for r in data if r['stage']=='oracle']
    assert len(small)==int(g!='pokec')
    if small:assert small[0]['sync']['mismatches']==0 and small[0]['sync']['eligible_pairs']==28
    valid={r['mode']:r for r in data if r['stage']=='validated'}
    assert set(valid)==set(models) and all(v['csv_sha256']==reference['csv_sha256'] and v['bytes']==reference['bytes'] for v in valid.values())
    assert len({v['hash'] for v in valid.values()})==1
    exact.append(dict(graph=g,**{k:reference[k] for k in ('csv_sha256','bytes')},rows=valid['NONE']['rows'],full_verified=3,restricted_sync_pairs=small[0]['sync']['eligible_pairs'] if small else 0,**norm['hashes']))
    a,b,c=[valid[m] for m in models]
    A=a['active'];C=b['classes'];U=c['upper']
    assert A==a['classes'] and A-C<=U and c['compact']==int(A>0 and U*16>=A)
    assert c['classes']==(b if c['compact'] else a)['classes']
    assert c['keys']==(b if c['compact'] else a)['keys']
    assert c['dictionary']==(b if c['compact'] else a)['dictionary']
    struct.append(dict(graph=g,n=norm['n'],m=norm['m'],base_rows=c['base_rows'],witnesses=c['witnesses'],A=A,bit_classes=C,saved=A-C,compression=(A-C)/A,U=U,ceiling=U/A,gate_compacted=c['compact'],plain_K=a['keys'],bit_K=b['keys'],gate_K=c['keys'],bitset_bytes=8*(2*((2*norm['n']+63)//64)+(2*norm['n']+64)//64)))
    records=[r for r in data if r['stage']=='timing']
    assert len(records)==3*n and len({r['pid'] for r in records})==len(records)
    assert len({(r['mode'],r['rep']) for r in records})==len(records)
    all_records+=records
    for r in records:
        for k in ('classes','hash','upper','compact','base_rows','witnesses','dictionary','keys','active','rows'):
            assert r[k]==valid[r['mode']][k]
        assert r['cpu']==0
        assert r['query_ns']==sum(r[unit+'_ns'] for unit in ['setup','profile','join','replay','project'])
        assert r['gate_probe_ns']<=r['profile_ns']
        r['remainder_ns']=r['wall_ns']-r['query_ns']-r['compile_ns']-r['load_ns']
        assert r['remainder_ns']>0
    by={m:[r for r in records if r['mode']==m] for m in models}
    for m,rows in by.items():
        assert sorted(r['rank'] for r in rows)==sorted([1,2,3]*(n//3))
        stats=dict(graph=g,mode=m,runs=n)
        for field in ('wall_ns','query_ns','load_ns','compile_ns','setup_ns','profile_ns','gate_probe_ns','join_ns','replay_ns','project_ns','remainder_ns','peak_kib','utime','stime','invol_cs'):
            arr=[r[field]for r in rows]
            for suffix,func in [('med',statistics.median),('lo',min),('hi',max)]:
                key=field.replace('_ns','_ms')+'_'+suffix
                stats[key]=func(arr)/(1e6 if field.endswith('_ns')else 1.)
        summary.append(stats)
        print(g,m,*(round(stats[x],4)for x in ['wall_ms_med','wall_ms_lo','wall_ms_hi','compile_ms_med','profile_ms_med','gate_probe_ms_med','query_ms_med','query_ms_lo','query_ms_hi','peak_kib_hi']))
    paired=[]
    for rep in range(1,n+1):
        batch={r['mode']:r for r in records if r['rep']==rep}
        assert list(sorted(r['rank']for r in batch.values()))==[1,2,3]
        result=dict(graph=g,rep=rep,order='-'.join(batch.keys()))
        for fld in ('wall_ns','query_ns','profile_ns'):
            key=fld[:-3];v=batch['GATE'][fld];r=[batch[m][fld]for m in models]
            result.update({key+'_'+m+'_ms':u/1e6 for m,u in zip(models,r)})
            result[key+'_gate_over_none']=v/r[0]
            result[key+'_gate_over_bit']=v/r[1]
            result[key+'_gate_over_best']=v/min(r[:2])
        paired.append(result)
    pairs+=paired
    assert len({r['order'] for r in paired})==n
    for fld in ('wall','query','profile'):
        med=[median(by[m],fld+'_ns')for m in models]
        result=dict(graph=g,stage=fld,gate_over_none=med[2]/med[0],gate_over_bit=med[2]/med[1],gate_over_best=med[2]/min(med[:2]),best_fixed=models[med.index(min(med[:2]))],n=n)
        for tag in ('none','bit','best'):
            arr=[p[fld+'_gate_over_'+tag]for p in paired]
            result.update({tag+'_paired_median':statistics.median(arr),tag+'_paired_lo':min(arr),tag+'_paired_hi':max(arr),tag+'_wins':sum(x<1.0 for x in arr)})
        deltas.append(result)
all_records.sort(key=lambda x:x['start_utc_ns'])
assert all(a['start_utc_ns']+a['wall_ns']<b['start_utc_ns'] for a,b in zip(all_records,all_records[1:]))
for name,rows in [('summary',summary),('structure',struct),('paired',pairs),('ratios',deltas),('validation',exact)]:
    write(name,rows)
print(len(all_records),'timed calls, all checks passed')

