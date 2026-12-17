"""Compare full exported ledgers from the independent role evaluator and each exact grouping."""
from common import *
for g in ('alpha','otc','epinions'):
    for v in ('nested','alt'):
        dest=Path('work/spool')/f'confirm-{g}-{v}-'
        rec=run(exe(g,v,'ROLE',[data(g)/'unit.w'],dest),'results/role-full-runs.jsonl',6,graph=g,view=v)
        ref=Path(str(dest)+'0.csv');h=sha(ref)
        group=Path('work/spool')/f'abl-{g}-{v}'
        for mode in ('NONE','SAFE','BIT'):
            assert sha(group/(mode+'.csv'))==h,(g,v,mode)
        log('results/role-full-checks.jsonl',dict(graph=g,view=v,sha256=h,methods=['ROLE','NONE','SAFE','BIT'],rows=int(metrics(rec)[0]['rows'])))
        print(g,v,flush=True)
