"""Cost-gate test on held-out views. Every configuration passes before its first scored call."""
import sys,hashlib,itertools,json,random,struct,array,os,subprocess as sp,csv
from pathlib import Path
import run as r
target=Path('cost-logs')
os.sched_setaffinity(0,{r.PIN})
signature=json.loads((target/'compiler.json').read_text())
for p,d in signature['sha'].items():assert r.sha(p)==d
sync,ad=map(json.loads,(target/'oracle.jsonl').read_text().splitlines())
assert sync['mismatches']==0 and ad['cost_cases']==24175
methods=['BIT','NONE','COST']
orders=list(itertools.permutations(methods))
def generate(graph):
    idx,db,w=[r.mem(k) for k in ('idx','graph','weights')]
    synthetic=graph.startswith('hold')
    if not synthetic:r.loadsmall(graph,idx,db,w)
    else:
        watchers=int(graph[4:])
        L,count=12,32
        anchor=L*count+watchers
        n=anchor+4
        perm=list(range(n))
        random.Random(7117).shuffle(perm)
        arcs={(perm[L*i+j],perm[L*i+(j+1)%L]):1 for i in range(count)for j in range(L)}
        for i in range(watchers):
            for j in [i,(i+1)%count]:
                arcs[perm[count*L+i],perm[j*L]]=1
        for u in range(anchor):
            for j in [anchor,anchor+1]:
                arcs[perm[u],perm[j]]=2
        for u,v in itertools.permutations(range(anchor,anchor+4),2):
            arcs[perm[u],perm[v]]=1
        with open(db,'wb')as f:
            f.write(struct.pack('<II',n,len(arcs))+bytes(4*n))
            for (u,v),sign in sorted(arcs.items()):f.write(struct.pack('<III',u,v,sign))
        with open(w,'wb')as f:f.write(struct.pack('<I',1)*len(arcs))
    r.close(idx)
    with open(db,'rb')as f:n,m=struct.unpack('<II',f.read(8))
    if not synthetic:
        for name,path in [('graph.db',db),('unit.w',w)]:
            assert r.sha(path)==r.SPEC[graph]['derived'][name]
    return db,str(n),m,w
def act(graph,view,db,n,m,w):
    cfg=graph+'-'+view;out=target/(cfg+'.jsonl')
    if out.exists():raise FileExistsError(out)
    def log(stage,**kwargs):r.log(out,stage=stage,graph=graph,view=view,**kwargs)
    log('normalized',n=int(n),m=m,graph_sha256=r.sha(db),bank_sha256=r.sha(w))
    choice=random.Random(7117).sample(range(m),6)
    mini=array.array('I',[0])*m
    for j,e in enumerate(choice):mini[e]=2**32-1 if j%3==0 else j+19
    sm=r.mem('restricted')
    with open(sm,'wb')as f:mini.tofile(f)
    receipt=sp.check_output(['build/costcheck','public',db,n,view,sm]).decode()
    truth,probe=map(json.loads,receipt.splitlines())
    assert truth['mismatches']==0 and truth['eligible_pairs']==15
    log('sync',bank_sha256=r.sha(sm),inputs=choice,oracle=truth,gate=probe)
    r.close(sm)
    ref=r.mem('ref')
    sp.check_output(['build/reference','NONE',db,n,view,w,ref,'0','-'])
    digest=r.sha(ref)
    if graph.startswith('hold'):
        direct=r.mem('direct')
        sp.run(['build/independent',db,n,w,direct],check=True)
        assert r.sha(direct)==digest
        r.close(direct)
    log('baseline',csv_sha256=digest,bytes=os.stat(ref).st_size,full_direct_incremental=graph.startswith('hold'))
    safe={}
    for mode in methods:
        f=r.mem('trial')
        result=sp.check_output(['build/cost',mode,db,n,view,w,f]).decode().splitlines()
        safe[mode]={k:int(v)for k,v in next(csv.DictReader(result)).items()if not k.endswith('_ns')}
        with open(ref,'rb')as a,open(f,'rb')as b:assert a.read()==b.read()
        assert r.sha(f)==digest
        log('validated',mode=mode,csv_sha256=digest,**safe[mode])
        r.close(f)
    r.close(ref)
    gate=safe['COST']
    assert gate['compact']==int(not gate['cutoff'] and gate['saved2']>2*(gate['group']+gate['gate']))
    selected=safe['BIT'if gate['compact']else 'NONE']
    assert all(gate[f]==selected[f]for f in ('hash','keys','classes','dictionary'))
    print(cfg,'full matched',gate['active'],gate['sampled'],gate['compact'],gate['cutoff'],flush=True)
    for rep,order in enumerate(orders,1):
        for rank,mode in enumerate(order,1):
            t=r.case(['build/cost',mode,db,n,view,w,'-'])
            for key,v in safe[mode].items():assert t[key]==v
            log('timing',mode=mode,rep=rep,rank=rank,**t)
    print(cfg,'18 timed calls complete',flush=True)
with r.exclusive():
    for graph in ['alpha','otc','hold0','hold2','hold32','epinions']:
        db,n,m,w=generate(graph)
        for view in (['nested'] if graph.startswith('hold')else ['positive','signed','outcycle']):
            act(graph,view,db,n,m,w)
        r.close(db);r.close(w)

