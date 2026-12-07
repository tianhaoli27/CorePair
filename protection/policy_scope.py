"""Reconstruct the seven-policy frontier and the hidden-score tie comparison."""
import argparse
import csv
import io
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from global_protection import BUDGETS, POLICIES, read_csv, scoped_tables

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "protection" / "results"
FIELDS = (
    "graph", "k", "budget_pct", "seats", "hidden_vertices", "zero_h_seats",
    "same_pin_set_as_h", "b_nondominated_among_seven", "total_exits", "hidden_exits",
    "h_total_rescues", "b_total_rescues", "b_hidden_rescues",
    "h_then_N_on_pin_lower_bound", "h_then_N_exact_total_if_rerun",
)


def outcome(row):
    return int(row["saved_all_exits"]), int(row["saved_hidden_exits"])


def dominates(point, other):
    return point != other and point[0] >= other[0] and point[1] >= other[1]


def render(archive):
    cases = read_csv(RESULTS / "raw" / "cases.csv")
    sources = {
        (row["graph"], int(row["k"])): {
            "node_table": row["frozen_table_member"], "node_sha256": row["node_csv_sha256"]
        } for row in cases
    }
    published = read_csv(RESULTS / "policy_outcomes.csv")
    astro = {row["policy"]: row for row in read_csv(RESULTS / "astro_tiebreak.csv")}
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(FIELDS)
    for (graph, k), ledger in scoped_tables(archive, sources):
        frame = pd.read_csv(io.BytesIO(ledger))
        vertex = frame.vertex.to_numpy()
        total = frame.all_pair_losses.to_numpy()
        hidden = np.where(frame.a_single.to_numpy() == 0, frame.b_union_correction.to_numpy(), 0)
        hidden_count = int(np.count_nonzero(hidden))
        h_order = np.lexsort((vertex, -hidden))
        hn_order = np.lexsort((vertex, -total, -hidden))
        for budget in BUDGETS:
            policies = {
                row["policy"]: row for row in published
                if (row["graph"], int(row["k"]), int(row["budget_pct"])) == (graph, k, budget)
            }
            if set(policies) != set(POLICIES):
                raise ValueError(f"Policy set differs on {graph} {k}, budget {budget}")
            seats = (len(vertex) * budget + 99) // 100
            if any(int(r["seats"]) != seats for r in policies.values()):
                raise ValueError("Budget differs from the frozen counts")
            b = policies["b"]
            b_point = outcome(b)
            frontier = not any(dominates(outcome(row), b_point) for row in policies.values())
            selected = hn_order[:seats]
            same = np.array_equal(np.sort(selected), np.sort(h_order[:seats]))
            total_exits, hidden_exits = int(total.sum()), int(hidden.sum())
            if (total_exits, hidden_exits) != (int(b["original_all_exits"]), int(b["original_hidden_exits"])):
                raise ValueError("Original denominators differ")
            exact = ""
            if (graph, k, budget) == ("astro", 10, 5):
                if outcome(policies["hidden_b"]) != (int(astro["h"]["saved_all"]), int(astro["h"]["saved_hidden"])):
                    raise ValueError("AstroPh hidden-score control differs")
                if b_point != (int(astro["b"]["saved_all"]), int(astro["b"]["saved_hidden"])):
                    raise ValueError("AstroPh excess-score control differs")
                exact = astro["h_then_N"]["saved_all"]
            writer.writerow((graph, k, budget, seats, hidden_count, max(0, seats - hidden_count),
                             int(same), int(frontier), total_exits, hidden_exits,
                             policies["hidden_b"]["saved_all_exits"], *b_point,
                             int(total[selected].sum()), exact))
    return output.getvalue().encode("ascii")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Compare with the supplied CSV")
    parser.add_argument("--frozen", type=Path, default=ROOT / "history" / "CorePair_Pokec_CrossPlatform_Data.zip",
                        help="Cross-platform data archive containing the original ledgers")
    args = parser.parse_args()
    csv_data = render(args.frozen)
    if args.check:
        if csv_data != (RESULTS / "policy_scope.csv").read_bytes():
            raise SystemExit("Reconstructed policy counts differ from policy_scope.csv")
        print("All 14 core and budget comparisons match.")
    else:
        sys.stdout.buffer.write(csv_data)
