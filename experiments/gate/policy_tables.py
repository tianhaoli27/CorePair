"""Regenerate cost-policy tables from the paired logs after the two summary commands."""
import csv
def rows(name):
    with open(name+'.csv') as f:return list(csv.DictReader(f))
def show(*fields):print('|'+'|'.join(map(str,fields))+'|')
def head(title):show(*title.split('|'));show(*(['---']*(1+title.count('|'))))
def f(r,x):return f"{float(r[x]):.3f}"
for group,label in [('cost','完整探针'),('early','提前停探针')]:
    comparison=rows(group+'_comparison')
    print('### '+label+'\n')
    head('配置|选择|取样|查询 Always / Never / Gate / Oracle (ms)|进程 Always / Never / Gate / Oracle (ms)|查询倍率|进程倍率|探针 µs')
    items=['always_ms','never_ms','adaptive_ms','oracle_ms']
    for st in rows(group+'_structure'):
        q,w=[r for r in comparison if r['case']==st['case']]
        assert q['metric']=='query'and w['metric']=='wall'
        name=st['case']
        if group=='early' and st['cohort'] in ('regression','empty','correlated'):
            name+=' ('+dict(regression='回归',empty='空集',correlated='相关')[st['cohort']]+')'
        show(name,st['choice'],st['h'],' / '.join(f(q,v) for v in items),' / '.join(f(w,v)for v in items),f(q,'adaptive_r'),f(w,'adaptive_r'),round(float(q['probe_ms'])*1000,2))
    print()
    head('样本组|口径|配置数|Always 中位 / 最大|Never 中位 / 最大|Gate 中位 / 最大|Gate 选对配置数')
    data=rows(group+'_regret')
    for i in range(0,len(data),4):
        x,y,z,_=data[i:i+4]
        if z['cohort']=='all':continue
        title={'real':'实图留出','control':'新构造','alt':'交替角色','correlated':'相关角色','empty':'空集','regression':'旧反例'}[z['cohort']]
        show(title,'查询'if z['metric']=='query'else '进程',z['n'],*(' / '.join(f(r,k)for k in ('median','maximum'))for r in (x,y,z)),z['choice_matches'])
    print()
