#!/usr/bin/env bash
# The caller creates a new external directory before dispatch.
set -euo pipefail
source_root=$(cd "$(dirname "$0")/.." && pwd)
work=$2
graphs=$3
cpu=${COREPAIR_CPU:-1}
cd "$source_root"
if [[ "$1" == spectrum ]]; then
    python3 -B spectrum/run_spectrum.py --pinned history/CorePair_Pokec_CrossPlatform_Data.zip \
      --small-graphs "$graphs" --large-graphs "$graphs" --work "$work/build" --raw "$work/raw" \
      --lock "$work/spectrum.lock" --cpu "${COREPAIR_CPU:-4}" --rounds 3
    exit
fi
[[ "$1" == sessions ]]
mkdir "$work/session-tree"
cp -R factors weights paper mixed stress residual review provenance build.sh "$work/session-tree/"
cd "$work/session-tree"
sh build.sh "$work/bin"
python3 - "$graphs" "$work" <<'PY'
import csv
import json
import sys
from pathlib import Path

graphs,work = map(Path,sys.argv[1:])
with Path("factors/cases.example.csv").open(newline="") as source:
    rows = list(csv.DictReader(source))
inputs = {}
for row in rows:
    graph = Path(row["graph"])
    row["graph"] = str(graphs / graph.parent.name / "graph.u32")
    inputs[graph.parent.name] = row["graph"]
with (work / "cases.csv").open("w", newline="") as target:
    writer = csv.DictWriter(target, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
(work / "graphs.json").write_text(json.dumps(inputs))
PY
python3 -B factors/build_cases.py --solver "$work/bin/build_factors" \
  --cases "$work/cases.csv" --index "$work/index" --out factors/results --cpu "$cpu" --reps 3
python3 -B factors/point_cases.py --point "$work/bin/point" \
  --cases "$work/cases.csv" --index "$work/index" --out factors/results \
  --cpu "$cpu" --samples 1024 --trials 3
taskset -c "$cpu" "$work/bin/clock_control" > factors/results/clock_control.csv
python3 -B factors/summarize.py factors/results
python3 -B paper/sharing.py > factors/results/sharing_summary.csv
python3 -B mixed/run_sessions.py --bin "$work/bin" --graphs "$graphs" \
  --scratch "$work/sessions" --out mixed/results --cpu "$cpu" --trials 3
python3 -B mixed/summarize.py
python3 -B factors/verify_factors.py --indices "$work/index"
python3 -B residual/run_pairs.py --graphs "$work/graphs.json" --build "$work/residual-bin" \
  --output "$work/residual-results" --cpu "$cpu" --variant guarded --hash-only \
  --all-lock --large-lock "$work/memory.lock"
