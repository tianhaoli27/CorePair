"""Hold checked graph inputs in sealed anonymous files for the two measurements."""
import sys,os,fcntl,time,hashlib,subprocess as sp,json
from pathlib import Path as P
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def fnew(name):
 fd=os.memfd_create(name,os.MFD_CLOEXEC|os.MFD_ALLOW_SEALING)
 return fd,f'/proc/{os.getpid()}/fd/{fd}'
def main():
 os.sched_setaffinity(0,{max(os.sched_getaffinity(0))})
 paths=[]
 try:
  for k,g in json.load(open('common/sources.json')).items():
   if sys.argv[1]=='release' and k!='amazon':continue
   a,raw=fnew('input')
   for _ in range(3):
    os.ftruncate(a,0);os.lseek(a,0,0)
    if not sp.run(['curl','--max-time','180','-fsSL',g['url']],stdout=a).returncode and sha(raw)==g['compressed_sha256']:break
   else: raise IOError(k)
   b,edges=fnew(k);c,ids=fnew('nodes')
   stats=json.loads(sp.check_output(['build/normalize',raw,edges,ids,str(g['rows'])]))
   assert sha(edges)==g['sha256'] and sha(ids)==g['ids'] and stats['m']==g['m'] and stats['n']==g['n']
   fcntl.fcntl(b,1033,15);os.close(c);os.close(a)
   p=P('inputs')/(k+'.u32');p.unlink(missing_ok=True);p.symlink_to(edges);paths.append(p)
   print(json.dumps(dict(name=k,sha=sha(edges),source= g['compressed_sha256'],ids=g['ids'],**stats)),flush=True)
  sp.run(['taskset','-c','0','python3',*sys.argv[2:]],check=True)
 finally:
  for p in paths:p.unlink(missing_ok=True)
if __name__=='__main__':main()
