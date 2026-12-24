#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/../.." && pwd)
W=${OUTPUT_DIR:-$(mktemp -d)}
mkdir -p "$W"
W=$(realpath "$W")
if [[ "$W" == "$here" || "$W" == "$here/"* ]]; then echo "Choose an output directory outside the repository study directory" >&2; exit 1; fi
cp -r "$here/src" "$here/reference_results" "$here/sources.json" "$W/"
data=${DATA_DIR:-"$W/data"}
mkdir -p "$data"
data=$(realpath "$data")
cd "$W"
python3 src/inputs.py "$data"
mkdir -p work results/contacts
g++ -std=c++20 -O3 -I "$root/recursive/src" src/decision.cpp -o work/decision
python3 src/prepare.py --dataset school --data "$data" --work work/contacts/work >/dev/null
python3 src/prepare.py --dataset school --adaptive --data "$data" --work work/contacts/work_sensitivity >/dev/null
python3 src/prepare.py --dataset workplace --data "$data" --work work/contacts/work_external >/dev/null
python3 src/prepare.py --dataset workplace --adaptive --data "$data" --work work/contacts/work_external_adaptive >/dev/null
python3 src/prepare_college.py --data "$data/CollegeMsg.txt"
python3 src/run.py
python3 src/run.py --college --output results/college
python3 src/guard.py results/contacts results/college
python3 src/opt_compare.py
python3 src/aggregate.py
python3 src/verify.py
python3 "$here/verify_recorded.py" --replay "$W"
