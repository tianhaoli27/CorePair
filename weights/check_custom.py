#!/usr/bin/env python3
"""Check caller-supplied nonnegative weights and zero-weight masks by subset enumeration."""
import argparse
import csv
import io
import itertools
import json
import os
import struct
import subprocess
import tempfile
from pathlib import Path

from oracle_weighted import greatest_subset, read_nodes


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--reader",type=Path,required=True)
    p.add_argument("--builder",type=Path,required=True)
    p.add_argument("--tmp",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    a.tmp.mkdir(parents=True,exist_ok=True)
    cases={}
    vertices=set(range(5))
    edges=sorted(set(itertools.combinations(vertices,2))-{(0,4)})
    k=3
    with tempfile.TemporaryDirectory(dir=a.tmp) as td:
        tmp=Path(td); graph=tmp/"g.u32"; idx=tmp/"index"; wfile=tmp/"w.u32"
        graph.write_bytes(b"".join(struct.pack("<II",*edge) for edge in edges))
        subprocess.run([a.builder.resolve(),graph,str(k),"0","71","indexstar","1"],
                       env=dict(os.environ,PAIRCORE_FACTORS=str(idx)),check=True,capture_output=True)
        policies={"empty":[0]*len(edges),"one":[0]*(len(edges)-1)+[97],
                  "custom":[8,0,39,2,0,99,1,7,41],"max_uint32":[2**32-1]*len(edges)}
        F=[vertices-greatest_subset(vertices,set(edges)-{edge},k) for edge in edges]
        for name,w in policies.items():
            wfile.write_bytes(struct.pack("<"+"I"*len(w),*w))
            out={v:[sum(v in e for e in edges),sum(w[i] for i,x in enumerate(F) if v in x),0,0] for v in vertices}
            for i,j in itertools.combinations(range(len(edges)),2):
                gone=vertices-greatest_subset(vertices,set(edges)-{edges[i],edges[j]},k)
                for v in gone:
                    out[v][3]+=w[i]*w[j]
                    if v not in (F[i]|F[j]):out[v][2]+=w[i]*w[j]
            currents=[]
            for mode,source in [("resident",idx),("direct",graph)]:
                rows=tmp/(mode+".csv")
                data=subprocess.run([a.reader.resolve(),mode,source,str(k),wfile,rows],check=True,capture_output=True,text=True)
                assert read_nodes(rows)==out
                stat,=csv.DictReader(io.StringIO(data.stdout))
                assert int(stat["pair_mass"])==sum(w[i]*w[j] for i,j in itertools.combinations(range(len(w)),2))
                if mode=="resident":assert int(stat["peel_calls"])==0
                currents.append(stat)
            cases[name]={"weights":w,"truth":out,"reader_outputs":currents}
        wfile.write_bytes(b"\0\0\0\0")
        bad=subprocess.run([a.reader.resolve(),"resident",idx,str(k),wfile,tmp/"bad.csv"],text=True,capture_output=True)
        assert bad.returncode==2 and "exactly one" in bad.stderr
    a.out.write_text(json.dumps({"complete_rows_checked":len(cases)*5,"bad_length_rejected":True,
                                 "cases":cases},indent=2)+"\n")


if __name__=="__main__":
    main()
