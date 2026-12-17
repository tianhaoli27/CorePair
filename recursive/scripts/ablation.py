import argparse,collections,random
from common import *
from fractions import Fraction
arg=argparse.ArgumentParser();arg.add_argument('--graphs',nargs='+',default=['alpha','otc','epinions']);arg.add_argument('--cpu',type=int,default=2);arg.add_argument('--rounds',type=int,default=7);a=arg.parse_args()
def compare(ref,path,g,v,mode):
    def rows(p):
        with p.open() as f:return {int(z['row']):[int(z[k]) for k in ('a','b','N')] for z in csv.DictReader(f)}
    aa,bb=rows(ref),rows(path);bad=0;maxabs=[0]*3;maxrel=[Fraction() for _ in range(3)];zeroref=[0]*3;samples=[];missing=extra=0
    for row in sorted(aa.keys()|bb.keys()):
        x=aa.get(row,[0]*3);y=bb.get(row,[0]*3)
        if x==y:continue
        bad+=1;missing+=row not in bb;extra+=row not in aa
        if len(samples)<4:samples.append(dict(row=row,correct=x,observed=y))
        for j in range(3):
            err=abs(x[j]-y[j]);maxabs[j]=max(maxabs[j],err)
            if x[j]:maxrel[j]=max(maxrel[j],Fraction(err,x[j]))
            elif err:zeroref[j]+=1
    log('results/ablation-errors.jsonl',dict(graph=g,view=v,mode=mode,wrong_rows=bad,abs_max=maxabs,rel_max_nonzero=[str(x) for x in maxrel],zero_denominator=zeroref,missing=missing,spurious=extra,samples=samples,oracle_sha256=sha(ref),sha256=sha(path)))
    if mode!='NAIVE' and sha(path)!=sha(ref):raise ValueError((g,v,mode))
for g in a.graphs:
    n,m,raw=info(g)
    for v in (['nested','outcycle'] if g=='pokec' else ['nested','alt']):
        d=Path('work/spool')/f'abl-{g}-{v}';d.mkdir(exist_ok=True)
        modes=['NONE','NAIVE','SAFE','BIT'];random.Random(7117).shuffle(modes)
        for rep in range(a.rounds+1):
            for j,mode in enumerate(modes[rep%4:]+modes[:rep%4]):
                p=d/(mode+'.csv');cmd=['work/bin/ablate',mode,raw,n,v,data(g)/'unit.w',p if rep==0 else '-',0,'-']
                run(cmd,'results/ablation.jsonl',a.cpu,cap_mb=7200 if g=='pokec' else 0,graph=g,view=v,mode=mode,rep=rep,order=j)
        for mode in modes:
            compare(d/'NONE.csv',d/(mode+'.csv'),g,v,mode)
        for rep in range(3):
            for j,mode in enumerate(['SAFE','BIT','NAIVE']):
                run(['work/bin/ablate',mode,raw,n,v,data(g)/'unit.w','-',1,'-'],'results/signature-instrument.jsonl',a.cpu,cap_mb=7200 if g=='pokec' else 0,graph=g,view=v,mode=mode,rep=rep+1,order=j)
        print(g,v,'complete',flush=True)
