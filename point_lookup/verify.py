"""Verify the paired timing receipt against the original AstroPh answer trace."""
import argparse
import csv
import hashlib
import io
import json
from collections import defaultdict
from pathlib import Path
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def member(archive, suffix):
    matches = [name for name in archive.namelist() if name.endswith("/" + suffix)]
    if len(matches) != 1:
        raise ValueError(f"Expected one recorded member ending in {suffix}")
    return archive.read(matches[0])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pinned", type=Path, default=ROOT / "history" / "CorePair_Pokec_CrossPlatform_Data.zip",
                        help="Cross-platform data archive containing the original external trace")
    archive_path = parser.parse_args().pinned
    report = json.loads((HERE / "summary.json").read_text())
    for name, key in (("queries.txt", "paired_trace_sha256"), ("observations.csv", "observations_sha256"),
                      ("point_check.cpp", "driver_sha256")):
        expected = report[key]
        if key == "driver_sha256":
            lock = json.loads((ROOT/"provenance/distributed-drivers.json").read_text())["point_lookup/"+name]
            if lock["measured"] != expected:raise ValueError("Measured driver identity differs")
            expected = lock["distributed"]
        if hashlib.sha256((HERE / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"Digest mismatch for {name}")
    with ZipFile(archive_path) as outer:
        middle = member(outer, "CorePair_Pokec_Tier2_Data.zip")
    with ZipFile(io.BytesIO(middle)) as archive:
        inner = member(archive, "CorePair_SecondOrder_Resilience_Data.zip")
    with ZipFile(io.BytesIO(inner)) as archive:
        original = member(archive, "raw/external_core/astro/queries.csv")
    if hashlib.sha256(original).hexdigest() != report["source_queries_csv_sha256"]:
        raise ValueError("Unexpected original trace")
    expected = {}
    for row in csv.DictReader(io.StringIO(original.decode())):
        if row["order"] == "2":
            ids = tuple(map(int, row["author_lost_dense_ids"].split()))
            expected[int(row["row"])] = (int(row["edge1_core"]), int(row["edge2_core"]), *ids)
    trace = [tuple(map(int, line.split())) for line in (HERE / "queries.txt").read_text().splitlines()]
    if trace != [(row, *answer) for row, answer in expected.items()]:
        raise ValueError("Prepared queries or sorted answers differ from the recorded run")
    distinct = {tuple(sorted(query[:2])) for query in expected.values()}
    if len(expected) != report["trace_rows"] or len(distinct) != report["distinct_unordered_pairs"]:
        raise ValueError("Query counts differ from the summary")
    with (HERE / "observations.csv").open(newline="") as source:
        trials = list(csv.DictReader(source))
    orders = defaultdict(dict)
    passes = report["recorded_passes"]
    for r in trials:
        row, iteration = int(r["row"]), int(r["pass"])
        a, b, *ids = expected[row]
        if (int(r["edge1"]), int(r["edge2"]), int(r["exits"])) != (a, b, len(ids)):
            raise ValueError(f"Trace identity or result count differs at row {row}")
        if iteration in orders[row] or r["first_route"] not in ("decode", "maintenance"):
            raise ValueError("Invalid paired trial order")
        orders[row][iteration] = r["first_route"]
    for row in expected:
        decode_first = sum(route == "decode" for route in orders[row].values())
        if set(orders[row]) != set(range(1, passes + 1)) or decode_first * 2 != passes:
            raise ValueError(f"Incomplete or unbalanced measurements for row {row}")
    if len(trials) != report["observations_per_route"]:
        raise ValueError("Paired observation count differs")
    for column, summary in report["nearest_rank_ns"].items():
        values = sorted(int(r[column]) for r in trials)
        if not values or values[0] < 0:
            raise ValueError(f"Invalid duration in {column}")
        actual = {f"p{p}": values[(p * len(values) + 99) // 100 - 1] for p in (50, 99)}
        if actual != summary:
            raise ValueError(f"Nearest-rank percentiles differ for {column}")
    print(f"{len(expected)} recorded queries and {len(trials)} paired timings match.")


if __name__ == "__main__":
    main()
