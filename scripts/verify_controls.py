#!/usr/bin/env python3
"""Recompute the two Amazon controls and count distinct output rows by coverage."""
import csv
import io
import json
from collections import defaultdict
from decimal import Decimal
from pathlib import Path
from statistics import median
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
HISTORY = ROOT / "history"


def csv_rows(data):
    return list(csv.DictReader(io.StringIO(data.decode("utf-8-sig"))))


def aggregate_rows():
    weighted = []
    boolean = []
    for table in sorted((ROOT / "mixed/results").glob("*_ledgers.csv")):
        if table.stem == "atlas_ledgers":
            continue
        policies = defaultdict(list)
        for row in csv_rows(table.read_bytes()):
            if row.get("id") == "points":
                continue
            policies[row.get("id", row.get("policy"))].append(row)
        assert len(policies) == (5 if table.stem == "livejournal8_ledgers" else 7)
        for group in policies.values():
            assert sorted(r["plan"] for r in group) == list("ABC")
            assert len({(r["rows"], r["bytes"], r["sha256"]) for r in group}) == 1
            weighted.append(int(group[0]["rows"]))
    for table in sorted((ROOT / "weights/results").glob("bank_rows_*.csv")):
        slices = defaultdict(list)
        for row in csv_rows(table.read_bytes()):
            slices[row["percent"]].append(row)
        unit = {r["percent"]: r for r in csv_rows((table.parent/table.name.replace("bank_rows", "weighted_rows")).read_bytes())
                if r["mode"] == "resident" and r["model"] == "unit"}
        assert slices.keys() == unit.keys()
        for percent, group in slices.items():
            engines = ["implicit"] if "pokec" in table.stem else ["explicit", "implicit"]
            assert sorted(r["engine"] for r in group) == engines
            assert all(r["sha256"] == unit[percent]["sha256"] for r in group)
            assert len({(r["rows"], r["bytes"], r["sha256"]) for r in group}) == 1
            boolean.append(int(group[0]["rows"]))
    assert len(weighted) == 54 and sum(weighted) == 18_696_542
    assert len(boolean) == 42 and sum(boolean) == 9_366_666
    print("Verified 8 cores, 54 weighted inputs and 42 separate Boolean inputs:", sum(weighted), sum(boolean))


def amazon_controls():
    # The measurements are read independently of the tables assembled by the census driver.
    with ZipFile(HISTORY / "CorePair_PVLDB_Artifact.zip") as summary:
        def selected(label):
            name = "CorePair_PVLDB_Artifact/legacy/results/" + label + ".csv"
            return [r for r in csv_rows(summary.read(name)) if r["graph"] == "amazon"]
        swaps = {int(r["seed"]): r for r in selected("degree_swaps")}
        times = {r["mode"]: r for r in selected("rollback_controls")}
    with ZipFile(HISTORY / "CorePair_Pokec_CrossPlatform_Data.zip") as outer:
        data = outer.read("CorePair_Pokec_CrossPlatform_Data/baseline/CorePair_Pokec_Tier2_Data.zip")
    with ZipFile(io.BytesIO(data)) as middle:
        data = middle.read("CorePair_Pokec_Tier2_Data/baseline/CorePair_SecondOrder_Resilience_Data.zip")
    text = (ROOT / "docs/tex/technical_notes.tex").read_text()
    with ZipFile(io.BytesIO(data)) as raw:
        def load(name):
            return raw.read("CorePair_SecondOrder_Resilience/raw/" + name)

        assert sorted(swaps) == [0, 1847, 2909, 5437]
        for seed, measured in swaps.items():
            job = json.loads(load(f"degree_preserving/raw/amazon_{seed}_native.json"))
            perturb, = csv_rows(job["swap_raw_csv"].encode())
            answer, = csv_rows(job["corepair_raw_csv"].encode())
            assert job["all_vertex_degrees_match"] and measured["k"] == "5"
            assert int(perturb["accepted"]) == int(measured["accepted_swaps"]) == (416_768 if seed else 0)
            assert int(answer["a0_bpos_vertices"]) == int(measured["hidden_vertices"]) == (0 if seed else 8_597)
            assert answer["extra"] == measured["excess"]
            assert f'{int(answer["extra"]):,}' in text
            if seed:
                assert str(seed) in text
        manifest = json.loads(load("openmp/manifest.json"))
        assert manifest["bank"]["seed"] == 71 and "EPYC 9V74" in manifest["hardware"]
        runs = csv_rows(load("openmp/runs.csv"))
    medians = defaultdict(dict)
    for mode in ("silent", "overlap"):
        group = [r for r in runs if (r["graph"], r["k"], r["threads"], r["bank"], r["mode"]) ==
                 ("amazon", "5", "1", "8192", mode)]
        assert sorted(int(r["rep"]) for r in group) == [-1, 0, 1, 2, 3, 4]
        assert all(r["rc"] == r["errors"] == "0" and int(r["verified_a_and_b"]) == 114_998 for r in group)
        for field, column in (("after_core_s", "post_core_ms"), ("cold_total_s", "cold_ms")):
            value = 1000 * median(Decimal(r[field]) for r in group if int(r["rep"]) >= 0)
            assert abs(value - Decimal(times[mode][column])) < Decimal("1e-9")
            assert f"{value:,.2f}" in text
            medians[field][mode] = value
    for field, pair in medians.items():
        ratio = pair["silent"] / pair["overlap"]
        assert f"{ratio:.2f}" in text
        print(f"Amazon {field}: {pair['silent']:.2f} / {pair['overlap']:.2f} ms = {ratio:.2f}x")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without optimization")
    amazon_controls()
    aggregate_rows()
