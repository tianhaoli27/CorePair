from common import *
import random
g='pokec';n,m,raw=info(g);cpu=4
for v in ['outcycle','nested']:
    for bank in ['b2048','b32768','b153112','unit']:
        models=['ROLE','IMPLICIT'];random.Random(7117).shuffle(models)
        for rep in range(1,4 if bank!='unit' else 2):
            for j,mode in enumerate(models[rep%2:]+models[:rep%2]):
                cmd=exe(g,v,mode,[data(g)/(bank+'.w')],(Path('work/spool')/f'stress-{v}-{bank}-{mode}-') if rep==1 else '-')
                r=run(cmd,'results/stress.jsonl',cpu,cap_s=120,cap_mb=7200,allow=True,graph=g,view=v,bank=bank,mode=mode,rep=rep,order=j)
                print(g,v,bank,mode,rep,r['exit'],round(r['wall_ns']/1e9,3),flush=True)
                if r['exit'] and mode=='IMPLICIT':raise RuntimeError((cmd,r['stderr']))
