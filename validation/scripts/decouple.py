from pathlib import Path as P
import time,itertools,subprocess as sp,resource,random,os,json
R=P(__file__).resolve().parents[1]/'results/raw'
import sys
extra='extra' in sys.argv
D=R/('D2.jsonl' if extra else 'D.jsonl')
rng=random.Random(62819)
cases=[('astro',50,'all'),('astro',10,'2048'),('dblp',113,'128'),('dblp',10,'active'),('amazon',5,'mix')]
if extra:cases=[('dblp',10,'focus'),('amazon',5,'focalmix')]
with D.open('w') as f:
 for g,k,bank in cases:
  for i in range(-1,5):
   cells=[('ref','E','X')] if i<0 else list(itertools.product('CW','EJ',['P','C0','F','S','G','X']))
   rng.shuffle(cells)
   for rep,exe,rule in cells:
    cmd=['taskset','-c','2',str(P(os.environ['BIN'])/('decouple2' if extra else 'decouple')),str(P(os.environ['NET'])/g/'graph.u32'),str(k),bank,rep,exe,rule]
    u=resource.getrusage(resource.RUSAGE_CHILDREN);t=time.perf_counter()
    try:
     p=sp.run(cmd,capture_output=True,text=True,timeout=45)
     out=p.stdout.strip();err=p.stderr;status=p.returncode
    except sp.TimeoutExpired:out='';err='timeout at 45s';status=124
    ms=1000*(time.perf_counter()-t);v=resource.getrusage(resource.RUSAGE_CHILDREN)
    cpu=1000*(v.ru_stime+v.ru_utime-u.ru_stime-u.ru_utime)
    f.write(json.dumps(dict(g=g,k=k,bank=bank,block=i,rep=rep,exe=exe,rule=rule,cmd=' '.join(cmd),status=status,stdout=out,stderr=err,wall_ms=ms,cpu_ms=cpu))+'\n');f.flush()
    print(g,k,bank,i,rep,exe,rule,status,round(ms,2),flush=True)
    if status==124:continue
    assert status==0,err
    if i<0:h,q,r,dh=out.split(',')
    else:
     z=out.split(',')
     assert (z[19],z[14],z[20])==(h,q,dh),(z,h,q,r,dh)
     if rule=='X':assert r==z[9]

