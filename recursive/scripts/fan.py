import argparse,csv,io,json,os,random,struct,subprocess,tempfile,time
from pathlib import Path
root=Path(__file__).resolve().parents[1];os.chdir(root)
p=argparse.ArgumentParser();p.add_argument('--tag',required=True);p.add_argument('--rounds',type=int,default=7);p.add_argument('--cpu',type=int,default=0);args=p.parse_args()
os.sched_setaffinity(0,{args.cpu});dest=Path('work/spool')/args.tag;dest.mkdir(parents=True,exist_ok=True)
for length in [64,512,2048,8192,32768]:
    a,b=3+length,4+length;n=length+5
    edges=[(0,1,1)]+[(1,3+i,2) for i in range(length)]+[(0,2,1),(2,b,2)]
    bank=len(edges);edges += [(3+i,a,1) for i in range(length)]+[(b,a,1),(a,b,2)]
    base=Path('work/data')/('fan'+str(length));base.mkdir(exist_ok=True)
    (base/'graph.db').write_bytes(struct.pack('<II',n,len(edges))+bytes(4*n)+b''.join(struct.pack('<III',*edge) for edge in edges))
    (base/'unit.w').write_bytes(struct.pack('<I',1)*bank+bytes(4*(len(edges)-bank)))
    seq=['PATH-ROW','PATH-ABSORB','SPLIT-ROLE','SPLIT-IMPLICIT','WIDTH'];random.Random(7117).shuffle(seq)
    for rep in range(args.rounds+1):
        off=rep%len(seq)
        for j,mode in enumerate(seq[off:]+seq[:off]):
            pref=str(dest/'export-') if rep==0 else '-';cmd=['work/bin/width' if mode=='WIDTH' else 'work/bin/path',mode,str(base/'graph.db'),str(n),'path','-',pref,str(base/'unit.w')]
            with tempfile.TemporaryFile() as f,tempfile.TemporaryFile() as err:
                ts=time.perf_counter_ns();proc=subprocess.Popen(cmd,stdout=f,stderr=err);_,status,ru=os.wait4(proc.pid,0)
                wall=time.perf_counter_ns()-ts;proc.returncode=os.waitstatus_to_exitcode(status);f.seek(0);err.seek(0);s=f.read().decode();e=err.read().decode()
            rec=dict(graph=base.name,view='two-step',policies=['unit'],mode=mode,job='fan',rep=rep,order=j,cmd=cmd,exit=proc.returncode,process_wall_ns=wall,
                     peak_kib=ru.ru_maxrss,cpu=args.cpu,user_seconds=ru.ru_utime,system_seconds=ru.ru_stime,stdout=s,stderr=e)
            with (Path('results')/'fan.jsonl').open('a') as out:out.write(json.dumps(rec)+'\n')
            if proc.returncode:raise ValueError(e)
            if rep==0:
                raw=Path(pref+'0.csv').read_bytes()
                if raw!=b'row,a,b,N\n0,0,2,2\n':raise ValueError(('fan oracle',length,mode,raw))
            result=next(csv.DictReader(io.StringIO(s)))
            if mode=='WIDTH' and int(result['quiet_pair_tests'])>4:raise ValueError('source certificate')
    print(length,'finished',flush=True)
