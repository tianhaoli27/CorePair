from common import *
import shutil
for g in ['otc','epinions']:
    n,m,r=info(g);idx=Path('work')/(g+'-point.idx')
    run(exe(g,'nested','SAVE-IMPLICIT',[data(g)/'unit.w'],idx=idx),'results/point-sim-build.jsonl',3,graph=g)
    stem='work/spool/pt-'+g;rec=run(['work/bin/point_sim',r,n,idx,'results/requests-'+g+'.csv',stem],'results/point-sim.jsonl',3,graph=g)
    assert sha(stem+'.role')==sha(stem+'.factor')
    shutil.copyfile(stem+'.timings.csv','results/points-'+g+'.csv')
    log('results/point-sim-checks.jsonl',dict(graph=g,index_sha256=sha(idx),sorted_answers_sha256=sha(stem+'.role'),requests_sha256=sha('results/requests-'+g+'.csv'),**json.loads(rec['stdout'])))
