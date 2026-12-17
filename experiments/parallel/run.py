#!/usr/bin/env python3
"""Guarded full-bank checks, then interleaved fresh processes."""
import os,sys,time,json,subprocess,fcntl,hashlib,resource,statistics,contextlib
from pathlib import Path
RUN=Path(__file__).absolute().parent
os.chdir(RUN)
os.environ.update(TMPDIR=str(RUN),OMP_DYNAMIC='false',OMP_WAIT_POLICY='PASSIVE',OMP_PROC_BIND='false',MALLOC_ARENA_MAX='10')
seed=7117
threads=[1,2,4,8]
truth={('pokec',8):(980916,20181409,1978517,2446422),
       ('pokec',24):(394640,11722411,17094172,42495471),
       ('orkut',8):(2767105,116065583,1479233,1571276),
       ('amazon',5):(57499,208384,630799,3678352),
       ('astro',10):(8177,158774,30545,43405),
       ('dblp',10):(17849,180276,507447,1528781)}
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
@contextlib.contextmanager
def exclusive():
 with open('../common/bench.lock','a') as f:
  fcntl.flock(f,fcntl.LOCK_EX)
  try:yield
  finally:fcntl.flock(f,fcntl.LOCK_UN)
def execute(cmd):
 # This worker writes a single small JSON object, less than the pipe capacity.
 stamp=time.time_ns();start=time.perf_counter_ns()
 p=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=None)
 pid,status,usage=os.wait4(p.pid,0)
 end=time.perf_counter_ns()
 p.returncode=os.waitstatus_to_exitcode(status)
 log=p.stdout.read().decode()
 if p.returncode:raise RuntimeError((cmd,p.returncode,log))
 row=json.loads(log)
 return {**row,'pid':pid,'start_ns':stamp,'wall_ns':end-start,'peak_kib':usage.ru_maxrss,
  'utime':usage.ru_utime,'stime':usage.ru_stime,'nvcsw':usage.ru_nvcsw,'nivcsw':usage.ru_nivcsw}
def run(dataset,variant,repeats):
 root=Path(variant);root.mkdir(exist_ok=True)
 expected={d['dataset']:d['edge_file_sha256'] for d in json.loads(Path('../base/inputs/datasets.json').read_text())}
 graph=os.environ.get('GRAPH',f'../data/{dataset}.u32')
 gate=root/'gate.sha256'
 subprocess.run(['sha256sum','-c','--quiet',str(gate)],check=True)
 assert [json.loads(x)['threads'] for x in (root/'atlas.jsonl').read_text().splitlines()]==threads
 receipt={'graph':dataset,'graph_sha256':sha(graph),'binary_sha256':sha('cpomp'),'source_sha256':sha('cpomp.cpp'),'revision':variant}
 assert receipt['graph_sha256']==expected[dataset]
 for ds,k in truth:
  if ds!=dataset:continue
  check_path=root/f'{ds}-{k}.check.jsonl'
  res=root/f'{ds}-{k}.timed.jsonl'
  print('begin',ds,k,flush=True)
  command=[graph,str(k),'0',str(seed)]
  with exclusive():
   data=subprocess.check_output(['./cpomp','check',*command,'8'],text=True)
  refs=[json.loads(line) for line in data.splitlines()]
  with check_path.open('x') as fp:
   for r in refs:fp.write(json.dumps(dict(**r,**receipt,k=k))+'\n')
  assert [r['threads'] for r in refs]==threads
  assert len({r['sha256']for r in refs})==1
  assert all((r['rows'],r['core_edges'],r['Q'],r['B'])==truth[ds,k] and r['mismatches']==0 for r in refs)
  records=json.loads(Path('../checks/packed-ledgers.json').read_text())
  known=next(x for x in records if x["graph"]==ds and x["k"]==k)
  assert refs[0]["sha256"]==known["ordered_binary_sha256"]
  print('gate pass' ,ds,k,refs[0],flush=True)
  with res.open('x') as fp:
   for rep in range(repeats):
    order=[1,2,4,8]
    q=rep%4
    order=order[q:]+order[:q]
    if ds in ('pokec','orkut'):order.insert([0,2,4,1][q],'pinned')
    with exclusive():
     for item in order:
      mode,nt=('pinned',1) if item=='pinned' else ('bench',item)
      assert sha('cpomp')==receipt['binary_sha256']
      stats=execute(['./cpomp',mode,*command,str(nt)])
      r={**receipt,**stats,'trial':rep+1,'order':order,'cpu':list(range(nt))}
      assert (r['core_n'],r['core_m'],r['Q'],r['B'])==truth[ds,k]
      assert all(r[key]==refs[0][key] for key in ('sha256','K','fnv'))
      fp.write(json.dumps(r)+'\n');fp.flush()
      print(variant,ds,k,rep+1,item,'kernel_ms',round(r['kernel_s']*1e3,3),'wall_ms',round(r['wall_ns']/1e6,3),'MiB',round(r['peak_kib']/1024,1),flush=True)
if __name__=='__main__':run(sys.argv[1],sys.argv[2] if len(sys.argv)>2 else 'v2',int(sys.argv[3]) if len(sys.argv)>3 else 4)

