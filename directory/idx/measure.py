from runner import *
import struct
sp.run(['sha256sum','-c','--quiet','checks/readers.sha256'],check=True)
assert load('checks/atlas.json')['errors']==0
modes=['standard','direct']
def answer(mode,where,receipt,timed):
    t=P('logs')/(receipt['case']+'.trace')
    o=receipt['oracle']
    out,err,cl=job(['build/session',mode,where,t,o['singletons']],timed=timed)
    values=json.loads(out)
    assert not err and same(values)==same(o)
    assert len(values['ns'])==4096
    return {**values,**cl}
def check_publication(mode,target,build,receipt,pin):
    verify_writer(build,pin)
    if mode=='standard':
        sizes,hashes=arrays(target,pin)
        assert hashes==receipt['arrays'] and sizes==receipt['raw_sizes']
    else:
        assert sha(target)==build['body_sha']==receipt['compact_sha']
        assert target.stat().st_size==receipt['compact_bytes']
info={}
for name,k in cases:
    key=name+str(k)
    receipt=load('checks/'+key+'.json')
    assert receipt['oracle']['errors']==0 and receipt['packed_sha']==receipt['compact_sha']
    assert all(sha('build/'+path)==h for path,h in receipt['programs'].items())
    assert receipt['trace_sha']==sha('logs/'+key+'.trace')
    pin=load(ps/(key+'.manifest.json'))
    assert sha('inputs/'+name+'.u32')==receipt['graph_sha']
    info[key]=(receipt,pin)
dest=P('logs/sessions.jsonl')
assert not dest.exists()
for name,k in cases:
    key=name+str(k);receipt,pin=info[key]
    with files() as (original,compact,packed):
        for mode,target in zip(modes,[original,compact]):
            b=emit('inputs/'+name+'.u32',k,mode,target)
            check_publication(mode,target,b,receipt,pin)
            v=answer(mode,target,receipt,False)
            log('checks/session-checks.jsonl',dict(case=key,mode=mode,answers=same(v),points=len(v['ns']),validated_ns=time.time_ns()))
    print('consumer passed',key,flush=True)
for turn in range(4):
    for slot,(name,k) in enumerate(cases[turn:]+cases[:turn]):
        key=name+str(k);receipt,pin=info[key]
        order=modes[::-1] if (cases.index((name,k))+(turn in (1,2)))%2 else modes
        with files() as (original,compact,packed):
            targets=dict(zip(modes,[original,compact]))
            for idx,mode in enumerate(order):
                target=targets[mode]
                build=emit('inputs/'+name+'.u32',k,mode,target,True)
                sessions=[answer(mode,target,receipt,True) for _ in range(4)]
                check_publication(mode,target,build,receipt,pin)
                payload=[]
                for one in sessions:payload.extend(one.pop('ns'))
                fname='times-%s-%d-%s.u32.gz'%(key,turn,mode)
                data=P('logs')/fname
                data.write_bytes(gzip.compress(struct.pack('<%dI'%len(payload),*payload),mtime=0))
                log(dest,dict(case=key,turn=turn,slot=slot,position=idx,mode=mode,seed=seed,profile=build,sessions=sessions,
                     raw=fname,sha=sha(data),trace_sha=receipt['trace_sha'],cpu=0))
                print(key,turn,mode,'build ms',round(build['wall_ns']/1e6,2),flush=True)
sp.run(['sha256sum','-c','--quiet','checks/readers.sha256'],check=True)

