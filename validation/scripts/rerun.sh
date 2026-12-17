#!/bin/bash
# Full new run, invoked on an unmodified extracted copy. Never write into it.
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
: "$1"
if [[ -e "$1" ]]; then echo "Destination already exists" >&2; exit 2; fi
mkdir "$1"
WORK=$(cd "$1" && pwd)
case "$WORK/" in "$ROOT/"*) echo "Place the work directory outside the input lab." >&2; exit 2;; esac
cp -R "$ROOT" "$WORK/repeat"
cd "$WORK/repeat"
unset PYTHONOPTIMIZE
export PYTHONDONTWRITEBYTECODE=1 CORE="$PWD/src/compat" BIN="$WORK/bin" IDX="$WORK/index" NET="$WORK/graphs" DATA="$WORK/data"
unset EXT BANKSEED PAIRCORE_FACTORS PAIRCORE_NODES
taskset -c 2 true
bash scripts/build.sh
python3 scripts/inputs.py
python3 scripts/identity.py > "$WORK/check.json"
python3 - "$WORK/check.json" <<'PY'
import json,sys
assert json.load(open(sys.argv[1]))==json.load(open('environment/snapshots.json'))
PY
"$BIN/triple" "$DATA/epinions/graph.db" 131828 nested 4369 4370 4368 90 >results/raw/triple.csv
cmp results/raw/triple.csv "$ROOT/results/raw/triple.csv"
python3 scripts/run_b.py
python3 scripts/run_c.py
EXT=1 python3 scripts/run_c.py
python3 scripts/run_a.py
python3 scripts/paired_controls.py C R B
python3 scripts/run_a.py ext
python3 scripts/native.py
python3 scripts/cv.py
python3 scripts/decouple.py
python3 scripts/decouple.py extra
python3 scripts/dec_stats.py
python3 scripts/process.py
python3 scripts/compare.py "$ROOT" "$WORK/repeat"
echo "Recomputed summaries in $WORK/repeat/results/processed. SHA256SUMS in this work copy describes the reference experiment only."
