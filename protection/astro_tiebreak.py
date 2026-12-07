"""Recompute the fixed-bank AstroPh 10 comparison in Section 8.2."""
from argparse import ArgumentParser
import csv
import hashlib
from pathlib import Path
import sys
import tempfile

import numpy as np
import pandas as pd


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--prior", type=Path, required=True,
                        help="Extracted census artifact containing anchors/anchor_replay.py")
    parser.add_argument("--graph", type=Path, required=True,
                        help="Normalized AstroPh graph.u32")
    args = parser.parse_args()
    repo = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(args.prior.resolve() / "anchors"))
    from anchor_replay import compile_solver, digest, make_graph, solve

    with (repo / "protection/results/raw/cases.csv").open() as source:
        case = next(r for r in csv.DictReader(source) if r["graph"] == "astro" and r["k"] == "10")
    graph = args.graph.resolve()
    if digest(graph) != case["canonical_graph_sha256"]:
        raise ValueError("Input differs from the recorded AstroPh snapshot")
    n = int(np.memmap(graph, dtype="<u4", mode="r").max()) + 1
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        engine = compile_solver(repo / "history/CorePair_Pokec_CrossPlatform_Data.zip", work)
        control = work / "control.csv"
        _, stats = solve(engine, graph, 10, n, control)
        if digest(control) != case["node_csv_sha256"]:
            raise ValueError("Baseline vertex ledger differs from the frozen census")
        baseline = pd.read_csv(control).set_index("vertex")
        vertex = baseline.index.to_numpy()
        immune = baseline.a_single.to_numpy() == 0
        excess = baseline.b_union_correction.to_numpy()
        total = baseline.all_pair_losses.to_numpy()
        hidden = np.where(immune, excess, 0)
        seats = (len(vertex) * 5 + 99) // 100
        ranks = {"b": (vertex, -excess), "h": (vertex, -hidden),
                 "h_then_N": (vertex, -total, -hidden)}
        writer = csv.writer(sys.stdout, lineterminator="\n")
        writer.writerow(["policy", "seats", "bank_edges", "bank_pairs", "total_exits",
                         "hidden_exits", "saved_all", "saved_hidden", "pins_sha256",
                         "post_ledger_sha256"])
        for policy, keys in ranks.items():
            pins = vertex[np.lexsort(keys)[:seats]]
            augmented = work / "pinned.u32"
            output = work / "pinned.csv"
            make_graph(graph, augmented, n, pins, 10)
            _, post_stats = solve(engine, augmented, 10, n, output)
            if any(stats[k] != post_stats[k] for k in ("bank", "total_pairs")):
                raise ValueError("Bank changed after pinning")
            post = pd.read_csv(output).set_index("vertex").loc[vertex]
            rescued = total - post.all_pair_losses.to_numpy()
            if (rescued < 0).any() or post.loc[pins, "all_pair_losses"].any():
                raise ValueError("Pinned-graph ledger violates monotonicity")
            pin_hash = hashlib.sha256(np.sort(pins).astype("<u4").tobytes()).hexdigest()
            writer.writerow([policy, seats, stats["bank"], stats["total_pairs"],
                             int(total.sum()), int(hidden.sum()), int(rescued.sum()),
                             int(rescued[immune].sum()), pin_hash, digest(output)])


if __name__ == "__main__":
    main()
