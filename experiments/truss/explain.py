#!/usr/bin/env python3
"""核对每个结构清点记录的指纹，并分开计算内存分配、证人去重和每轮的重放节省。"""
import csv,json,os,statistics as st
from pathlib import Path as P
os.chdir(P(__file__).resolve().parent)
def read(p):
    return [json.loads(x) for x in P(p).read_text().splitlines()]
def save(name,rows):
    with open(name,'w') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
rs=read('logs/measure.jsonl')
extra=P('logs/small.jsonl')
if extra.exists():rs+=read(extra)
shapes=read('logs/inventory.jsonl')
assert len(shapes)==8
dmap={r['bank_sha']:r['graph']for r in rs}
full={r['bank_sha']:r['want']==0 for r in rs}
out=[]
for z in shapes:
    assert z['with_overlap']>=z['rejected']==z['candidates']-z['events']
    assert z['K']<=z['events'] and z['extra_ids']<=z['B']
    matched=[r for r in rs if r['bank_sha']==z['bank_sha']and r['mode']in('compact','factor')]
    assert len(matched)==8
    for r in matched:
        for f in set(z).intersection(r):assert z[f]==r[f],(f,z[f],r[f])
    item={'graph':dmap[z['bank_sha']],**z}
    item['bank_regime']='full' if full[z['bank_sha']]else 'restricted'
    item['surviving_overlap']=z['with_overlap']-z['rejected']
    item['event_duplicates']=z['events']-z['K']
    item['group_reduction']=1-z['groups']/z['bank']
    item['true_density']=z['Q']/(z['bank']*(z['bank']-1)//2)
    item['posted_id_ratio']=z['labels']/z['posts']
    item['base_mib']=sum(z[v] for v in ('edge_bytes','triangle_bytes','undo_bytes'))/(1<<20)
    item['post_mib']=z['post_bytes']/(1<<20)
    item['extra_mib']=(z['extra_vector_bytes']+z['extra_element_bytes'])/(1<<20)
    out.append(item)
save('inventory.csv',out)
if extra.exists():
    assert len(read('logs/small.jsonl'))==48
    assert all(r['status']=='ok' for r in read('logs/small.jsonl'))
    sel={}
    for r in read('logs/small.jsonl'):
        sel.setdefault(r['bank_sha'],[]).append(r)
    for b,rr in sel.items():
        assert len(rr)==16 and len(set((r['trial'],r['pos'])for r in rr))==16
        bs=rr[0]['bank']
        ref=json.loads(P('logs/oracle-v2-grqc.json' if bs==512 else f'logs/oracle-small-{bs}.json').read_text())
        assert not ref['errors'] and ref['pairs']==bs*(bs-1)//2 and b==ref['bank_sha']
        assert (ref['ledger_sha'][0],ref['Q'],ref['B'])==(rr[0]['ledger_sha'],rr[0]['Q'],rr[0]['B'])
        assert len(set((r['ledger_sha'],r['Q'],r['B'])for r in rr))==1
        assert len(set((r['K'],r['groups'])for r in rr if r['mode']!='rollback'))==1
    lines=P('logs/small-checks.txt').read_text().splitlines()
    asserts={}
    for x in lines:
        path,k,w,m,sha,digest,Q,B,K,ok=x.split()
        assert ok=='exact'
        asserts[(sha,m)]=(digest,int(Q),int(B),int(K))
    assert len(asserts)==len(sel)*3
    for b,rr in sel.items():
        for r in rr:
            m='compact' if r['mode']=='factor' else r['mode']
            assert (r['ledger_sha'],r['Q'],r['B'],r['K'])==asserts[(b,m)]
    rows=[]
    for b,rr in sel.items():
        for method in ['factor','compact','tight','rollback']:
            r=[x for x in rr if x['mode']==method]
            item={f:r[0][f] for f in ['graph','k','bank','mode','groups','second','ledger_sha','bank_sha','labels','candidates','events','K','Q','B']}
            for k in [k for k in r[0] if k.endswith('_ms')or k=='rss_kib']:
                days=[x[k] for x in r]
                for suffix,fun in [('min',min),('median',st.median),('max',max)]:item[k+'_'+suffix]=fun(days)
            rows.append(item)
    save('small.csv',rows)
# 比较一次性成本和重放收益的平衡，每轮先作差再汇总。
rows=[]
for b,graph in dmap.items():
    select=lambda m:{r['trial']:r for r in rs if r['bank_sha']==b and r['mode']==m}
    ref=select('tight')
    if not ref: continue
    for m in ['compact','factor']:
        cand=select(m)
        assert set(cand)==set(ref)==set(range(4))
        pairs=[(ref[i],cand[i]) for i in range(4)]
        item=dict(graph=graph,k=ref[0]['k'],bank=ref[0]['bank'],candidate=m,K=cand[0]['K'],Q=cand[0]['Q'],B=cand[0]['B'],tight_second=ref[0]['second'])
        values={
            'saving_replay':[p['replay_ms']-c['replay_ms'] for p,c in pairs],
            'overhead_other':[c['kernel_ms']-c['replay_ms']-p['kernel_ms']+p['replay_ms'] for p,c in pairs],
            'saving_kernel':[p['kernel_ms']-c['kernel_ms'] for p,c in pairs],
            'saving_whole':[p['wall_ms']-c['wall_ms'] for p,c in pairs],
            'kernel_share':[c['kernel_ms']/c['wall_ms'] for _,c in pairs],
        }
        assert max(abs(a-b-c) for a,b,c in zip(values['saving_replay'],values['overhead_other'],values['saving_kernel']))<1e-6
        for key,data in values.items():
            for suffix,fun in [('min',min),('median',st.median),('max',max)]:item[key+'_'+suffix]=fun(data)
        item['kernel_wins']=sum(x>0 for x in values['saving_kernel'])
        item['whole_wins']=sum(x>0 for x in values['saving_whole'])
        rows.append(item)
save('amortization.csv',rows)
print(f'{len(out)} 组结构记录与配对账本吻合，{len(rows)} 组前置成本与重放收益已核对。')

