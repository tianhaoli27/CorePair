"""Exercise both production uint32 file entries on the 2^22 cycle and check every CSV row."""
import argparse
import array
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

N = 1 << 22
WEIGHT = (1 << 32) - 1
BLOCK = 1 << 15
HEADER = b"vertex,d_core,a_single,b_union_correction,all_pair_losses\n"

def sha(path):
    with path.open("rb") as data:
        return hashlib.file_digest(data, "sha256").hexdigest()

def generate(root):
    graph, weights = root/"cycle.u32", root/"weight.u32"
    with graph.open("wb") as edges, weights.open("wb") as policy:
        for start in range(0, N, BLOCK):
            block = array.array("I")
            for i in range(start, min(start + BLOCK, N)):
                if i == 0: block.extend((0, 1))
                elif i == 1: block.extend((0, N-1))
                else: block.extend((i-1, i))
            if block.itemsize != 4: raise ValueError("32-bit unsigned array required")
            if sys.byteorder != "little": block.byteswap()
            block.tofile(edges)
            policy.write(b"\xff\xff\xff\xff" * (len(block)//2))
    return graph, weights

def verify_file(path, single, per_vertex):
    suffix = f",2,{single},0,{per_vertex}\n".encode()
    checksum = hashlib.sha256()
    with path.open("rb") as out:
        if out.readline() != HEADER: raise ValueError("wrong CSV header")
        checksum.update(HEADER)
        for start in range(0, N, BLOCK):
            expected = b"".join(str(v).encode()+suffix for v in range(start, min(N,start+BLOCK)))
            if out.read(len(expected)) != expected: raise ValueError(f"incorrect rows at block {start}")
            checksum.update(expected)
        if out.read(1): raise ValueError("extra rows")
    return checksum.hexdigest()

def check(builder, binary, temp):
    root = Path(temp)
    graph, weights = generate(root)
    index = root/"index"
    subprocess.run([builder,graph,"2","0","71","indexstar","1"],
                   env=dict(os.environ,PAIRCORE_FACTORS=str(index)),capture_output=True,check=True)
    one = N * WEIGHT
    per_vertex = N*(N-1)//2 * WEIGHT**2
    total = N * per_vertex
    if (per_vertex,total) != (162259238068029290020724696678400,680564571265687523251085678176999833600):
        raise ArithmeticError("incorrect oracle constants")
    result = {}
    for plan, mode, path in (("B","direct",graph),("C","resident",index)):
        out = root/"rows.csv"
        out.write_bytes(b"previous complete result\n")
        process = subprocess.run([binary,mode,path,"2",weights,out],capture_output=True,text=True,check=True)
        row, = csv.DictReader(io.StringIO(process.stdout))
        answer = (int(row[k]) for k in ("positive_edges","pair_mass","weighted_single","weighted_excess","weighted_total","peel_calls"))
        if tuple(answer) != (N,per_vertex,N*one,0,total,int(plan=="B")): raise ValueError("incorrect global totals: "+plan)
        result[plan] = {"return_code":process.returncode,"rows_checked":N,"bytes":out.stat().st_size,
                        "sha256":verify_file(out,one,per_vertex),"global_total":row["weighted_total"]}
        out.unlink()
    if result["B"]["sha256"] != result["C"]["sha256"]: raise ValueError("different full exports")
    return {"vertices":N,"k":2,"edge_weight":WEIGHT,"graph_sha256":sha(graph),"weight_sha256":sha(weights),
            "row_exact":str(per_vertex),"row_bits":per_vertex.bit_length(),"global_exact":str(total),
            "global_bits":total.bit_length(),"plans":result}

if __name__ == "__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--builder",type=Path,required=True)
    ap.add_argument("--weighted-file",type=Path,required=True)
    ap.add_argument("--scratch",type=Path)
    args=ap.parse_args()
    with TemporaryDirectory(dir=args.scratch) as folder:
        report=check(args.builder.resolve(),args.weighted_file.resolve(),folder)
    print(json.dumps(report,indent=2,sort_keys=True))
