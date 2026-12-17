from common import *
for g in ['otc','epinions']:
    n,m,p=info(g);stem='work/spool/pt-'+g
    r=run(['work/bin/raw_points',p,n,'nested','results/requests-'+g+'.csv',stem+'.raw'],'results/raw-point-runs.jsonl',3,graph=g)
    h=sha(stem+'.raw');assert h==sha(stem+'.role')==sha(stem+'.factor')
    log('results/raw-point-checks.jsonl',dict(graph=g,sorted_bytes_sha256=h,**json.loads(r['stdout']),mismatches=0))
