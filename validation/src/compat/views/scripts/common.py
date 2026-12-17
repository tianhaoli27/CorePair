"""One wait4 receipt per process. All paths are relative to this isolated experiment."""
import csv,hashlib,io,json,os,resource,subprocess,tempfile,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
os.chdir(ROOT)
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def log(path,x):
    with Path(path).open('a') as f:f.write(json.dumps(x,separators=(',',':'),ensure_ascii=False)+'\n')
def run(cmd,file,cpu,cap_s=0,cap_mb=0,allow=False,**tags):
    cmd=list(map(str,cmd))
    def setup():
        os.sched_setaffinity(0,{cpu})
        if cap_s:resource.setrlimit(resource.RLIMIT_CPU,(cap_s,cap_s+1))
        if cap_mb:resource.setrlimit(resource.RLIMIT_AS,(cap_mb*2**20,cap_mb*2**20))
        resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    with tempfile.TemporaryFile() as so,tempfile.TemporaryFile() as se:
        start=time.perf_counter_ns();p=subprocess.Popen(cmd,stdout=so,stderr=se,preexec_fn=setup,env={**os.environ,'OMP_NUM_THREADS':'1'})
        _,status,ru=os.wait4(p.pid,0);wall=time.perf_counter_ns()-start;p.returncode=os.waitstatus_to_exitcode(status)
        so.seek(0);se.seek(0);txt=so.read().decode(errors='replace');err=se.read().decode(errors='replace')
    rec=dict(**tags,cmd=cmd,cpu=cpu,exit=p.returncode,wall_ns=wall,rss_kib=ru.ru_maxrss,utime=ru.ru_utime,stime=ru.ru_stime,cpu_limit_s=cap_s,as_limit_mib=cap_mb,stdout=txt,stderr=err)
    log(file,rec)
    if p.returncode and not allow:raise RuntimeError((cmd,err,p.returncode))
    return rec
def metrics(r):return list(csv.DictReader(io.StringIO(r['stdout'])))
def data(g):return Path('work/data')/g
def info(g):
    d=data(g)
    if (d/'graph.db').exists():
        import struct
        with (d/'graph.db').open('rb') as f:return (*struct.unpack('<II',f.read(8)),d/'graph.db')
    n={'karate':34,'grqc':5241,'astro':18771,'dblp':317080,'amazon':334863}[g];p=d/'graph.u32';return n,p.stat().st_size//8,p
def exe(g,v,mode,w,prefix='-',idx='-'):
    n,m,f=info(g);ex={'ROLE':'role','IMPLICIT0':'plain','WIDTH':'width','A':'native','B':'native','C':'native','GS':'gs'}.get(mode,'engine')
    return ['work/bin/'+ex,mode,str(f),str(n),v,str(idx),str(prefix),*list(map(str,w))]
