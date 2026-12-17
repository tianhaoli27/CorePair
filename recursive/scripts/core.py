from common import *
import random,shutil
for g,k in [('grqc',8),('astro',10),('dblp',10),('amazon',5)]:
    n,m,raw=info(g);ds=Path('work/policies')/(g+'-core')
    run(['work/bin/corebank',raw,n,k,ds],'results/core-banks.jsonl',5,graph=g,k=k)
    for bank in [24,2048,4096]:
        modes=['A','B','C','GS'];random.Random(7117).shuffle(modes);want=None;fp=None
        for rep in range(8):
            for j,mode in enumerate(modes[rep%4:]+modes[:rep%4]):
                with tempfile.TemporaryDirectory(dir='work') as tmp:
                    t=Path(tmp);cmd=exe(g,'k'+str(k),mode,[ds/f'b{bank}.w'],t/'o' if rep==0 else '-',t/'idx')
                    r=run(cmd,'results/core.jsonl',5,cap_s=150,cap_mb=3500,allow=True,graph=g,k=k,bank=bank,mode=mode,rep=rep,order=j)
                    if r['exit']:continue
                    x=metrics(r)[0];q=(x['rows'],x['fingerprint']);assert fp is None or fp==q;fp=q
                    if rep==0:
                        h=sha(t/'o0.csv');assert want is None or h==want;want=h
                        log('results/core-checks.jsonl',dict(graph=g,k=k,bank=bank,mode=mode,sha256=h,policy_sha256=sha(ds/f'b{bank}.w'),rows=x['rows']))
        print(g,bank,flush=True)
