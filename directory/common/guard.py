"""Run one job under a per-process address-space ceiling and a sampled process-tree guard."""
import os,time,subprocess as sp,sys,json,pathlib,resource,re,signal
D=pathlib.Path(__file__).absolute().parents[1]
def mem():
 d={s.split(':')[0]:int(s.split()[1]) for s in open('/proc/meminfo') if s.startswith(('MemTotal:','MemAvailable:'))}
 return d['MemTotal'],d['MemAvailable']
def usage(pid):
 # All descendants stay in the driver's private session.
 total=0
 for item in os.listdir('/proc'):
  if not item.isdigit():continue
  try:
   fields=open('/proc/'+item+'/stat').read().rsplit(')',1)[1].split()
   if int(fields[3])!=pid: continue
   total+=int(open('/proc/'+item+'/statm').read().split()[1])
  except (OSError,IndexError,ValueError):pass
 return total*os.sysconf('SC_PAGE_SIZE')//1024
def guard(tag,cmd,env=None):
 assert re.fullmatch('[A-Za-z0-9_.-]+',tag)
 total,avail=mem()
 cap=int(min(.72*avail,avail-.26*total))-32768
 if cap<131072:raise MemoryError('insufficient headroom')
 start=time.time()
 def limits():
  os.setsid()
  resource.setrlimit(resource.RLIMIT_AS,(cap*1024,cap*1024))
  resource.setrlimit(resource.RLIMIT_CORE,(0,0))
 d=dict(method="session",label=tag,cwd=pathlib.Path.cwd().name,epoch=start,total_kib=total,start_free_kib=avail,as_limit_kib=cap,affinity=sorted(os.sched_getaffinity(0)),sample_interval_ms=50)
 outdir=D/'checks'/'guard';outdir.mkdir(exist_ok=True,parents=True)
 high=0;low=avail;n=0;reason=''
 job=sp.Popen(cmd,env=env,preexec_fn=limits)
 try:
  while job.poll() is None:
   used=usage(job.pid);free=mem()[1]
   n+=1;high=max(high,used);low=min(low,free)
   if used>=cap or free<=total*.26+16384:
    reason='tree RSS' if used>=cap else 'available memory floor'
    os.killpg(job.pid,signal.SIGKILL)
    job.wait()
    break
   time.sleep(.05)
 except BaseException:
  if job.poll() is None:os.killpg(job.pid,signal.SIGKILL);job.wait()
  raise
 finally:
  d.update(end=time.time(),samples=n,max_sampled_tree_kib=high,min_available_kib=low,max_child_rss_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,stop=reason,exit=job.returncode)
  with (outdir/(tag+'.jsonl')).open('a') as f:f.write(json.dumps(d)+'\n')
 if reason: print('Guard halted:',reason,file=sys.stderr)
 return job.returncode
if __name__=='__main__':
 cmd=sys.argv[2:];cmd=cmd[1:] if cmd[0]=='--' else cmd
 sys.exit(guard(sys.argv[1],cmd))

