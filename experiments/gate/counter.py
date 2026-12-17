"""Analytical counterexample to using the count ceiling as a profit guarantee."""
from pathlib import Path
import csv,itertools,struct,subprocess,os,hashlib,json
def memory(data):
    fd=os.memfd_create('test');os.write(fd,data)
    return f'/proc/{os.getpid()}/fd/{fd}'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def check(length):
    n=length+3
    G={(a,b):1 for a,b in itertools.permutations(range(3),2)}
    for i in range(length):
        u=3+i
        G[u,3+(i+1)%length]=1
        G[u,0]=1
        G[u,1]=2
    arcs=sorted(G)
    g=memory(struct.pack('<II',n,len(G))+bytes(n*4)+b''.join(struct.pack('<III',u,v,G[u,v]) for u,v in arcs))
    w=memory(b''.join(struct.pack('<I',int(min(u,v)>=3))for u,v in arcs))
    sr,check=map(json.loads,subprocess.check_output(['build/check','public',g,str(n),'nested',w]).decode().splitlines())
    assert sr['mismatches']==0 and sr['single_exits']==length**2 and sr['true_excess_rows']==0
    assert check['group']==1 and sr['eligible_pairs']==length*(length-1)//2
    result={}; digests=[]
    for mode in ('NONE','BIT','GATE'):
        out=memory(b'')
        data=subprocess.check_output(['build/run',mode,g,str(n),'nested',w,out]).decode()
        row=next(csv.DictReader(data.splitlines()))
        result[mode]={k:int(v)for k,v in row.items() if not k.endswith('_ns')}
        assert result[mode]['classes']==result[mode]['active']==length
        assert result[mode]['keys']==0
        digests.append(sha(out))
    assert len(set(digests))==1 and result['GATE']['upper']==length-1 and result['GATE']['compact']==1
    print(json.dumps(dict(vertices=n,cycle=length,arcs=len(arcs),bank=length,graph_bytes_sha256=sha(g),weights_sha256=sha(w),expected_excess=0,synchronous=sr,methods=result,csv_sha256=digests[0]),sort_keys=True))
for length in (3,16,64):check(length)

