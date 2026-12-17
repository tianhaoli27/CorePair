#!/usr/bin/env python3
"""Fresh-process restricted-bank experiment with untouched released C++ solvers."""
import argparse
import csv
import hashlib
import io
import json
import os
import random
import resource
import subprocess
import time
from pathlib import Path

CASES = [
    ("amazon5", 5, 208384), ("astro10", 10, 158774), ("dblp10", 10, 180276),
    ("youtube8", 8, 1167638), ("wiki10", 10, 921932),
    ("pokec8", 8, 20181409), ("pokec24", 24, 11722411),
]
FRACTIONS = (1, 5, 10, 25, 50, 100)


def filehash(path):
    h = hashlib.sha256()
    with open(path, "rb") as src:
        for chunk in iter(lambda: src.read(4 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def guard(cpu, cap):
    os.sched_setaffinity(0, {cpu})
    resource.setrlimit(resource.RLIMIT_AS, (cap, cap))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))


def available():
    for line in Path("/proc/meminfo").read_text().splitlines():
        if line.startswith("MemAvailable:"):
            return int(line.split()[1]) * 1024
    raise RuntimeError("MemAvailable missing")


def launch(command, env, cpu, cap, reserve):
    while available() < reserve:
        time.sleep(1)
    start = time.monotonic()
    run = subprocess.run([str(x) for x in command], env=env, capture_output=True,
                         text=True, preexec_fn=lambda: guard(cpu, cap), check=True)
    return run.stdout, run.stderr, time.monotonic() - start


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--inputs", required=True, type=Path,
                   help="JSON map from case labels to normalized original graph.u32")
    p.add_argument("--implicit", required=True, type=Path)
    p.add_argument("--explicit", required=True, type=Path)
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--tmp", required=True, type=Path)
    p.add_argument("--cpu", type=int, default=0)
    p.add_argument("--trials", type=int, default=3)
    p.add_argument("--cap", type=int, default=8 << 30)
    p.add_argument("--cases", nargs="*")
    args = p.parse_args()
    inputs = json.loads(args.inputs.read_text())
    args.out.mkdir(parents=True, exist_ok=True)
    args.tmp.mkdir(parents=True, exist_ok=True)
    for name, k, m in CASES:
        if args.cases and name not in args.cases:
            continue
        base_env = dict(os.environ)
        base_env.pop("PAIRCORE_NODES", None)
        base_env.pop("PAIRCORE_FACTORS", None)
        records, check = [], []
        # One warm pass per graph, then a shuffled order within each trial block.
        jobs = [("warmup", 0, 100, "implicit")]
        for trial in range(1, args.trials + 1):
            order = list(FRACTIONS)
            random.Random(20261 + trial).shuffle(order)
            jobs.extend(("timed", trial, pct, "implicit") for pct in order)
        for pct in FRACTIONS:
            jobs.append(("nodecheck", 0, pct, "implicit"))
            if m < 2_000_000:
                jobs.append(("nodecheck", 0, pct, "explicit"))
        for phase, trial, pct, engine in jobs:
            bank = 0 if pct == 100 else m * pct // 100
            env = dict(base_env)
            nodes = args.tmp / f"{name}_{engine}_nodes.csv"
            if phase == "nodecheck":
                env["PAIRCORE_NODES"] = str(nodes)
            command = [getattr(args, engine), inputs[name], k, bank, 71, "indexstar", 1]
            output, stderr, wall = launch(command, env, args.cpu, args.cap,
                                         1_700_000_000 if name.startswith("pokec") else 900_000_000)
            if stderr.strip():
                raise RuntimeError(stderr)
            row, = csv.DictReader(io.StringIO(output))
            assert int(row["bank"]) == (m if not bank else bank) and int(row["core_e"]) == m
            meta = dict(case=name, phase=phase, trial=trial, percent=pct, engine=engine,
                        cpu=args.cpu, as_cap=args.cap, process_wall_s=wall)
            meta.update(row)
            if phase == "nodecheck":
                digest = filehash(nodes)
                check.append(dict(case=name, percent=pct, engine=engine, rows=int(row["core_v"]),
                                  sha256=digest, bytes=nodes.stat().st_size,
                                  total=row["total"], excess=row["extra"], single=row["single_loss"]))
                nodes.unlink()
            records.append(meta)
            print(name, phase, trial, pct, engine, row["all_in_s"], flush=True)
        keys = list(dict.fromkeys(key for item in records for key in item))
        for prefix, items, columns in [("bank_runs", records, keys), ("bank_rows", check, list(check[0]))]:
            with (args.out / f"{prefix}_{name}.csv").open("w", newline="") as f:
                writer = csv.DictWriter(f, columns)
                writer.writeheader()
                writer.writerows(items)
        for pct in FRACTIONS:
            assert len({item["sha256"] for item in check if item["percent"] == pct}) == 1


if __name__ == "__main__":
    main()
