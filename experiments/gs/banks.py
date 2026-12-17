#!/usr/bin/env python3
"""Matched native, independent-branch and support-factorization bank campaigns."""
from runner import *
def main(name,k,b):
    g=graph(name)
    digest=sha(g)
    file=D/(name+'.bank.jsonl')
    assert not file.exists()
    routes=['planB','seq']+(['par'] if name=='grqc' and b<=90 else [])
    seed=SEED
    # Ensure that the tiny native feasibility case includes at least one excess pair.
    # Retain all screened pre-gate banks. Selection uses pair cardinality, never runtime.
    with lock():
        while True:
            data,_=run(['build/planB','check',g,k,b,seed,8],8)
            gate=[json.loads(line) for line in data]
            assert [r['threads'] for r in gate]==[1,2,4,8]
            assert all(r['mismatches']==0 and r['sha256']==gate[0]['sha256'] for r in gate)
            choose=gate[0]['Q']>0 or name!='grqc'
            save(file,dict(dataset=name,k=k,graph_sha=digest,seed=seed,bank=b,gate=gate,chosen=choose))
            if choose:break
            seed+=1
            assert seed<SEED+500
        ref=gate[0]
        print('bank',name,'seed',seed,ref,flush=True)
    def invoke(mode,t,check):
        if mode=='planB':args=['build/planB','bench',g,k,b,seed,t]
        else:args=['build/bench',mode,g,k,b,seed,t,int(check)]
        data,dt=run(args,t)
        raw=json.loads(data[-1])
        assert raw['sha256']==ref['sha256'] and raw['B']==ref['B'] and raw['threads']==t
        if 'Q' in raw:assert raw['Q']==ref['Q']
        if mode!='planB':
            if check:assert raw['errors']==0 
            if bank_sha:assert raw['bank_sha256']==bank_sha
        return raw,dt
    bank_sha=None
    modes=['planB']
    for mode in routes[1:]:
        for t in (1,8):
            try:
                with lock():raw,_=invoke(mode,t,True)
                save(file,dict(gate=raw,route=mode))
                bank_sha=raw['bank_sha256']
                print(name,mode,t,'gate OK',flush=True)
            except Exception as exc:
                save(file,dict(verification_failure=repr(exc),route=mode,threads=t))
                if mode!='par': raise
                print(name,'native not scored:',repr(exc),flush=True)
                break
        else:
            modes.append(mode)
    for rep in range(REPS):
        for t in ((1,8) if rep%2==0 else (8,1)):
            with lock():
                for mode in modes[rep%len(modes):]+modes[:rep%len(modes)]:
                    raw,dt=invoke(mode,t,False)
                    save(file,dict(route=mode,rep=rep,wall_ns=dt,**raw))
                    print(name,mode,t,rep,round(dt/1e6,3),flush=True)
if __name__=='__main__':
    for i in range(1,len(sys.argv),3):main(sys.argv[i],int(sys.argv[i+1]),int(sys.argv[i+2]))
