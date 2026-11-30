#!/usr/bin/env python3
"""Run paired point queries and isolated, fully loaded-index memory measurements."""
import argparse, csv, gzip, hashlib, io, json, os, resource, subprocess, tempfile
from pathlib import Path


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--point',type=Path,required=True);p.add_argument('--cases',type=Path,required=True)
    p.add_argument('--index',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--cpu',type=int,default=1);p.add_argument('--samples',type=int,default=1024)
    p.add_argument('--trials',type=int,default=3);p.add_argument('--seed',type=int,default=20261127)
    o=p.parse_args();o.out.mkdir(parents=True,exist_ok=True)
    def cap():
        os.sched_setaffinity(0,{o.cpu});resource.setrlimit(resource.RLIMIT_AS,(8<<30,8<<30))
    cases=list(csv.DictReader(o.cases.open()))
    seedinfo={}
    with (o.out/'reader_raw.csv').open('w',newline='') as readers:
        writer=None
        for i,case in enumerate(cases):
            name=case['case'];index=o.index/name
            for trial in range(3):
                proc=subprocess.run([o.point,'load',index],preexec_fn=cap,capture_output=True,text=True,check=True)
                row=dict(case=name,trial=trial,**next(csv.DictReader(io.StringIO(proc.stdout))))
                if writer is None:writer=csv.DictWriter(readers,fieldnames=list(row));writer.writeheader()
                writer.writerow(row);readers.flush()
            seed=o.seed+i
            seedinfo[name]=seed
            cmd=[o.point,index,case['graph'],case['k'],str(seed),str(o.samples),str(o.trials)]
            # Capture uncompressed to a temporary file so filesystem compression does not contend with the measurement.
            with tempfile.TemporaryFile() as raw:
                subprocess.run(cmd,stdout=raw,preexec_fn=cap,check=True)
                raw.seek(0)
                with (o.out/(name+'.points.csv.gz')).open('wb') as dest,gzip.GzipFile(fileobj=dest,mode='wb',mtime=0) as z:
                    while chunk:=raw.read(1<<20):z.write(chunk)
            print(name,flush=True)
    with o.point.open('rb') as f: point_hash=hashlib.file_digest(f,'sha256').hexdigest()
    (o.out/'point_environment.json').write_text(json.dumps(dict(cpu=o.cpu,samples_per_stratum=o.samples,trials=o.trials,
        warmup_passes=1,order='seeded shuffle per pair, rotated across three passes',seeds=seedinfo,point_binary_sha256=point_hash,cap_bytes=8<<30,clock='steady_clock in nanoseconds'),indent=2)+'\n')

if __name__=='__main__':main()
