#!/usr/bin/env python3
"""Paired, fresh-process residual vs implicit benchmarks on canonical graphs."""
import argparse
import csv
import fcntl
import gzip
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import time

HERE=Path(__file__).resolve().parent
FLAGS=["-O3","-DNDEBUG","-std=c++17"]
SPECS=[("amazon",5,0),("astro",10,0),("dblp",10,0),("youtube",8,0),("wiki",10,0),
       ("pokec",8,8192),("pokec",24,8192),("pokec",8,65536),("pokec",24,65536),
       ("pokec",8,0),("pokec",24,0)]
COMMON=("k","seed","core_v","core_e","bank","total_pairs","base","extra","total","single_loss",
        "synergy_pairs","both_silent_synergy_pairs","a0_bpos_vertices","a0_bpos_mass","answer_fingerprint")


def sha(path):
    with path.open("rb") as inp:
        return hashlib.file_digest(inp,"sha256").hexdigest()


def dump(path,obj):
    path.write_text(json.dumps(obj,indent=2,sort_keys=True)+"\n")


def rows(job):
    data=list(csv.DictReader(job["stdout"].splitlines()))
    assert len(data)==1 and job["returncode"]==0 and not job["stderr"] and job["monitor"]["raw_wait_status"]==0
    return data[0]


def compile_tools(build, variant):
    build.mkdir(parents=True,exist_ok=True)
    for out,src in (("corepair","frozen/paircore_implicit.cpp"),("residual","residual_guarded.cpp" if variant=="guarded" else "residual_corona.cpp"),
                    ("measure","measure.cpp")):
        subprocess.run(["g++",*FLAGS,str(HERE/src),"-o",str(build/out)],check=True)


def execute(a):
    data=json.loads(a.graphs.read_text())
    all_graphs={k:Path(v).resolve() for k,v in data.items()}
    out=a.output.resolve();build=a.build.resolve()
    out.mkdir(parents=True,exist_ok=True)
    if (out/"jobs.jsonl.gz").exists(): raise ValueError("choose an empty measurement directory")
    (out/"nodes").mkdir(exist_ok=True)
    compile_tools(build,a.variant)
    env={k:v for k,v in os.environ.items() if not k.startswith("PAIRCORE_")}
    large=a.large_lock or build/"large.lock"; large.parent.mkdir(parents=True,exist_ok=True)
    machine={"compiler":subprocess.check_output(["g++","--version"],text=True).splitlines()[0],
             "flags":FLAGS,"cpu":a.cpu,"as_limit_bytes":a.limit,"kernel":platform.release(),
             "model":next((l.split(":",1)[1].strip() for l in Path("/proc/cpuinfo").read_text().splitlines()
                           if l.startswith("model name")), platform.machine()),
             "residual_variant":a.variant,"seed":71,"trials":a.trials,"warmups_per_method":1,"warm_cache":True,
             "stages":"warmup, paired timings, independent full node export; all fresh processes",
             "source_sha256":{str(p.relative_to(HERE)):sha(p) for p in
                 [HERE/"frozen/paircore_implicit.cpp",HERE/"frozen/corepair_common.hpp",HERE/("residual_guarded.cpp" if a.variant=="guarded" else "residual_corona.cpp"),HERE/"measure.cpp"]},
             "binary_sha256":{n:sha(build/n) for n in ("corepair","residual","measure")},
             "graph_sha256":{k:sha(v) for k,v in all_graphs.items()}}
    dump(out/"environment.json",machine)
    receipts={}
    with (out/"jobs.jsonl.gz").open("wb") as raw, gzip.GzipFile(fileobj=raw,mode="wb",mtime=0) as log,large.open("a") as guard:
        specs=SPECS if a.variant!="complete" else [("amazon",5,2048),("dblp",10,8192),("pokec",8,8192)]
        for idx,(name,k,B) in enumerate(specs):
            cell=f"{name}_k{k}_b{B}"
            schedule=[("warmup",0),*(("timing",j) for j in range(1,a.trials+1)),("nodes",0)]
            equal=None; node_checks={}
            for stage,j in schedule:
                order=("residual","corepair") if (idx+j)%2==0 else ("corepair","residual")
                for position,method in enumerate(order,1):
                    monitor=build/"measure.json";monitor.unlink(missing_ok=True)
                    nodefile=build/f"{method}.csv"
                    e=env.copy()
                    if stage=="nodes":e["PAIRCORE_NODES"]=str(nodefile)
                    mode=("complete" if a.variant=="complete" else "residual") if method=="residual" else "indexstar"
                    cmd=[str(build/"measure"),str(monitor),str(a.cpu),str(a.limit),str(build/method),
                         str(all_graphs[name]),str(k),str(B),"71",mode,"1"]
                    if a.all_lock or name=="pokec":fcntl.flock(guard,fcntl.LOCK_EX)
                    try:
                        started=time.time_ns()
                        p=subprocess.run(cmd,capture_output=True,text=True,env=e)
                    finally:
                        if a.all_lock or name=="pokec":fcntl.flock(guard,fcntl.LOCK_UN)
                    job={"cell":cell,"graph":name,"k":k,"requested_bank":B,"method":method,"stage":stage,
                         "trial":j,"position":position,"started_unix_ns":started,"returncode":p.returncode,
                         "stdout":p.stdout,"stderr":p.stderr,"monitor":json.loads(monitor.read_text())}
                    log.write((json.dumps(job,separators=(",",":"))+"\n").encode());log.flush()
                    row=rows(job); fields=tuple(row[key] for key in COMMON)
                    if equal is None: equal=fields
                    if fields!=equal: raise ValueError((cell,[(x,y,z) for x,y,z in zip(COMMON,equal,fields) if y!=z]))
                    if stage=="nodes":
                        with nodefile.open("rb") as nd:
                            nrows=sum(1 for _ in nd)-1
                        assert nrows==int(row["core_v"])
                        node_checks[method]={"sha256":sha(nodefile),"rows":nrows}
                        if method=="residual" and B and not a.hash_only:
                            with nodefile.open("rb") as fin,(out/"nodes"/(cell+".csv.gz")).open("wb") as fout,gzip.GzipFile(fileobj=fout,mode="wb",mtime=0) as gz:
                                shutil.copyfileobj(fin,gz)
                        nodefile.unlink()
            assert node_checks["corepair"]==node_checks["residual"]
            receipts[cell]=node_checks
            dump(out/"nodes.json",receipts)
            print(cell,equal[-1],flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--graphs",required=True,type=Path,help='JSON mapping e.g. {"amazon":"data/amazon/graph.u32",...}')
    p.add_argument("--build",type=Path,required=True);p.add_argument("--output",type=Path,required=True)
    p.add_argument("--cpu",type=int,default=3);p.add_argument("--limit",type=int,default=8589934592)
    p.add_argument("--trials",type=int,default=6)
    p.add_argument("--variant",choices=("coarse","guarded","complete"),default="coarse")
    p.add_argument("--hash-only",action="store_true",help="retain node hashes after both exports")
    p.add_argument("--all-lock",action="store_true",help="share CPU guard with other paired studies")
    p.add_argument("--large-lock",type=Path)
    execute(p.parse_args())
