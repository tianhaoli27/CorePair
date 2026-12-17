import argparse,random
from common import *
p=argparse.ArgumentParser();p.add_argument('--graphs',nargs='+',default=['alpha','otc','epinions']);p.add_argument('--rounds',type=int,default=7);p.add_argument('--cpu',type=int,default=2);o=p.parse_args()
for g in o.graphs:
    for v in (['outcycle','nested'] if g=='pokec' else ['nested','alt']):
        for policy in (['b2048','unit'] if g=='pokec' else ['b2048','unit']):
            bank=data(g)/(policy+'.w');modes=['IMPLICIT','RESIDUAL']
            first=None
            for rep in range(o.rounds+1):
                for j,mode in enumerate(modes[rep%2:]+modes[:rep%2]):
                    dest='work/spool/innov-'+g+'-'+v+'-'+mode+'-'+policy+'-';cmd=exe(g,v,'IMPLICIT',[bank],dest if rep==0 else '-')
                    if mode=='RESIDUAL':cmd[:2]=['work/bin/residual','RESIDUAL']
                    r=run(cmd,'results/residual.jsonl',o.cpu,cap_s=180,cap_mb=7200,graph=g,view=v,bank=policy,mode=mode,rep=rep,order=j)
                    if rep==0:
                        h=sha(dest+'0.csv');assert first is None or h==first;first=h
                        log('results/residual-checks.jsonl',dict(graph=g,view=v,bank=policy,mode=mode,sha256=h))
            print(g,v,policy,flush=True)
