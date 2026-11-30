#!/usr/bin/env python3
import argparse
import csv
import gzip
import io
import json
from pathlib import Path
import subprocess
import tempfile

from run_pairs import FLAGS,HERE

def atlas_input():
    graphs=[]
    with gzip.open(HERE/"atlas.dat.gz","rt") as f:
        for line in f:
            a,b=line.split()
            if a=="GRAPH":graphs.append({"id":int(b),"edges":[]})
            elif a=="NODES": graphs[-1]["n"]=int(b)
            else:graphs[-1]["edges"].append(tuple(sorted((int(a),int(b)))))
    return "".join(" ".join(map(str,[g["id"],g["n"],len(g["edges"]),*(v for e in sorted(g["edges"]) for v in e)]))+"\n" for g in graphs)


def check(output, replay, variant="coarse"):
    if replay:
        with tempfile.TemporaryDirectory() as tmp:
            exe=Path(tmp)/"oracle"
            src=HERE/("residual_guarded.cpp" if variant=="guarded" else "residual_corona.cpp")
            body=src.read_text().split("\nint main(int argc,char** argv)")[0]
            assert len(body)<len(src.read_text())
            (Path(tmp)/"residual_kernels.hpp").write_text(body)
            subprocess.run(["g++",*FLAGS,"-I",tmp,"-I",str(HERE),str(HERE/"atlas_oracle.cpp"),"-o",str(exe)],check=True)
            raw=subprocess.check_output([str(exe)],input=atlas_input().encode())
        with output.open("wb") as dst,gzip.GzipFile(fileobj=dst,mode="wb",mtime=0) as gz:gz.write(raw)
    else:
        with gzip.open(output,"rb") as f:raw=f.read()
    rows=list(csv.DictReader(io.StringIO(raw.decode())))
    assert len({r["atlas"] for r in rows})==1253
    report={"atlas_graphs":1253,"banks":len(rows),
            "vertex_rows":sum(int(r["core_v"]) for r in rows),
            "full_banks":sum(r["bank_scheme"]=="0" for r in rows),
            "restricted_banks":sum(r["bank_scheme"]!="0" for r in rows)}
    for key in ("pairs","positive_AA","positive_AS","positive_SS","reuse_mixed","complete_mixed","complete_lost_seeds"):
        report[key]=sum(int(r[key]) for r in rows)
    assert all(report[key]>0 for key in ("positive_AA","positive_AS","positive_SS","reuse_mixed","complete_lost_seeds"))
    print(json.dumps(report,sort_keys=True))
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--output",type=Path,default=HERE/"results/atlas_cases.csv.gz")
    p.add_argument("--replay",action="store_true")
    p.add_argument("--variant",choices=("coarse","guarded"),default="coarse")
    a=p.parse_args();check(a.output,a.replay,a.variant)
