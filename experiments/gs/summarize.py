#!/usr/bin/env python3
"""Offline verifier and reducer. Percentiles are per-process nearest ranks."""
from pathlib import Path as P
import gzip,csv,json,statistics,hashlib,math
D=P('results')
def same_source_receipt(name,expected):
    from pathlib import Path
    import hashlib, json
    observed=hashlib.sha256(Path(name).read_bytes()).hexdigest()
    if observed==expected:return True
    link=Path('../checks/source_names.json')
    if not link.exists():return False
    entry=json.loads(link.read_text()).get('gs/'+name)
    return bool(entry and entry['distributed']==observed and entry['measured']==expected)

def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def jsonl(f):return [json.loads(x) for x in f.read_text().splitlines()]
def statistics3(x):
    assert len(x)==3
    return [statistics.median(x),min(x),max(x)]
def nearest(x,p):return sorted(x)[math.ceil(len(x)*p)-1]
def point(name):
    header,*rows=jsonl(D/(name+'.points.jsonl'))
    g=header['gate']
    trace=D/(name+'.trace')
    assert header['trace_sha']==digest(trace) and g['errors']==0 and g['both_orders']
    ps=[tuple(map(int,line.split())) for line in trace.read_text().splitlines()]
    assert len(set(tuple(sorted(q[:2])) for q in ps))==len(ps)==g['queries']==2048
    for j,key in enumerate(['aa','as','ss']):assert g[key]==sum(q[2]==j for q in ps)
    assert len(header['arrays'])==14
    assert len(rows)==9
    out=dict(gate=g)
    order={}
    for route in ['planC','callback','build']:
        data=[]
        part=[x for x in rows if x['operation']==route]
        assert [x['rep'] for x in part]==[0,1,2]
        for x in part:
            r=dict(wall_ms=x['wall_ns']/1e6)
            if route=='build':
                assert x['arrays_identical']
                m=x['stages']
                assert (int(m['core_e']),int(m['core_v']))==(g['edges'],g['vertices'])
                out['Q']=int(m['synergy_pairs'])
                r.update(rss_mib=int(m['maxrss_kib'])/1024,load_ms=float(m['load_s'])*1e3,core_ms=float(m['core_s'])*1e3,
                         profile_ms=float(m['profile_s'])*1e3,query_ms=float(m['query_s'])*1e3)
            else:
                assert x['sha256']==g['sha256']
                path=D/x['csv']
                assert x['csv_sha']==digest(path)
                with gzip.open(path,'rt') as f:
                    z=[tuple(map(int,r.values())) for r in csv.DictReader(f)]
                assert sorted(row[0] for row in z)==list(range(len(ps))) and sum(row[4] for row in z)==g['rows']
                assert order.setdefault(x['rep'],[(y[0],y[4]) for y in z])==[(y[0],y[4]) for y in z]
                r.update(rss_mib=x['rss_kib']/1024,init_ms=x['init_ns']/1e6,precore_ms=x['precore_ns']/1e6)
                for label,measure in [('query',lambda a,b,c:a+b),('reset',lambda a,b,c:c),
                                      ('total',lambda a,b,c:a+b+c),('update',lambda a,b,c:a),('project',lambda a,b,c:b)]:
                    xs=[measure(*y[1:4])/1e3 for y in z]
                    for p in [50,99]:r[label+str(p)+'_us']=nearest(xs,p/100)
                    r[label+'_ms']=sum(xs)/1e3
            data.append(r)
        out[route]={key:statistics3([x[key] for x in data]) for key in data[0]}
    return out
def bank(name,source=D):
    raw=jsonl(source/(name+'.bank.jsonl'))
    row,=[x for x in raw if x.get('chosen',False)]
    gs0,gs2,gs4,gs8=row['gate']
    assert {x['sha256'] for x in row['gate']}=={gs0['sha256']}
    assert all(x['mismatches']==0 for x in row['gate'])
    checks=[x['gate'] for x in raw if 'route'in x and 'gate' in x]
    assert all(r['errors']==0 and r['sha256']==gs0['sha256'] and r['Q']==gs0['Q'] for r in checks)
    assert len(set(r['bank_sha256'] for r in checks))==1
    result=dict(gate=gs0,bank=row['bank'],seed=row['seed'],native_errors=[x for x in raw if 'verification_failure' in x])
    for route in ['planB','seq','par']:
        for t in [1,8]:
            rows=[x for x in raw if 'rep' in x and x['route']==route and x['threads']==t]
            if not rows and route=='par':
                assert name!='grqc' or result['native_errors']
                continue
            assert [x['rep'] for x in rows]==[0,1,2]
            records=[]
            for x in rows:
                assert x['sha256']==gs0['sha256'] and x['B']==gs0['B'] and x['bank']==row['bank']
                fields=dict(wall_ms=x['wall_ns']/1e6,rss_mib=x['rss_kib']/1024,all_ms=x['all_s']*1e3)
                if route=='planB':
                    assert x['Q']==gs0['Q'] and x['K']==gs0['K']
                    fields.update(pre_ms=1e3*sum(x[key+'_s'] for key in ['read','csr','core','bank']),kernel_ms=x['kernel_s']*1e3)
                else:
                    gate,=[r for r in checks if r['mode']==route and r['threads']==t]
                    assert x['bank_sha256']==gate['bank_sha256']
                    for a in ['pre','init','apply','project']:fields[a+'_ms']=x[a+'_s']*1e3
                    fields.update(copies=x['copies'],iterations=x['iterations'])
                records.append(fields)
            result[route+str(t)]={key:statistics3([x[key] for x in records]) for key in records[0]}
    return result
def reduce_all():
    out=dict(points={n:point(n) for n in ['amazon','dblp','pokec']},banks={n:bank(n) for n in ['grqc','amazon','dblp']})
    out['passive']=bank('grqc',D/'passive')
    assert out['passive']['gate']==out['banks']['grqc']['gate']
    assert all(not r['mismatches'] and r['graphs']==1253 for r in jsonl(D/'atlas.jsonl'))
    invocations=jsonl(D/'passive/invocations.jsonl')
    assert len([r for r in invocations if not r['check']])==18
    assert all(a['begin_ns']<a['end_ns']<=b['begin_ns'] for a,b in zip(invocations,invocations[1:]))
    for x in [*out['banks'].values(),out['passive']]:
        for t in ['1','8']:x['speedup_'+t]=x['seq'+t]['wall_ms'][0]/x['planB'+t]['wall_ms'][0]
    runtime=D/'runtime.json'
    if runtime.exists():
        meta=json.loads(runtime.read_text())
        assert same_source_receipt('planB.cpp',meta['planB_sha256'])
        for f in [*D.rglob('*.bank.jsonl'),*D.rglob('*.points.jsonl')]:
            r=jsonl(f)[0]
            assert r['graph_sha']==meta['input_sha256'][r['dataset']]
    (D/'summary.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
    print('Verified gates, traces, checksums, process counts, per-request order and cardinalities.')
if __name__=='__main__':reduce_all()
