"""Recompute paired costs from process-level measurements and complete latency streams."""
from pathlib import Path as P
import json,csv,struct,math,sys,hashlib,gzip,statistics as st
def read(f):
    return json.loads(P(f).read_text())
def records(f):return list(map(json.loads,open(f)))
def sha(f):
    with open(f,'rb') as r:return hashlib.file_digest(r,'sha256').hexdigest()
out=P(sys.argv[1] if len(sys.argv)>1 else 'results');out.mkdir(exist_ok=True)
def write(name,data):
    with (out/(name+'.csv')).open('w') as f:
        w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
def quant(d,p):return sorted(d)[math.ceil(p*len(d))-1]
def describe(d):return dict(median=st.median(d),lo=min(d),hi=max(d))
cases=['amazon5','dblp10','pokec8','pokec24'];policies=['unit','inverse','supplied','skew']
methods=['standard','direct']
atlas=read('checks/atlas.json')
assert atlas['graphs']==1253 and atlas['cores']==3126 and not atlas['errors']
passed=records('checks/session-checks.jsonl')
assert len(passed)==8 and {(r['case'],r['mode']) for r in passed}=={(c,m) for c in cases for m in methods}
previous=max(r['validated_ns'] for r in passed)
rows=records('logs/sessions.jsonl');assert len(rows)==32
seen=set();detail=[];series=[];totals=[];comparison=[];integrity=[];meta={}
for c in cases:
    receipt=read('checks/'+c+'.json');t=receipt['oracle']
    assert not t['errors'] and t['pairs']==t['Q']+t['default_pairs']
    assert receipt['compact_sha']==receipt['packed_sha'] and sum(receipt['raw_sizes'].values())==receipt['original_bytes']
    seenbytes=receipt['raw_sizes'];m=t['singletons']
    assert receipt['compact_bytes']==receipt['original_bytes']-seenbytes['index.meta']-12*m-4*t['stars']+12*((m+63)//64)+12*t['eligible']+8*t['bins']+200
    trace='logs/'+c+'.trace'
    assert sha(trace)==receipt['trace_sha'] and len(P(trace).read_text().splitlines())==4096
    meta[c]=dict(m=m,live=t['eligible'],buckets=t['bins'],old=receipt['original_bytes'],compact=receipt['compact_bytes'],
        ratio=receipt['original_bytes']/receipt['compact_bytes'],map_pct=1200*m/(receipt['original_bytes']-seenbytes['index.meta']),
        Q=t['Q'],B=t['B'],pairs=t['pairs'],default=t['default_pairs'],outputs=t['positive_rows'])
    integrity.append(dict(case=c,**meta[c],file_sha=receipt['compact_sha'],canonical_sha=t['canonical_sha'],**{s:t[s+'_sha'] for s in policies}))
for order,r in enumerate(rows):
    c=r['case'];i=r['turn'];j=r['slot'];method=r['mode'];p=r['profile'];obs=r['sessions'];index=cases.index(c)
    assert order==i*8+2*j+r['position'] and c==cases[(i+j)%4] and len(obs)==4
    assert methods[(index+(i in (1,2))+r['position'])%2]==method
    assert r['cpu']==0 and r['seed']==7117
    key=(c,method,i);assert key not in seen;seen.add(key)
    trace=read('checks/'+c+'.json');o=trace['oracle'];assert trace['trace_sha']==r['trace_sha']
    assert int(p['result']['core_e'])==o['singletons'] and int(p['result']['extra'])==o['B'] and int(p['result']['synergy_pairs'])==o['Q']
    if method=='direct':assert p['body_sha']==trace['compact_sha']
    assert previous<p['epoch_ns']<p['end_ns'];previous=p['end_ns']
    path=P('logs')/r['raw'];assert sha(path)==r['sha']
    times=struct.unpack('<16384I',gzip.decompress(path.read_bytes()))
    build=p['wall_ns']/1e6
    charged=physical=build
    record=dict(case=c,route=method,turn=i,position=r['position'],build_ms=build,build_mib=int(p['result']['maxrss_kib'])/1024)
    for n,s in enumerate(obs):
        assert previous<s['epoch_ns']<s['end_ns'];previous=s['end_ns']
        assert s['answers']==o['answers']
        assert all(s[t+'_sha']==o[t+'_sha'] for t in policies)
        a=times[n*4096:(n+1)*4096];assert sum(a)<=s['points_ns']
        batch=dict(open_ms=s['open_ns']/1e6,queries_ms=s['points_ns']/1e6,**{q+'_ms':s[q+'_ns']/1e6 for q in policies})
        bill=sum(batch.values());charged+=bill;physical+=s['wall_ns']/1e6
        batch.update(session_ms=bill,process_ms=s['wall_ns']/1e6,supply_ms=s['supply_ns']/1e6,
            service_mib=s['rss_kib']/1024,rows=s['returned'])
        for label,part in [('cert',a[:2048]),('uniform',a[2048:])]:
            for q in [50,99]:batch[label+str(q)+'_us']=quant(part,q/100)/1000
        detail.append(dict(**{k:r[k] for k in ('case','mode','turn','slot','position')},request=n+1,**batch))
        if n==0:record.update(batch)
        record['cost'+str(n+1)]=charged;record['wall'+str(n+1)]=physical
    series.append(record)
assert len(seen)==32
allstats={}
for c in cases:
    allstats[c]={}
    for m in methods:
        one=sorted([r for r in series if r['case']==c and r['route']==m],key=lambda r:r['turn'])
        assert len(one)==4
        stats={k:describe([r[k] for r in one]) for k in list(one[0])[4:]}
        allstats[c][m]=stats
        for field,stats1 in stats.items():totals.append(dict(case=c,mode=m,field=field,**stats1))
    dd={}
    for field in ['build_ms','session_ms']+[z+str(i) for z in ['cost','wall'] for i in range(1,5)]:
        def seq(m):return [r[field] for r in series if r['case']==c and r['route']==m]
        a,b=seq(methods[0]),seq(methods[1])
        diff=[u-v for u,v in zip(a,b)];ratios=[u/v for u,v in zip(a,b)]
        item=dict(case=c,field=field,standard=st.median(a),direct=st.median(b),standard_over_direct=st.median(a)/st.median(b),
                  paired_ratio=st.median(ratios),saving_ms=st.median(diff),low_ms=min(diff),high_ms=max(diff),direct_lower=sum(z>0 for z in diff),
                  **{'paired_ms_'+str(i):v for i,v in enumerate(diff)})
        comparison.append(item);dd[field]=item
    allstats[c]['paired']=dd
write('capacity',integrity)
write('sessions',detail);write('chains',series);write('summary',totals);write('paired',comparison)
phases=[]
for kind in ['diag','heap']:
    for r in records('logs/'+kind+'.jsonl'):
        ref=json.loads(open('truss/truss-amazon-2048.jsonl').readline())['expected'][str(r['mode'])]
        assert all(r[t]==v for t,v in ref.items())
        for title,a,b in zip(['engine_or_model','scratch','adj','remaining'],r['snapshots'],r['snapshots'][1:]):
            phases.append(dict(instrument=kind,round=r['probe'],mode=r['mode'],phase=title,release_ns=r['release_ns'],**{k:b[k]-a[k] for k in a}))
write('lifetime',phases)
diag={}
for m in [0,2]:
    z=[r for r in records('logs/diag.jsonl') if r['mode']==m]
    assert len(z)==6
    p=[r for r in phases if r['mode']==m and r['instrument']=='diag']
    diag[str(m)]={'release':describe([r['release_ns']/1e6 for r in z])}
    for what in ['engine_or_model','adj']:
        for y in ['wall_ns','cpu_ns','delay_ns']:
            diag[str(m)][what+'_'+y]=describe([r[y]/1e6 for r in p if r['phase']==what])
    diag[str(m)]['share']=st.median(100*r['wall_ns']/r['release_ns'] for r in p if r['phase']=='adj')
(out/'data.json').write_text(json.dumps(dict(meta=meta,stats=allstats,diag=diag),indent=2,sort_keys=True)+'\n')
print('Matched 4 paired rotations per core, 32 builds, 128 service processes and 524288 point latencies.')
print('Matched all stored answer, trace, compressed-file and per-projection fingerprints.')

steps=[]
for r in rows:
    times=r['profile']['result']
    steps.append(dict(case=r['case'],turn=r['turn'],route=r['mode'],position=r['position'],
        **{field:float(times[field])*1000 for field in ('load_s','core_s','selection_s','profile_s','query_s','result_finalize_s')},
        process_wall=r['profile']['wall_ns']/1e6))
for item in steps:
    for field in list(item):
        if field.endswith('_s'):item[field[:-2]+'_ms']=item.pop(field)
    item['process_ms']=item.pop('process_wall')
write('stages',steps)
history=records('idx/pins/pack_cost.jsonl')
assert len(history)==4 and all(x['packed_sha']==integrity[-1]['file_sha']for x in history)
release=[]
for size in (2048,0):
    for x in records('truss/truss-amazon-%s.jsonl'%size):
        if x['entry']=='timed':
            release.append(dict(bank_arg=size,mode=x['mode'],rep=x['rep'],
                **{k+'_ms':x[k+'_ns']/1e6 for k in ('common','prepare','compute','release','check','wall')}))
write('release',release)
assert all(o['exit']==0 and not o['stop'] and 5*o['min_available_kib']>o['total_kib'] for f in P('checks/guard').glob('*.jsonl') for o in records(f))
print('Prior pack medians in ms, conversion and process:',*[st.median(x[key]/1e6 for x in history) for key in ('convert_ns','wall_ns')])
