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
 f.write(json.dumps(dict(g=g,k=k,b=b,rep=i,mode=m,cmd=' '.join(cmd),status=pr.returncode,wall_ms=w,cpu_ms=cpu,stdout=pr.stdout.strip(),stderr=pr.stderr))+'\n');f.flush();print(g,k,b,i,m,w,flush=True);pr.check_returncode()
def path(g):return str(P(os.environ['NET'])/g/'graph.u32')
if 'C' in sys.argv:
 f=(R/'C3.jsonl').open('w')
 for g,k in [('amazon',4),('astro',4),('astro',6),('dblp',4)]:
  for b in [512,4096]:
   os.environ['BANKSEED']='19937' if b==4096 else '7117'
   for i in range(3):
    modes=['fast','explicit','factor']
    for m in modes[i:]+modes[:i]:run(f,'truss',g,k,b,i,m,[path(g),str(k),str(b),m])
if 'R' in sys.argv:
 f=(R/'R.jsonl').open('w')
 for g,k in [('amazon',4),('astro',4),('astro',6),('dblp',4)]:
  for i in range(4):
   modes=['exkeep','fanew','fakeep','exnew']
   for m in modes[i:]+modes[:i]:run(f,'reuse',g,k,4096,i,m,[path(g),str(k),'4096',m])
if 'B' in sys.argv:
 f=(R/'B2.jsonl').open('a' if 'LJ' in sys.argv else 'w')
 for g,k in [('astro',10),('amazon',5),('dblp',10),('pokec',8),('pokec',24),('livejournal',8)]:
  if 'LJ' in sys.argv and g!='livejournal':continue
  for i in range(3):
   modes=['exact','census','seedonly']
   for m in modes[i:]+modes[:i]:run(f,'sig',g,k,0,i,m,[path(g),str(k),str(i),m])

