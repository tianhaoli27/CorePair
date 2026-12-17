"""Fetch a pinned source once, normalize in a sealed memory file, then run the requested driver."""
import os, sys, pathlib, subprocess as sp, json, time, fcntl, hashlib, shutil
from guard import D,guard,mem
from small import build
def memfile(label):
 fd=os.memfd_create(label,os.MFD_CLOEXEC|os.MFD_ALLOW_SEALING)
 return fd,'/proc/%d/fd/%d'%(os.getpid(),fd)
def seal(fd):
 fcntl.fcntl(fd, getattr(fcntl, 'F_ADD_SEALS', 1033), 0x0f)  # Linux UAPI: write, shrink, grow, seal
def sha(p):
 with open(p,'rb') as fp:return hashlib.file_digest(fp,'sha256').hexdigest()
def main():
 name=sys.argv[1]
 assert name in ('directed','pokec','orkut')
 args=sys.argv[2:]
 if args and args[0]=='--':args=args[1:]
 data='pokec' if name=='directed' else name
 g=next(r for r in json.loads((D/'base/inputs/datasets.json').read_text()) if r['dataset']==data)
 job=pathlib.Path.cwd().name+'-'+name
 logdir=D/'checks/inputs';logdir.mkdir(exist_ok=True,parents=True)
 def status(**fields):
  row={'dataset':name,'epoch':time.time(),'caller':job,**fields}
  with (logdir/(job+'.jsonl')).open('a') as fp:fp.write(json.dumps(row)+'\n')
  print('input',json.dumps(fields),file=sys.stderr,flush=True)
 if not (D/'common/normalize').is_file():build()
 cache=D/'data'/g['source_name']
 if cache.is_file():
  raw=str(cache);rd=None
 else:
  rd,raw=memfile(name+'-compressed')
  for attempt in range(1,4):
   os.lseek(rd,0,0);os.ftruncate(rd,0)
   code=sp.run(['curl','-fLsS','--max-time','510','--connect-timeout','30','--output','-',g['url']],stdout=rd).returncode
   status(download=attempt,bytes=os.fstat(rd).st_size,code=code)
   if code==0 and sha(raw)==g['compressed_sha256']:break
  else:raise RuntimeError('download failed, refusing incomplete input')
  seal(rd)
 digest=sha(raw)
 assert digest==g['compressed_sha256']
 status(url=g['url'],source_sha256=digest)
 with (D/'common/large.lock').open('a') as li:
  fcntl.flock(li,fcntl.LOCK_EX)
  if name=='directed':
   file=raw
  else:
   ed,file=memfile('graph.u32')
   ident,ids=memfile('ids.u32')
   with (D/'common/bench.lock').open('a') as lk:
    fcntl.flock(lk,fcntl.LOCK_EX)
    if mem()[1]-mem()[0]*0.20 < (2200000 if name=='orkut' else 620000):raise MemoryError
    info=json.loads(sp.check_output(['taskset','-c','8' if 8 in os.sched_getaffinity(0) else str(max(os.sched_getaffinity(0))),D/'common/normalize',raw,file,ids,str(g['source_rows_cap'])]))
    if rd is not None:os.close(rd)
    seal(ed);seal(ident)
    digest=sha(file)
    assert digest==g['edge_file_sha256'] and sha(ids)==g['id_file_sha256'] and info['n']==g['vertices'] and info['m']==g['undirected_edges']
    os.close(ident)
    status(normalized_sha256=digest,id_sha256=g['id_file_sha256'],**info)
  env=dict(os.environ,GRAPH=file,GRAPH_SHA256=digest,PYTHONDONTWRITEBYTECODE='1')
  rc=guard(job,args,env)
  status(exit=rc)
  return rc
if __name__=='__main__':sys.exit(main())

