#!/usr/bin/env python3
"""Time fresh workers only after the independent test and three matching full exports."""
from pathlib import Path as P
import os,json,time,hashlib,fcntl,subprocess as sp,sys,resource,contextlib
os.chdir(P(__file__).resolve().parent)
def sha(path):
 with open(path,'rb') as file:return hashlib.file_digest(file,'sha256').hexdigest()
assert json.loads(P('logs/blocks/recount.jsonl').read_text().strip().splitlines()[-1])['status']=='PASS'
assert sha('blocks.cpp') in P('logs/blocks/recount.log').read_text()
sp.run(['sha256sum','-c','--quiet','logs/blocks/compiled.sha256'],check=True)
sources=json.loads(P('../checks/sources.json').read_text())
ds={r['name']:r for r in map(json.loads,open('logs/directed.jsonl'))}
suite=[('family','clique'+str(x),x,0) for x in (16,32,64,128)]+[
 ('core','star:16',2,0),('core','star:64',2,0),('core','star:128',2,0),
 ('core','grqc',8,0),('core','astro',50,0),('core','amazon',5,2048),('core','dblp',10,0),('core','amazon',5,0),
 ('views','alpha',0,0),('views','otc',0,0),('views','epinions',0,2048),('views','epinions',0,0),
 ('truss','grqc',4,2048),('truss','grqc',4,0),('truss','astro',7,2048),('truss','amazon',5,2048),
 ('truss','amazon',5,0),('truss','astro',7,0)]
suite=[r for r in suite if (r[0]=='family' and r[2]>=32) or r[1] in ('astro','dblp','grqc','amazon','star:128') and r[0]=='core' and r[3]==0]
if len(sys.argv)>1:suite=suite[int(sys.argv[1]):]
def log(file,rec):
 with open('logs/blocks/'+file+'.jsonl','a') as fp:print(json.dumps(rec,separators=(',',':')),file=fp)
@contextlib.contextmanager
def bench():
 with open('../common/bench.lock','a') as l:
  fcntl.flock(l,fcntl.LOCK_EX)
  yield
os.sched_setaffinity(0,{0})
for kind,name,k,b in suite:
 path=name
 if name in ds:
  k=ds[name]['n'];path='tmp/'+name+'.db';assert sha(path)==ds[name]['graph_sha256']
 elif name in sources:
  path='../data/'+name+'.u32';assert sha(path)==sources[name]['sha256']
 key=kind+'-'+name.replace(':','')+'-'+str(b)
 file=P('logs/blocks/'+key+'.jsonl')
 assert not file.exists()
 select='tmp/blocks-'+kind
 stamp=dict(key=key,engine=kind,graph=name,karg=k,want=b,seed=7117,cpu=0,binary_sha=sha(select))
 def cmd(j):return [select,path,str(k),str(b),str(j)]
 expected={}
 def logical(r):return [r[c] for c in ('bank','bank_sha','sha','Q','B','M','extra_rows','hidden')]
 with bench():
  for j in [0,1,2]:
   fd=os.memfd_create('answer')
   try:
    a=sp.check_output(cmd(j)+['/proc/%s/fd/%s'%(os.getpid(),fd)],timeout=110)
    obj=json.loads(a)
    with open('/proc/%s/fd/%s'%(os.getpid(),fd),'rb') as fp:content=fp.read()
    assert hashlib.sha256(content).hexdigest()==obj['sha']
    if j==0:base=content;ref=logical(obj)
    assert base==content and logical(obj)==ref,(key,j,obj,ref)
    assert obj['B']>=obj['Q']>=obj['K']
    if j==1:assert obj['Q']==obj['K']
    if kind=="family":
     total=k*(k-1)//2
     assert obj["Q"]==total and obj["B"]==total*(k+1) and obj["M"]==0 and obj["K"]==(total if j==1 else 1)
     import array
     assert content==array.array('Q',[0]*(2*k+3)+[total]+[0]*(k+2)+[total]*k).tobytes()
    if name.startswith('star:'):
     size=int(name.split(':')[1]);assert obj['Q']==size**2 and obj['B']==size**3 and obj['M']==2*size*(size-1)
    expected[j]={f:v for f,v in obj.items() if not f.endswith('_ns') and f!='rss_kib'}
   finally:os.close(fd)
  del base,content
  log(key,{**stamp,'entry':'check','expected':expected,'status':'byte-identical','end_ns':time.time_ns()})
 print('passed',key,ref[0],ref[3:6],flush=True)
 n=6 if name.startswith('star:') or name in ('alpha','otc','grqc') else 3
 for r in range(n):
  order=[0,1,2] if r<3 else [2,1,0]
  shift=r%3;order=order[shift:]+order[:shift]
  with bench():
   for j in order:
    epoch=time.time_ns();start=time.perf_counter_ns()
    a=sp.run(cmd(j),capture_output=True,timeout=110)
    wall=time.perf_counter_ns()-start
    if a.returncode:
     log('interrupts',{**stamp,'mode':j,'epoch_ns':epoch,'rep':r,'wall_ns':wall,'stderr':a.stderr.decode(),'exit':a.returncode})
     raise RuntimeError((key,j,a.stderr[:500]))
    obj=json.loads(a.stdout)
    assert all(obj[f]==v for f,v in expected[j].items())
    log(key,{**stamp,'entry':'timed','epoch_ns':epoch,'wall_ns':wall,'rep':r,'mode':j,'order':order,**obj})
 print('measured',key,n,flush=True)
