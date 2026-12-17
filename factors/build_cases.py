#!/usr/bin/env python3
"""Build full-bank, disk-resident CorePair factors and record fresh-process resource use."""
import argparse, csv, hashlib, io, json, os
from pathlib import Path
import platform, resource, shutil, subprocess, tempfile, time

SIZES={'nodes':4,'degrees':4,'edges':12,'single_off':8,'single_v':4,'extra_keys':8,'extra_off':8,'extra_v':4,
       'star_center':4,'star_member_off':8,'star_member':4,'star_loss_off':8,'star_loss':4}


def digest(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--solver',type=Path,required=True);ap.add_argument('--cases',type=Path,required=True)
    ap.add_argument('--index',type=Path,required=True);ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--cpu',type=int,default=1);ap.add_argument('--reps',type=int,default=3)
    args=ap.parse_args();args.index.mkdir(parents=True,exist_ok=True);args.out.mkdir(parents=True,exist_ok=True)
    cases=list(csv.DictReader(args.cases.open()))
    def cap():
        resource.setrlimit(resource.RLIMIT_AS,(8<<30,8<<30))
        os.sched_setaffinity(0,{args.cpu})
    out_file=args.out/'build_raw.csv'
    with out_file.open('w',newline='') as log:
        writer=None
        for rep in range(args.reps):
            # Rotate graph order after each complete pass.
            ordered=cases[rep%len(cases):]+cases[:rep%len(cases)]
            for case in ordered:
                name=case['case'];k=int(case['k']);g=Path(case['graph'])
                with tempfile.TemporaryDirectory(prefix='.candidate-',dir=args.index) as temp:
                    out=Path(temp)/'data'; env=dict(os.environ,PAIRCORE_FACTORS=str(out.resolve()))
                    cmd=[str(args.solver.resolve()),str(g),str(k),'0','71','indexstar','1']
                    start=time.perf_counter()
                    q=subprocess.run(cmd,env=env,preexec_fn=cap,text=True,capture_output=True,check=True)
                    wall=time.perf_counter()-start
                    raw=list(csv.DictReader(io.StringIO(q.stdout)))[0]
                    maps={x:{'bytes':(out/(x+'.bin')).stat().st_size,'sha256':digest(out/(x+'.bin'))} for x in SIZES}
                    for x,d in maps.items():
                        if d['bytes']%SIZES[x]: raise ValueError(x)
                        d['records']=d['bytes']//SIZES[x]
                    filesz=sum(x['bytes'] for x in maps.values());m=int(raw['bank']);n=int(raw['core_v'])
                    assert maps['edges']['records']==m and maps['nodes']['records']==n
                    assert maps['single_off']['records']==int(raw['explicit_active_profiles'])+1
                    assert maps['extra_keys']['records']+maps['star_center']['records']==int(raw['joint_replays'])
                    manifest=args.out/(name+'.manifest.json')
                    if rep==0:
                        manifest.write_text(json.dumps(dict(case=name,k=k,original_graph_sha256=digest(g),n=n,m=m,pairs=m*(m-1)//2,
                            unit_weight_fingerprint=raw['answer_fingerprint'],unit_weight_total=raw['total'],files=maps,
                            total_disk_bytes=filesz,filesystem_allocated_bytes=sum((out/(x+'.bin')).stat().st_blocks*512 for x in SIZES),
                            comparison_eight_bytes_per_pair=8*(m*(m-1)//2)),indent=2)+'\n')
                        final=args.index/name
                        if final.exists():
                            if any(digest(final/(x+'.bin'))!=d['sha256'] for x,d in maps.items()):
                                raise ValueError(f'Existing index differs from rebuilt bytes: {final}')
                        else:
                            out.rename(final)
                    else:
                        fixed=json.loads(manifest.read_text())
                        assert maps==fixed['files'] and raw['answer_fingerprint']==fixed['unit_weight_fingerprint']
                    row=dict(case=name,trial=rep,cpu=args.cpu,cap_bytes=8<<30,wall_s=f'{wall:.9f}',disk_bytes=filesz,**raw)
                    if writer is None:
                        writer=csv.DictWriter(log,fieldnames=list(row));writer.writeheader()
                    writer.writerow(row);log.flush()
                    print(name,rep,filesz,raw['all_in_s'],raw['maxrss_kib'],flush=True)
    (args.out/'build_environment.json').write_text(json.dumps(dict(cpu=args.cpu,platform=platform.platform(),
        compiler=subprocess.check_output(['g++','--version'],text=True).splitlines()[0],flags=['-O3','-DNDEBUG','-std=c++20'],
        solver_binary_sha256=digest(args.solver),repetitions=args.reps),indent=2)+'\n')


if __name__=='__main__':main()
