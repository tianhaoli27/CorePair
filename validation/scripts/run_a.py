from pathlib import Path as P
import subprocess as sp,os,time,sys,resource,json,random
B=P(os.environ['BIN']); R=P(__file__).resolve().parents[1]/'results/raw'
extra='ext' in sys.argv
f=(R/('A2.jsonl' if extra else 'A.jsonl')).open('w')
cases=[('cycle',512,2,0)]+[(g,n,k,b) for g,n,k in [('astro',18771,10),('amazon',334863,5),('epinions',131828,0)] for b in (24,2048)]+[('dblp',317080,113,0)]
if extra:cases=[('epinions',131828,0,-3),('astro',18771,50,0)]
for graph,n,k,b in cases:
 path=graph if graph=='cycle' else (str(P(os.environ['DATA'])/'epinions/graph.db') if k==0 else str(P(os.environ['NET'])/graph/'graph.u32'))
 for rep in range(3):
  methods=['implicit','lanes','frontier','implicit0','rollback'];methods=methods[2*rep:]+methods[:2*rep]
  for mode in methods:
    c=['taskset','-c','2',str(B/'transfer'),path,str(n),str(k),str(b),mode]
    t=time.perf_counter_ns();before=resource.getrusage(resource.RUSAGE_CHILDREN)
    try:
        pr=sp.run(c,timeout=60,capture_output=True,text=True)
        status=pr.returncode;st=pr.stdout.strip();err=pr.stderr
    except sp.TimeoutExpired:status=124;st='';err='60s timeout'
    wt=(time.perf_counter_ns()-t)/1e6;after=resource.getrusage(resource.RUSAGE_CHILDREN)
    cpu=(after.ru_utime+after.ru_stime-before.ru_utime-before.ru_stime)*1e3
    f.write(json.dumps(dict(g=graph,n=n,k=k,b=b,rep=rep,mode=mode,wall_ms=wt,cpu_ms=cpu,status=status,stdout=st,stderr=err))+'\n');f.flush()
    print(graph,k,b,rep,mode,round(wt,2),status,err[:60],flush=True)
    if status not in (0,124):sys.exit(2)
