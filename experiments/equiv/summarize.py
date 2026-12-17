#!/usr/bin/env python3
"""Group deterministic checks and derive the finite and unbounded class-pair counts."""
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys

def require(ok):
    if not ok:
        raise RuntimeError("inconsistent evidence")

def table(path, records):
    with Path(path).open("w", newline="") as out:
        cols = sorted(set().union(*(x.keys() for x in records)) - {"suite"})
        dst = csv.DictWriter(out, fieldnames=["suite"] + cols, lineterminator="\n")
        dst.writeheader()
        dst.writerows(records)

def load(path):
    return [json.loads(x) for x in Path(path).read_text().splitlines()]

def match(root, pattern, digest):
    for f in root.glob(pattern):
        if sha256(f.read_bytes()).hexdigest() == digest:
            return f
    raise RuntimeError("no matching source " + digest)

def group(data, name):
    numbers = set().union(*(x.keys() for x in data)) - {"suite"}
    r = {"suite": name}
    for key in numbers:
        op = max if key.startswith("max_") else sum
        r[key] = op(x.get(key, 0) for x in data)
    return r

tests = {x["suite"]: x for x in load("results.jsonl")}
require(len(tests) == 15 and all(x["errors"] == 0 for x in tests.values()))
for test in tests.values():
    if "active_equal_exit_pairs" in test:
        require(test["active_equal_exit_pairs"] == test.get("active_equal_signatures", 0) + test.get("active_disputed", 0))
        require(test.get("active_safe_extra_for_pairs", 0) == test.get("active_second_order_only", 0) + test.get("active_safe_extra", 0))
    if "active_two_position_pairs" in test:
        require(test["active_two_position_pairs"] == test["active_equal_exit_pairs"] and test.get("active_safe_extra", 0) == 0)
names = ["outcycle", "signed", "nested", "alt", "deptnested"]
direct = group([tests[k] for k in names], "directed-total")
base = group([tests[k] for k in names[:-1]], "directed-two-position-subset")
flat = group([tests["flat-2"], tests["flat-3"]], "flat-total")
cnf = group([tests["3CNF-2"], tests["3CNF-3"]], "3CNF-total")
rad = load("radius.jsonl")
require(len(rad) == 6 and all(x["errors"] == 0 for x in rad))
rows = [*tests.values(), direct, base, flat, cnf]
for key in ("per-arc", "per-vertex"):
    obs = [x for x in rad if x["entrances"] == key]
    require(len(obs) == 3)
    row = group([{a:v for a,v in x.items() if a not in ("entrances", "source_n") and not a.startswith("largest_")} for x in obs], "radius-"+key)
    require(row["cyclic_graphs"] == 3593 and sum(row["distance_"+str(i)] for i in range(1, 7)) == 3593)
    rows.append(row)
table("summary.csv", rows)
# Columns from the full-bank class-pair comparison. A third arc must be distinct.
counts = {"alpha": (20,8), "otc": (33,15), "epinions": (510,285), "pokec": (3214,2844)}
if len(sys.argv) > 1:
    root = Path(sys.argv[1]) / "recursive"
    match(root, "src/*.cpp", "6a9b911ff7c28cecada8d05a7c294cfc34f19c063032142ff59f3cbb2d1cafda")
    match(root, "src/*.cpp", "2eb59babd9209772650c59230c163fe56cf715e7edda7447e428cc9ef25be93c")
    match(root, "src/*.hpp", "9f38efb12e7494d762211c75a00fa1f4ab9c6f3fd9641a35905abb2cf95abbb6")
    match(root, "src/*.hpp", "158d6ec26052eea791f92787d9b6988a2f244e2f3d8b3f26deb59d2e9eee6c9c")
    records = load(match(root, "results/signature-*.jsonl", "419a576fa78df2d2847302b4fab7b6b3ae8fb9742a9f8e936b2ff9b9dfd6dc64"))
    observed = {x["graph"]:(x["equal_loss_distinct_signature_class_pairs"], x["distinguished_class_pairs"]) for x in records if x["view"] == "nested"}
    require(observed == counts)
table("nested.csv", [{"suite": g, "equal_exit_distinct_signatures": n, "one_more_arc": u,
                      "requires_at_least_two_more": n-u, "all_contexts_equivalent": 0}
                     for g,(n,u) in counts.items()])
print("All constraints satisfied.")
