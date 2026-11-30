#!/usr/bin/env python3
"""End-to-end batch wall times with fresh graph solve or fresh persistent index."""
import argparse
import csv
import io
import json
import os
import subprocess
import tempfile
import time
from pathlib import Path

from bench_banks import CASES, available, guard
from bench_weighted import WORK, write_plan

# Query grids include the strict break-even and adjacent counts estimated from
# independent kernel/setup profiles. The 32-query series uses distinct weights.
GRID = {"amazon5": [1, 2, 3, 8], "pokec24": [1, 2, 3, 4, 8],
        "astro10": [1, 4, 8, 9, 10, 16, 32], "wiki10": [1, 4, 5, 6, 8, 16, 32],
        "pokec8": [1, 2, 3, 4, 5, 8], "dblp10": [1, 2, 3, 4, 8],
        "youtube8": [1, 2, 3, 4, 8]}


def policies(count):
    jobs = list(WORK)
    for j in range(len(jobs) + 1, count + 1):
        jobs.append((f"q{j:02}", "inverse" if j % 2 else "skew", 512 * j if j % 2 else 0,
                     9401 + j * 31, 100))
    return jobs[:count]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--inputs", type=Path, required=True)
    p.add_argument("--binary", type=Path, required=True)
    p.add_argument("--builder", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--tmp", type=Path, required=True)
    p.add_argument("--cpu", type=int, default=0)
    p.add_argument("--trials", type=int, default=3)
    p.add_argument("--cases", nargs="*")
    args = p.parse_args()
    inputs=json.loads(args.inputs.read_text())
    args.out.mkdir(parents=True, exist_ok=True)
    args.tmp.mkdir(parents=True, exist_ok=True)
    thresholds={name:k for name,k,_ in CASES}
    for case, counts in GRID.items():
        if args.cases and case not in args.cases:
            continue
        k=thresholds[case]
        destination=args.out/f"weighted_crossover_{case}.csv"
        with destination.open("w",newline="") as log:
            writer=None
            for trial in range(1,args.trials+1):
                sequence=counts[trial-1:]+counts[:trial-1]
                for q in sequence:
                    plan=write_plan(args.tmp/"cross.plan",policies(q))
                    matched=None
                    for mode in (("direct","factor") if (q+trial)%2 else ("factor","direct")):
                        with tempfile.TemporaryDirectory(dir=args.tmp) as tmp:
                            while available() < (1_700_000_000 if case.startswith("pokec") else 800_000_000):
                                time.sleep(1)
                            root=Path(tmp)/"index"
                            cap=lambda:guard(args.cpu,8<<30)
                            begin=time.monotonic()
                            if mode=="factor":
                                subprocess.run([args.builder.resolve(),inputs[case],str(k),"0","71","indexstar","1"],
                                    env=dict(os.environ,PAIRCORE_FACTORS=str(root)),capture_output=True,check=True,
                                    preexec_fn=cap)
                            opened=time.monotonic()
                            lines=subprocess.run([args.binary.resolve(),"resident" if mode=="factor" else "direct",
                                str(root) if mode=="factor" else inputs[case],str(k),plan],
                                preexec_fn=cap,capture_output=True,text=True,check=True).stdout
                            end=time.monotonic()
                            results=list(csv.DictReader(io.StringIO(lines)))
                            assert len(results)==q
                            digests=tuple(x["full_ledger_fingerprint"] for x in results)
                            if matched is not None:
                                assert matched==digests
                            matched=digests
                            row=dict(case=case,policies=q,trial=trial,mode=mode,cpu=args.cpu,
                                fresh_build_wall_s=opened-begin if mode=="factor" else 0,
                                weighted_process_wall_s=end-opened,end_to_end_wall_s=end-begin,
                                weighted_setup_s=results[0]["setup_s"],
                                weighted_queries_s=sum(float(r["query_s"]) for r in results),
                                weighted_peels=sum(int(r["peel_calls"]) for r in results),
                                last_ledger_fingerprint=digests[-1])
                            if writer is None:
                                writer=csv.DictWriter(log,fieldnames=list(row))
                                writer.writeheader()
                            writer.writerow(row)
                            log.flush()
                    print(case,trial,q,flush=True)


if __name__=="__main__":
    main()
