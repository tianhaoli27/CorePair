#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
src="$PWD"
export PYTHONDONTWRITEBYTECODE=1
for x in ../base/validation/counterexamples/atlas.txt ../checks/packed-ledgers.json \
         ../common/{guard.py,data_run.py,normalize} ../data/{amazon,grqc,dblp,astro}.u32; do
  test -s "$x" || { echo "Missing $x" >&2; exit 2; }
done
stage="$(mktemp -d "$src/work.XXXXXX")"
printf "Output directory: %s\n" "$stage"
mkdir -p "$stage/parallel/v1" "$stage/checks"
for x in common base data; do ln -s "$src/../$x" "$stage/$x"; done
cp ../checks/packed-ledgers.json "$stage/checks/"
cp build.sh gate.sh run.py analyze.py scratch.hpp "$stage/parallel/"
cp v1/cpomp.cpp "$stage/parallel/v1/"
cd "$stage/parallel"
export TMPDIR="$PWD"
for variant in v1 v2; do
  if [[ $variant = v1 ]]; then cp v1/cpomp.cpp .
  else cp "$src/cpomp.cpp" .; fi
  flock ../common/bench.lock bash build.sh
  flock ../common/bench.lock python3 ../common/guard.py "omp_$variant" -- bash gate.sh "$variant"
  python3 ../common/guard.py "omp_medium_$variant" -- python3 run.py amazon "$variant" 4
done
for ds in pokec; do
  python3 ../common/data_run.py "$ds" -- python3 run.py "$ds" v2 4 2>&1 | tee "$ds.log"
done
python3 analyze.py

