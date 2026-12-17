from pathlib import Path as P
import subprocess as sp,os,time,sys,resource,json,random
B=P(os.environ['BIN']); R=P(__file__).resolve().parents[1]/'results/raw'
f=(R/'B.jsonl').open('w')
for graph,k in [('astro',10),('amazon',5),('dblp',10),('pokec',8),('pokec',24),('livejournal',8)]:
 case=graph+str(k)
 for rep in [-1,0,1,2]:
    modes=['exact','degreeIS','resident','seedonly','stratified','cheap','boundaryIS','uniform']
    if rep==-1:modes=['suite']
    else:modes=modes[3*rep:]+modes[:3*rep]
    for mode in modes:
        arg=['resident',str(P(os.environ['IDX'])/case)] if mode=='resident' else [str(P(os.environ['NET'])/graph/'graph.u32'),str(k),str(rep),mode]
        cmd=['taskset','-c','2',str(B/'sig')]+arg
        t=time.perf_counter_ns()
        with __import__("tempfile").TemporaryFile() as fd, sp.Popen(cmd,stdout=fd,stderr=sp.PIPE) as pr:
            pid,st,usage=os.wait4(pr.pid,0)
            pr.returncode=os.waitstatus_to_exitcode(st)
            _unused,err=pr.communicate(); fd.seek(0);out=fd.read()
        wall=(time.perf_counter_ns()-t)/1e6
        record=dict(case=case,rep=rep,mode=mode,wall_ms=wall,cpu_ms=(usage.ru_utime+usage.ru_stime)*1e3,rss_kib=usage.ru_maxrss,status=pr.returncode,cmd='taskset -c 2 $BIN/sig '+('resident $IDX/'+case if mode=='resident' else '$NET/'+graph+'/graph.u32 '+' '.join(arg[1:])),stdout=out.decode(),stderr=err.decode())
        f.write(json.dumps(record)+'\n');f.flush()
        print(case,rep,mode,round(wall,2),pr.returncode,err[:100],flush=True)
        if pr.returncode:raise SystemExit(1)
