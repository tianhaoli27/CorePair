"""Project comparable process fields, preserving the source and native time boundary."""
import os,csv,json
from pathlib import Path as P
from functools import lru_cache
os.chdir(P(__file__).resolve().parents[1])
@lru_cache(None)
def records(p):return list(map(json.loads,open(p)))
def fallback(row,fields):
    return next((row[key] for key in fields if key in row),'')
ts='common prepare adjacency compute check release load compile profile join replay project gate_probe query read csr core bank triangles kernel digest pre init apply open convert write unit inverse supplied skew precore'.split()
processed=[]
for obs in csv.DictReader(open('checks/windows.csv')):
    path=obs['source'];family=obs['group']
    r=records(path)[int(obs['line'])-1]
    assert (r.get('wall_ns') or round(r['wall_ms']*1e6)) == int(obs['elapsed_ns'])
    graph=r.get('graph','')
    k=r.get('k','')
    route=obs['route']
    if family.startswith('gs-') or family=='index':
        graph='grqc' if family=='gs-passive' else P(path).name.split('.')[0]
        k=dict(grqc=8,dblp=10,pokec=24,amazon=5)[graph]
    if family.startswith('cuts-'):
        if r['engine']!='views':k=r['karg']
        route=('PLS' if family=='cuts-blocks' else 'PLG')[int(route)]
    record=dict(group=family,graph=graph,k=k,view=r.get('view',''),case=r.get('key',''),route=route,rep=fallback(r,['rep','trial']),
                threads=r.get('threads',''),bank=r.get('bank',''),Q=r.get('Q',''),B=r.get('B',''),K=fallback(r,['K','keys']),
                wall_ms=format(int(obs['elapsed_ns'])/1e6,'.6f'),rss_kib=fallback(r,['rss_kib','peak_kib']),
                source=path,line=obs['line'],time_basis=obs['time_basis'])
    for key in ts:
        for suffix,scale in [('_ns',1e-6),('_ms',1),('_s',1e3)]:
            if key+suffix in r:
                record[key+'_ms']=format(r[key+suffix]*scale,'.6f')
                break
    record.update({k:obs[k]for k in ['begin_ns','end_ns','elapsed_ns']})
    for key in ('active','classes','witnesses','triangles','groups','label_rows','local_minima','peak_label_front','residual_probes','bank_sha','ledger_sha','sha','sha256','hash','answers'):
        if key in r:record[key]=r[key]
    processed.append(record)
assert len(processed)==1505
headers=list(dict.fromkeys(k for row in processed for k in row))
with open('checks/processes.csv','w',newline='') as out:
    w=csv.DictWriter(out,fieldnames=headers,lineterminator='\n')
    w.writeheader();w.writerows(processed)

