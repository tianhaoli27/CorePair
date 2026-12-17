import argparse,math,random,statistics
from common import *
import numpy as np
arg=argparse.ArgumentParser();arg.add_argument('--cpu',type=int,default=0);arg.add_argument('--graphs',nargs='+',default=['otc','epinions']);arg.add_argument('--refine',action='store_true');opts=arg.parse_args()
for g in opts.graphs:
    n,m,raw=info(g);perm=np.random.Generator(np.random.PCG64(7117)).permutation(m);folder=Path('work/policies')/g;folder.mkdir(parents=True,exist_ok=True)
    path=Path('results/density.jsonl')
    def at(k):
        bank=folder/f'n{k}.w'
        if not bank.exists():
            w=np.zeros(m,dtype='<u4');w[perm[:k]]=1;w.tofile(bank)
        prior=[json.loads(l) for l in path.read_text().splitlines()] if path.exists() else []
        prior=[r for r in prior if r['graph']==g and r['bank']==k]
        modes=['ROLE','IMPLICIT','WIDTH'];random.Random(7117).shuffle(modes);want=None
        for rep in range(8):
            for j,mode in enumerate(modes[rep%3:]+modes[:rep%3]):
                cached=next((r for r in prior if r['rep']==rep and r['mode']==mode),None)
                r=cached or run(exe(g,'nested',mode,[bank]),path,opts.cpu,graph=g,view='nested',mode=mode,bank=k,total=m,rep=rep,order=j)
                hit=metrics(r)[0];value=(hit['rows'],hit['fingerprint'])
                if want is None:want=value
                if want!=value:raise ValueError((g,k,'disagreement'))
                if not cached:prior.append(r)
        result={a:statistics.median(z['wall_ns'] for z in prior if z['mode']==a and z['rep']) for a in modes}
        print(g,k,result,flush=True);return result
    keys=sorted({max(1,int(m*f)) for f in [.005,.01,.02,.05,.10,.25,.50,1]}|{2048})
    if opts.refine:
        table={k:at(k) for k in keys}
        brackets=[(a,b) for a,b in zip(keys,keys[1:]) if table[a]['ROLE']<table[a]['IMPLICIT'] and table[b]['ROLE']>=table[b]['IMPLICIT']]
        for lo,hi in brackets:
            while hi-lo>max(1,math.ceil(.0005*m)):
                mid=(lo+hi)//2;row=at(mid)
                if row['ROLE']<row['IMPLICIT']:lo=mid
                else:hi=mid
            log('results/crossover.jsonl',dict(graph=g,m=m,lower=lo,upper=hi,rule='median bracket on nested PCG64(7117) prefixes; resolution <=0.05 percentage point'))
    else:
        for k in keys:at(k)
