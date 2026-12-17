#!/usr/bin/env python3
"""Paired weighted batches and full-ledger comparisons on shared compact indexes."""
import argparse
import csv
import gzip
import io
import json
import os
import shutil
import subprocess
from pathlib import Path

from bench_banks import CASES, FRACTIONS, filehash, launch

WORK = [
    ("q01", "inverse", 512, 17, 100), ("q02", "skew", 0, 17, 100),
    ("q03", "inverse", 1024, 71, 100), ("q04", "skew", 0, 71, 100),
    ("q05", "inverse", 2048, 997, 100), ("q06", "skew", 0, 997, 100),
    ("q07", "inverse", 4096, 12345, 100), ("q08", "skew", 0, 12345, 100),
]
CHECK = [("inverse", "inverse", 2048, 71, 100), ("skew", "skew", 0, 71, 100)]


def write_csv(path, rows):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def write_plan(path, tasks):
    path.write_text("".join(" ".join(map(str, row)) + "\n" for row in tasks))
    return path


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--inputs", type=Path, required=True)
    p.add_argument("--index", type=Path, required=True)
    p.add_argument("--binary", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--tmp", type=Path, required=True)
    p.add_argument("--cpu", type=int, default=0)
    p.add_argument("--cap", type=int, default=8 << 30)
    p.add_argument("--trials", type=int, default=3)
    p.add_argument("--cases", nargs="*")
    args = p.parse_args()
    inputs = json.loads(args.inputs.read_text())
    args.out.mkdir(parents=True, exist_ok=True)
    args.tmp.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    num = {"weighted_single", "weighted_excess", "weighted_total", "pair_mass",
           "full_ledger_fingerprint", "weight_sum", "weight_square_sum"}
    # Process setup loads a complete normalized graph/core or complete compact index.
    # One unmeasured query touches both code paths before paired measurement begins.
    for name, k, m in CASES:
        if args.cases and name not in args.cases:
            continue
        raw, nodecheck = [], []
        safe = 1_750_000_000 if name.startswith("pokec") else 750_000_000
        banks = {int(x["percent"]): x for x in csv.DictReader(
            (args.out / f"bank_rows_{name}.csv").open()) if x["engine"] == "implicit"}
        for trial in range(args.trials + 1):
            phase = "warmup" if trial == 0 else "timed"
            workload = WORK if trial else WORK[:1]
            plan = write_plan(args.tmp / f"{name}.plan", workload)
            order = ("direct", "resident") if trial % 2 else ("resident", "direct")
            rows_by_id = {}
            for mode in order:
                source = (args.index / name) if mode == "resident" else inputs[name]
                data, err, wall = launch([args.binary, mode, source, k, plan], env, args.cpu, args.cap, safe)
                if err.strip():
                    raise RuntimeError(err)
                result = list(csv.DictReader(io.StringIO(data)))
                assert len(result) == len(workload)
                for i, row in enumerate(result):
                    assert int(row["m"]) == m and (mode != "resident" or int(row["peel_calls"]) == 0)
                    values = {key: row[key] for key in num}
                    if row["id"] in rows_by_id:
                        assert rows_by_id[row["id"]] == values
                    rows_by_id[row["id"]] = values
                    raw.append(dict(case=name, phase=phase, trial=trial, sequence=i + 1, cpu=args.cpu,
                                    as_cap=args.cap, process_wall_s=wall, **row))
                print(name, phase, trial, mode, "batch_wall", wall, flush=True)
        write_csv(args.out / f"weighted_runs_{name}.csv", raw)
        digests = {}
        for mode in ("resident", "direct"):
            tasks = list(CHECK)
            if mode == "resident":
                tasks += [(f"u{pct}", "unit", 0, 71, pct) for pct in FRACTIONS]
            plan = write_plan(args.tmp / f"{name}.plan", tasks)
            export = args.tmp / "nodecheck"
            export.mkdir(exist_ok=True)
            source = (args.index / name) if mode == "resident" else inputs[name]
            data, err, _ = launch([args.binary, mode, source, k, plan, export], env, args.cpu, args.cap, safe)
            if err.strip():
                raise RuntimeError(err)
            for row in csv.DictReader(io.StringIO(data)):
                node = export / (row["id"] + ".csv")
                digest = filehash(node)
                if row["id"] in digests:
                    assert digests[row["id"]] == digest, (name, row["id"], mode)
                if row["model"] == "unit":
                    assert banks[int(row["percent"])]["sha256"] == digest
                digests[row["id"]] = digest
                nodecheck.append(dict(case=name, id=row["id"], model=row["model"], percent=row["percent"],
                                      mode=mode, rows=row["n"], bytes=node.stat().st_size, sha256=digest,
                                      weighted_single=row["weighted_single"], weighted_excess=row["weighted_excess"],
                                      weighted_total=row["weighted_total"]))
                if name == "astro10" and mode == "resident" and row["model"] != "unit":
                    with node.open("rb") as inp, (args.out / f"example_{name}_{row['model']}.csv.gz").open("wb") as outf:
                        with gzip.GzipFile(fileobj=outf, mode="wb", mtime=0) as compressed:
                            shutil.copyfileobj(inp, compressed)
                node.unlink()
        write_csv(args.out / f"weighted_rows_{name}.csv", nodecheck)
    (args.out / "weighted_environment.json").write_text(json.dumps({
        "compiler": subprocess.check_output(["g++", "--version"], text=True).splitlines()[0],
        "weighted_flags": "-std=c++17 -O3 -DNDEBUG", "restricted_flags": "-std=c++17 -O3 -DNDEBUG",
        "weighted_binary_sha256": filehash(args.binary), "cpu": args.cpu, "per_process_AS_limit": args.cap,
        "warmup_batches": 1, "measured_batches": args.trials, "timed_workloads_in_order": WORK,
        "reduced_bank_seed": 71, "reduced_bank_count": "floor(pct * m / 100)", "auxiliary_caps": "8 GiB",
    }, indent=2) + "\n")


if __name__ == "__main__":
    main()
