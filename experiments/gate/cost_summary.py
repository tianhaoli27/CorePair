"""Verify all observations and compare physical policies with their per-view hindsight envelope."""
from pathlib import Path
import csv,json,statistics,math,itertools,hashlib
target=Path('cost-logs')
def rows(p):return list(map(json.loads,(target/p).read_text().splitlines()))
def write(name,array):
    with open(name+'.csv','w',newline='')as f:
        w=csv.DictWriter(f,fieldnames=list(array[0]),lineterminator='\n')
        w.writeheader();w.writerows(array)
def sample_stats(times):
    return statistics.median(times),min(times),max(times)
def percentile(a,p):return sorted(a)[math.ceil(len(a)*p)-1]
def h(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
for p,d in json.loads((target/'compiler.json').read_text())['sha'].items():
    if not p.startswith('build/'):assert h(p)==d
sync,counts=rows('oracle.jsonl')
assert sync['mismatches']==0 and counts['cost_cases']==24175
methods=['BIT','NONE','COST']
labels=['Always','Never','Adaptive','Oracle']
modes=dict(zip(methods,labels))
fields=['wall','query','load','compile','setup','profile','gate_probe','join','replay','project']
timings=[];struc=[];policies=[];paired=[];distribution=[];intervals=[]
for graph in ['alpha','otc','epinions','hold0','hold2','hold32']:
    synthetic=graph.startswith('hold')
    cohort='control'if synthetic else 'real'
    for view in (['nested']if synthetic else ['positive','signed','outcycle']):
        cfg=graph+'-'+view
        data=rows(cfg+'.jsonl')
        assert all(row['graph']==graph and row['view']==view for row in data)
        norm,sync,base=data[:3]
        assert sync['oracle']['mismatches']==0 and sync['oracle']['eligible_pairs']==15
        assert base['full_direct_incremental']==synthetic
        valid={row['mode']:row for row in data if row['stage']=='validated'}
        assert len(valid)==3 and all(v['csv_sha256']==base['csv_sha256'] for v in valid.values())
        assert len({v['hash'] for v in valid.values()})==1
        t=[row for row in data if row['stage']=='timing']
        assert len(t)==len(set(r['pid']for r in t))==18
        for r in t:
            intervals.append((r['start_utc_ns'],r['wall_ns']))
            assert r['cpu']==0 and r['query_ns']==sum(r[k+'_ns']for k in ('setup','profile','join','replay','project'))
            assert r['wall_ns']>=r['query_ns']+r['load_ns']+r['compile_ns']
            assert r['gate_probe_ns']<=r['profile_ns']
            for k in ('hash','active','classes','dictionary','keys','sampled','duplicates','partners','saved2','group','gate','cutoff','compact','budget'):
                assert r[k]==valid[r['mode']][k]
        b,u,z=[valid[k]for k in methods]
        assert z['compact']==int(not z['cutoff']and z['saved2']>2*(z['group']+z['gate']))
        assert z['sampled']<=max(0,min(z['active']-1,math.ceil(math.sqrt(z['active']))))
        select=b if z['compact']else u
        for k in ('classes','dictionary','keys'):assert z[k]==select[k]
        desc=dict(case=cfg,cohort=cohort)
        struc.append(dict(**desc,m=norm['m'],n=norm['n'],base_rows=z['base_rows'],A=u['active'],C=b['classes'],K_never=u['keys'],K_always=b['keys'],h=z['sampled'],d=z['duplicates'],partners=z['partners'],saved=z['saved2']/2,group=z['group'],gate=z['gate'],cap=z['budget'],cutoff=z['cutoff'],choice='Always'if z['compact']else 'Never',sha256=base['csv_sha256']))
        by={m:[r for r in t if r['mode']==m]for m in methods}
        med={}
        for m,q in by.items():
            assert len(q)==6 and sorted(r['rank']for r in q)==[1,1,2,2,3,3]
            med[m]={}
            stats=dict(**desc,method=modes[m],n=6)
            for fld in fields+['rss']:
                times=[r[fld+'_ns']/1e6 if fld!='rss'else r['peak_kib']/1024 for r in q]
                md,lo,hi=sample_stats(times)
                med[m][fld]=md
                for suffix,val in zip(('med','min','max'),(md,lo,hi)):
                    stats[fld+('_ms_'if fld!='rss'else '_MiB_')+suffix]=val
            timings.append(stats)
        for fld in ('query','wall'):
            pairs=[]
            for rep,order in enumerate(itertools.permutations(methods),1):
                batch={r['mode']:r[fld+'_ns']/1e6 for r in t if r['rep']==rep}
                assert list(batch)==list(order)
                oracle=min(batch['BIT'],batch['NONE'])
                pairs.append(dict(**desc,metric=fld,rep=rep,order='-'.join(order),always_ms=batch['BIT'],never_ms=batch['NONE'],adaptive_ms=batch['COST'],oracle_ms=oracle,always_r=batch['BIT']/oracle,never_r=batch['NONE']/oracle,adaptive_r=batch['COST']/oracle))
            paired.extend(pairs)
            x,y,z0=(med[m][fld] for m in methods);best=min(x,y)
            rec=dict(**desc,metric=fld,choice='Always'if z['compact']else 'Never',best='Always'if x<y else 'Never',always_ms=x,never_ms=y,adaptive_ms=z0,oracle_ms=best,always_r=x/best,never_r=y/best,adaptive_r=z0/best,oracle_r=1.,probe_ms=med['COST']['gate_probe'],adaptive_vs_always_wins=sum(v['adaptive_ms']<v['always_ms']for v in pairs),adaptive_vs_never_wins=sum(v['adaptive_ms']<v['never_ms']for v in pairs),paired_adaptive_over_best_median=statistics.median(v['adaptive_r']for v in pairs))
            policies.append(rec)
            print(cfg,fld,rec['choice'],rec['best'],*[round(q,4)for q in (x,y,z0,best,z0/best)])
intervals.sort()
assert all(a[0]+a[1]<b[0] for a,b in zip(intervals,intervals[1:]))
assert len(intervals)==216
for cohort in ('real','control','all'):
    for fld in ('query','wall'):
        chosen=[r for r in policies if r['metric']==fld and(r['cohort']==cohort or cohort=='all')]
        for name in labels:
            key=name.lower()+'_r'
            vals=[r[key]for r in chosen]
            distribution.append(dict(cohort=cohort,metric=fld,method=name,n=len(vals),median=statistics.median(vals),p95=percentile(vals,.95),maximum=max(vals),worst_case=max(chosen,key=lambda r:r[key])['case'],sum_time_over_sum_oracle=sum(r[name.lower()+'_ms']for r in chosen)/sum(r['oracle_ms']for r in chosen),choice_matches=sum(r['choice']==r['best']for r in chosen)if name=='Adaptive'else ''))
for name,table in [('cost_structure',struc),('cost_times',timings),('cost_comparison',policies),('cost_pairs',paired),('cost_regret',distribution)]:
    write(name,table)

