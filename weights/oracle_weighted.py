#!/usr/bin/env python3
"""Independent exhaustive induced-subset oracle for integer-weighted pair counts."""
import argparse
import csv
import gzip
import io
import itertools
import json
import os
import struct
import subprocess
import tempfile
from pathlib import Path

from bench_banks import filehash, guard
from bench_weighted import write_plan

MODELS = [
    ("unit", "unit", 0, 71, 100), ("inverse", "inverse", 2048, 71, 100),
    ("skew", "skew", 0, 71, 100), ("wide", "inverse", 2**32 - 1, 71, 100),
]
U64 = 2**64 - 1


def atlas(file):
    graphs = {}
    for line in gzip.open(file, "rt"):
        lhs, rhs = line.split()
        if lhs == "GRAPH":
            key = int(rhs)
            graphs[key] = [0, []]
        elif lhs == "NODES":
            graphs[key][0] = int(rhs)
        else:
            graphs[key][1].append((int(lhs), int(rhs)))
    return graphs


def greatest_subset(vertices, edges, k):
    """Return the maximal feasible vertex set by testing subsets, never peeling."""
    sets = list(vertices)
    for size in range(len(sets), -1, -1):
        for subset in itertools.combinations(sets, size):
            ds = dict.fromkeys(subset, 0)
            for u, v in edges:
                if u in ds and v in ds:
                    ds[u] += 1
                    ds[v] += 1
            if all(deg >= k for deg in ds.values()):
                return set(subset)
    raise AssertionError("empty set is always feasible")


def skew_weight(edge, seed):
    x = ((edge ^ (seed << 32)) + 0x9E3779B97F4A7C15) & U64
    x = ((x ^ (x >> 30)) * 0xBF58476D1CE4E5B9) & U64
    x = ((x ^ (x >> 27)) * 0x94D049BB133111EB) & U64
    bucket = (x ^ (x >> 31)) % 1000
    return 256 if bucket < 10 else 16 if bucket < 100 else 1


def all_truth(n, original, k):
    vertices = greatest_subset(range(n), original, k)
    edges = sorted((u, v) for u, v in original if u in vertices and v in vertices)
    edge_set = set(edges)
    degrees = {v: sum(v in edge for edge in edges) for v in vertices}
    singles = [vertices - greatest_subset(vertices, edge_set - {e}, k) for e in edges]
    pairs = {}
    for i, j in itertools.combinations(range(len(edges)), 2):
        pairs[i, j] = vertices - greatest_subset(vertices, edge_set - {edges[i], edges[j]}, k)
    result = {}
    for label, model, scale, seed, _ in MODELS:
        if model == "unit":
            weights = [1] * len(edges)
        elif model == "inverse":
            weights = [max(1, scale // (degrees[u] + degrees[v])) for u, v in edges]
        else:
            weights = [skew_weight(e, seed) for e in range(len(edges))]
        rows = {v: [degrees[v], 0, 0, 0] for v in vertices}
        for e, gone in enumerate(singles):
            for v in gone:
                rows[v][1] += weights[e]
        for (i, j), gone in pairs.items():
            mass = weights[i] * weights[j]
            for v in gone:
                rows[v][3] += mass
                if v not in singles[i] and v not in singles[j]:
                    rows[v][2] += mass
        result[label] = rows
    return len(edges), result


def read_nodes(path):
    return {int(row["vertex"]): [int(row[k]) for k in
            ("d_core", "a_single", "b_union_correction", "all_pair_losses")]
            for row in csv.DictReader(path.open())}


def compressed_csv(path, rows):
    with path.open("wb") as raw, gzip.GzipFile(fileobj=raw,mode="wb",mtime=0) as gz:
        with io.TextIOWrapper(gz, encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--atlas", type=Path, default=Path(__file__).parent/"atlas"/"atlas.dat.gz")
    p.add_argument("--binary", type=Path, required=True)
    p.add_argument("--builder", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--tmp", type=Path, required=True)
    p.add_argument("--cpu", type=int, default=0)
    args = p.parse_args()
    args.tmp.mkdir(parents=True, exist_ok=True)
    args.out.mkdir(parents=True, exist_ok=True)
    graphs = atlas(args.atlas)
    # Exhaust the <=5-vertex segment with n>=2, then fixed six/seven-vertex
    # cases including the complete graph for a true beyond-uint64 target count.
    selected = [i for i, (n, _) in graphs.items() if 2 <= n <= 5 or
                (n >= 6 and (i % 37 == 0 or i in (198, 1252)))]
    cases, evidence = [], []
    with tempfile.TemporaryDirectory(dir=args.tmp) as td:
        tmp = Path(td)
        graph, index, plan = tmp/"graph.u32", tmp/"index", write_plan(tmp/"plan", MODELS)
        for g in selected:
            n, edges = graphs[g]
            graph.write_bytes(b"".join(struct.pack("<II", *edge) for edge in sorted(edges)))
            for k in range(1, n):
                m, truth = all_truth(n, edges, k)
                env = dict(os.environ,PAIRCORE_FACTORS=str(index))
                cmd = [args.builder.resolve(), graph, k, 0, 71, "indexstar", 1]
                subprocess.run(list(map(str, cmd)), env=env, capture_output=True, check=True,
                               preexec_fn=lambda:guard(args.cpu, 1 << 30))
                for mode, source in [("resident", index), ("direct", graph)]:
                    folder = tmp/mode
                    cmd = [args.binary.resolve(), mode, source, k, plan, folder]
                    process = subprocess.run(list(map(str, cmd)), capture_output=True, text=True, check=True,
                                             preexec_fn=lambda:guard(args.cpu, 1 << 30))
                    for measured in csv.DictReader(io.StringIO(process.stdout)):
                        label = measured["id"]
                        rows = read_nodes(folder/(label+".csv"))
                        assert truth[label] == rows, (g, k, mode, label)
                        if mode == "resident":
                            assert int(measured["peel_calls"]) == 0
                        totals = [sum(x[c] for x in rows.values()) for c in (1, 2, 3)]
                        assert totals == [int(measured[x]) for x in ("weighted_single", "weighted_excess", "weighted_total")]
                        cases.append(dict(atlas_id=g, k=k, mode=mode, model=label,
                                          n=len(rows), m=m, pairs=m*(m-1)//2, singleton_total=totals[0],
                                          excess_total=totals[1], loss_total=totals[2], ledger_equal=True))
                for label, rows in truth.items():
                    for v, (degree, a, b, total) in sorted(rows.items()):
                        evidence.append(dict(atlas_id=g, k=k, model=label, vertex=v, degree=degree,
                                             weighted_single=a, weighted_excess=b, weighted_total=total))
    compressed_csv(args.out/"oracle_cases.csv.gz", cases)
    compressed_csv(args.out/"oracle_truth.csv.gz", evidence)
    unique = [r for r in cases if r["mode"]=="resident" and r["model"]=="unit"]
    receipt = dict(atlas_sha256=filehash(args.atlas), graphs=len(selected), graph_thresholds=len(unique),
                   unique_structural_pairs=sum(x["pairs"] for x in unique), weight_profiles=len(MODELS),
                   per_vertex_weighted_triples=len(evidence), engines_checked=2,
                   per_target_totals_above_uint64=sum(int(x["weighted_total"])>U64 for x in evidence),
                   largest_vertex_pair_mass=max(x["weighted_total"] for x in evidence),
                   all_rows_equal=True)
    (args.out/"oracle_receipt.json").write_text(json.dumps(receipt,indent=2)+"\n")
    print(json.dumps(receipt),flush=True)


if __name__ == "__main__":
    main()
