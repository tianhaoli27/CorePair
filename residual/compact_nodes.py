#!/usr/bin/env python3
"""Losslessly pack finite banks with one (ID,degree) stream per threshold."""
import argparse,csv,gzip,hashlib,io,json
from contextlib import contextmanager
from math import comb
from pathlib import Path
from run_pairs import HERE

HEADER="vertex,d_core,a_single,b_union_correction,all_pair_losses\n"

@contextmanager
def gzwrite(path):
    with path.open("wb") as raw,gzip.GzipFile(fileobj=raw,mode="wb",mtime=0) as compress,io.TextIOWrapper(compress,encoding="ascii",newline="") as out:
        yield out

def pack(dst):
    ledgers=dst/"nodes";compact=dst/"compact_nodes";compact.mkdir(exist_ok=True)
    for original in sorted(ledgers.glob("*.csv.gz")):
        cell=original.name[:-7];name,kt,bt=cell.split("_");B=int(bt[1:]);sk=compact/f"{name}_{kt}_id_degree.csv.gz"
        scratch=compact/f"{cell}.skeleton.tmp"
        with gzwrite(scratch) as coords, gzwrite(compact/f"{cell}_updates.csv.gz") as exc, gzip.open(original,"rt") as src:
            inp=csv.reader(src); assert ",".join(next(inp))+"\n"==HEADER
            last=-1;coords.write("id_gap,d_core\n");exc.write("position,a_single,b_union_correction\n")
            for i,row in enumerate(inp):
                v,d,a,b,n=map(int,row);assert v>last and n==comb(B,2)-comb(B-a,2)+b
                coords.write(f"{v-last},{d}\n");last=v
                if a or b:exc.write(f"{i},{a},{b}\n")
        if sk.exists():
            with gzip.open(sk,"rb") as first,gzip.open(scratch,"rb") as second:
                assert hashlib.file_digest(first,"sha256").digest()==hashlib.file_digest(second,"sha256").digest()
            scratch.unlink()
        else:scratch.replace(sk)

def emit(dst,cell,save=None):
    compact=dst/"compact_nodes";name,kt,bt=cell.split("_");B=int(bt[1:])
    h=hashlib.sha256()
    def line(s):
        v=s.encode("ascii");h.update(v)
        if save:save.write(v)
    line(HEADER);last=-1;count=0
    with gzip.open(compact/f"{name}_{kt}_id_degree.csv.gz","rt") as fc,gzip.open(compact/f"{cell}_updates.csv.gz","rt") as fu:
        coords=csv.reader(fc);updated=csv.reader(fu)
        assert next(coords)==["id_gap","d_core"] and next(updated)==["position","a_single","b_union_correction"]
        changes=(tuple(map(int,r)) for r in updated);change=next(changes,None)
        for count,rec in enumerate(coords,1):
            gap,d=map(int,rec);assert gap>0;last+=gap;a=b=0
            if change is not None and change[0]==count-1:
                _,a,b=change;change=next(changes,None)
            line(f"{last},{d},{a},{b},{comb(B,2)-comb(B-a,2)+b}\n")
        assert change is None
    return h.hexdigest(),count

def verify(dst):
    ref=json.loads((dst/"nodes.json").read_text())
    for cell,pair in ref.items():
        if cell.endswith("_b0"):continue
        h,count=emit(dst,cell);assert all(x=={"sha256":h,"rows":count} for x in pair.values())
    return sum(not x.endswith("_b0") for x in ref)

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("--results",type=Path,default=HERE/"results")
    ap.add_argument("--make",action="store_true");ap.add_argument("--extract");ap.add_argument("--output",type=Path)
    args=ap.parse_args()
    if args.make:pack(args.results)
    if args.extract:
        if not args.output:ap.error("--extract requires --output")
        with args.output.open("wb") as out:print(emit(args.results,args.extract,out))
    else:print("verified finite banks:",verify(args.results))
