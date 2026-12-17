#!/usr/bin/env python3
import os,sys,time,resource,subprocess as sp,fcntl,pathlib,json,hashlib,statistics
P=pathlib.Path
os.chdir(P(__file__).resolve().parent)
os.sched_setaffinity(0,{0})
soft,hard=resource.getrlimit(resource.RLIMIT_AS)
soft=min(soft,2*1024**3) if soft>0 else 2*1024**3
resource.setrlimit(resource.RLIMIT_AS,(soft,hard))
def sha(path):
 return hashlib.sha256(P(path).read_bytes()).hexdigest()
sets={'grqc':4,'amazon':5,'dblp':5,'astro':7}
small=sys.argv[1]=='small'
v='v2' if small else sys.argv[1]
assert v in ('v1','v2')
profile=v=='v1'
record=P('logs/small.jsonl' if small else 'logs/profile.jsonl' if profile else 'logs/measure.jsonl')
assert not record.exists(),record
def execute(cmd,timeout=90):
 before=time.perf_counter_ns()
 p=sp.Popen(cmd,stdout=sp.PIPE,stderr=sp.PIPE)
 try:out,err=p.communicate(timeout=timeout)
 except sp.TimeoutExpired:
  p.kill();p.wait();raise
 elapsed=(time.perf_counter_ns()-before)/1e6
 if p.returncode:raise ValueError(p.returncode,err)
 return elapsed,json.loads(out)
def emit(row):
 with record.open('a') as f:f.write(json.dumps(row,separators=(',',':'))+'\n')
def job(graph,k,b,methods,n,lock):
 path='../data/'+graph+'.u32';oracle=json.loads(P('logs/oracle-'+v+'-'+graph+'.json').read_text());assert oracle['errors']==0 and oracle['k']==k and oracle['pairs']==130816
 if not profile:
  checks={}
  for name in methods:
   if name=="factor":continue
   cmd=['./v2',path,str(k),str(b),name]
   # Untimed preflight reproduces the entire original unit ledger and checks counts.
   env={**os.environ,'CHECK':'1'}
   t=sp.run(cmd,capture_output=True,timeout=90,env=env)
   assert t.returncode==0,(cmd,t.stderr)
   fields=t.stdout.decode().strip().split()
   assert fields[-1]=='exact'
   with open('logs/small-checks.txt' if small else 'logs/checks.txt','a') as f:f.write(' '.join(fields)+'\n')
   checks[name]=fields[4:6]
  checks["factor"]=checks["compact"]
  assert len(set(tuple(x) for x in checks.values()))==1
 reference=None
 for trial in range(n):
  if not profile and not small:
   fcntl.flock(lock,fcntl.LOCK_UN);fcntl.flock(lock,fcntl.LOCK_EX)
  for pos in range(len(methods)):
   mode=methods[(pos+trial)%len(methods)]
   row=dict(graph=graph,trial=trial,pos=pos,want=b,v=v,mode=mode)
   cmd=['./'+v,path,str(k),str(b),mode]
   row['epoch_ns']=time.time_ns()
   try:elapsed,obj=execute(cmd)
   except Exception as err:
    emit({**row,'status':'failed','detail':str(err)});raise
   row.update(obj);row['end_ns']=time.time_ns()
   row.update(wall_ms=elapsed,status='ok')
   if small:
    o=json.loads(P('logs/oracle-v2-grqc.json' if b==512 else f'logs/oracle-small-{b}.json').read_text())
    assert (row['bank_sha'],row['ledger_sha'],row['Q'],row['B'])==(o['bank_sha'],o['ledger_sha'][0],o['Q'],o['B'])
   if b==512:assert [row['bank_sha'],row['ledger_sha']]==[oracle['bank_sha'],oracle['ledger_sha'][0]]
   if not profile:assert [row['bank_sha'],row['ledger_sha']]==checks[mode]
   key=(row['bank_sha'],row['ledger_sha'],row['Q'],row['B'])
   if reference is None:reference=key
   assert key==reference
   emit(row)
   print(graph,k,b,mode,trial,round(row['wall_ms'],2),round(row['kernel_ms'],2),row['Q'],row['B'],row['K'],flush=True)
assert json.loads(P('logs/atlas-'+v+'.json').read_text())['errors']==0
for x in sets:assert sha('../data/'+x+'.u32')==json.loads(P('../checks/sources.json').read_text())[x]['sha256']
if small:
 sets={'grqc':4}
 for size in (64,128,512):
  proof=P('logs/oracle-v2-grqc.json' if size==512 else f'logs/oracle-small-{size}.json')
  o=json.loads(proof.read_text())
  assert o['bank']==size and o['k']==4 and not o['errors']
for b in ([64,128,512] if small else [0] if profile else [2048,0]):
 for graph,k in sets.items():
  modes=['factor'] if profile else (['factor','compact','tight','rollback'] if b or graph=='grqc' else ['factor','compact'])
  with open('../common/bench.lock','a+') as lock:
   fcntl.flock(lock,fcntl.LOCK_EX)
   job(graph,k,b,modes,3 if profile else 4,lock)

