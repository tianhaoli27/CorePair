"""Secondary post-hoc paired checks. Separate campaign. Never merge cells."""
import os,time,sys,resource,subprocess,json
from pathlib import Path as P
R=P(__file__).resolve().parents[1]/'results/raw'
B=P(os.environ['BIN'])
def run(f,kind,g,k,b,i,m,args):
 cmd=['taskset','-c','2',str(B/kind)]+args
 u=resource.getrusage(resource.RUSAGE_CHILDREN);t=time.perf_counter()
 pr=subprocess.run(cmd,capture_output=True,text=True)
 w=(time.perf_counter()-t)*1000;v=resource.getrusage(resource.RUSAGE_CHILDREN)
 cpu=(v.ru_stime+v.ru_utime-u.ru_stime-u.ru_utime)*1000
 f.write(json.dumps(dict(g=g,k=k,b=b,rep=i,mode=m,cmd=' '.join(cmd).replace(str(B),'$BIN').replace(str(P(os.environ['NET'])),'$NET'),status=pr.returncode,wall_ms=w,cpu_ms=cpu,stdout=pr.stdout.strip(),stderr=pr.stderr))+'\n');f.flush();print(g,k,b,i,m,w,flush=True);pr.check_returncode()
def path(g):return str(P(os.environ['NET'])/g/'graph.u32')
