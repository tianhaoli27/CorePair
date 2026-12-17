from pathlib import Path as P
import sys,subprocess as sp,os,time,json,resource
R=P(__file__).resolve().parents[1]/'results/raw';B=P(os.environ['BIN'])
fields='m triangles core bank groups postings tests witnesses keys replay interacting excess total load enum compile select profile join replay_ms scans4 npoints points elapsed peak hash phash'.split()
cases=[(x,k,b) for x,k in [('amazon',4),('astro',4),('astro',6),('dblp',4)] for b in (32,512)]+[('@B64',4,0),('@B256',4,0),('@C64',4,0),('@C64',5,0)]
if os.getenv("EXT"):cases=[(x,k,m) for x,k,n in cases if n==32 for m in (8,4096)];os.environ["BANKSEED"]="19937"
r=(R/('C2.jsonl' if os.getenv('EXT') else 'C.jsonl')).open('w')
for g,k,b in cases:
 path=str(P(os.environ['NET'])/g/'graph.u32') if not g.startswith('@') else g
 skip=False
 for turn in range(3):
  opts=['factor','rollback','explicit','group','recompute']
  opts=opts[turn:]+opts[:turn]
  for mode in opts:
   if skip and mode=='recompute':continue
   c=['taskset','-c','2',str(B/'truss'),path,str(k),str(b),mode]
   t=time.perf_counter_ns();before=resource.getrusage(resource.RUSAGE_CHILDREN)
   try:
    pr=sp.run(c,capture_output=True,text=True,timeout=60)
    status=pr.returncode;st=pr.stdout.strip();err=pr.stderr
   except sp.TimeoutExpired:status=124;st='';err='60s timeout'
   wt=(time.perf_counter_ns()-t)/1e6;after=resource.getrusage(resource.RUSAGE_CHILDREN)
   cpu=(after.ru_utime+after.ru_stime-before.ru_utime-before.ru_stime)*1e3
   if not status:
    o=dict(zip(fields,st.split(','),strict=True));n=int(o['bank'])
    skip=(int(o['m'])+int(o['triangles']))*n*(n-1)//2>200000000
   r.write(json.dumps(dict(g=g,k=k,b=b,rep=turn,mode=mode,wall_ms=wt,cpu_ms=cpu,status=status,stdout=st,stderr=err))+'\n');r.flush()
   print(g,k,b,turn,mode,round(wt,1),status,err[:70],flush=True)
   if status not in (0,124):sys.exit(2)
