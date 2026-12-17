"""Record the instant each fully fingerprinted response reaches the client, then the process exit."""
import csv,io,json,os,random,subprocess,tempfile,time
import numpy as np
from common import *
PCTS=[1,5,10,25,.5,2,10,5,25,2,10,.5,5,2,10,100]
def main():
    cpu=1;path=Path('results/sessions.jsonl')
    for g in ['otc','epinions']:
        n,m,raw=info(g);pols=[];out=Path('work/policies')/(g+'-sessions');out.mkdir(exist_ok=True)
        for i,pct in enumerate(PCTS):
            rng=np.random.Generator(np.random.PCG64(7117+i));k=max(1,int(m*pct/100))
            ids=rng.choice(m,k,replace=False);w=np.zeros(m,dtype='<u4');w[ids]=rng.integers(1,65537,size=k,dtype=np.uint32);w[ids[::31]]=4294967295
            wp=out/f'w{i:02d}.w';w.tofile(wp);pols.append(wp)
        modes=['ROLE','IMPLICIT','SAVE-IMPLICIT'];random.Random(7117).shuffle(modes)
        refs={}
        for rep in range(8):
            for order,mode in enumerate(modes[rep%3:]+modes[:rep%3]):
                prefix=out/'export-' if rep==0 else '-';idx=Path('work')/(g+'-session.idx')
                cmd=['stdbuf','-oL',*exe(g,'nested',mode,pols,prefix,idx)]
                stamp=[]
                with tempfile.TemporaryFile() as err:
                    ts=time.perf_counter_ns();p=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=err,text=True,preexec_fn=lambda:os.sched_setaffinity(0,{cpu}))
                    header=p.stdout.readline().strip();hdr_at=time.perf_counter_ns()-ts
                    for s in p.stdout:
                        at=time.perf_counter_ns()-ts;r=next(csv.DictReader([header,s]));stamp.append(dict(at_ns=at,**r))
                    _,status,ru=os.wait4(p.pid,0);total=time.perf_counter_ns()-ts;p.returncode=os.waitstatus_to_exitcode(status);err.seek(0);em=err.read().decode()
                log(path,dict(graph=g,mode=mode,rep=rep,order=order,cpu=cpu,cmd=cmd,exit=p.returncode,header_ns=hdr_at,wall_ns=total,rss_kib=ru.ru_maxrss,responses=stamp,stderr=em))
                if p.returncode or len(stamp)!=16:raise RuntimeError((cmd,em,len(stamp)))
                for i,r in enumerate(stamp):
                    cur=(r['rows'],r['fingerprint'])
                    if refs.setdefault(i,cur)!=cur:raise ValueError((g,i,mode))
                    if rep==0:
                        file=out/f'export-{i}.csv';h=sha(file)
                        if refs.setdefault(('bytes',i),h)!=h:raise ValueError('session oracle bytes')
                        log('results/session-checks.jsonl',dict(graph=g,mode=mode,i=i+1,bank_fraction=PCTS[i]/100,policy_sha256=sha(pols[i]),rows=r['rows'],ledger_sha256=h))
                        file.unlink()
                print(g,rep,mode,round(total/1e9,3),flush=True)
if __name__=='__main__':main()
