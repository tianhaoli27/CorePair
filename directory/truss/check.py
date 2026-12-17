import json,hashlib,os,subprocess as sp,time
from pathlib import Path as P
assert os.sched_getaffinity(0)=={0}
assert json.load(open('checks/truss.json'))['errors']==0
assert json.loads(P('checks/recount.jsonl').read_text().splitlines()[-1])['status']=='PASS'
g='inputs/amazon.u32'
oracle=sp.check_output(['build/atlas',g,'5','512','oracle'])
assert json.loads(oracle)==json.load(open('truss/oracle.json'))
P('checks/amazon-oracle.json').write_bytes(oracle)
ref=json.loads(open('truss/truss-amazon-2048.jsonl').readline())['expected']
names='wall_ns cpu_ns delay_ns slices minor major user_us sys_us voluntary involuntary heap allocated mapped'.split()
def probe(mode,gate):
 cmd=['build/probe',g,'5','2048',str(mode)]
 if gate: 
  f=os.memfd_create('ledger');cmd.append(f'/proc/{os.getpid()}/fd/{f}')
 t=sp.run(cmd,check=True,capture_output=True)
 a=json.loads(t.stdout)
 assert all(a[k]==v for k,v in ref[str(mode)].items())
 if gate:
  b=P(cmd[-1]).read_bytes();os.close(f)
  assert hashlib.sha256(b).hexdigest()==a['sha']
  return b
 v=[list(map(int,s.split())) for s in t.stderr.decode().splitlines()]
 assert len(v)==5 and all(len(z)==len(names) for z in v)
 return dict(mode=mode,phases=['after_compute','after_engine_or_model','before_adj','after_adj','after_graph'],snapshots=[dict(zip(names,s)) for s in v],**a)
assert probe(0,True)==probe(1,True)==probe(2,True)
P('checks/diag-gate.json').write_text(json.dumps(dict(sha=ref['0']['sha'],bank=ref['0']['bank_sha'],matching_paths=3)))
with open('logs/heap.jsonl' if os.getenv('HEAP_COUNTS') else 'logs/diag.jsonl','x') as f:
 for j in range(6):
  for m in ([0,2] if j%2==0 else [2,0]):
   x=probe(m,False)
   print(json.dumps(dict(probe=j,**x)),file=f,flush=True)
   print(m,round(x['release_ns']/1e6,2),flush=True)

