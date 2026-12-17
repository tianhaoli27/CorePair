#!/usr/bin/env bash
# Compile and compare deterministic examples in an isolated working tree.
set -euo pipefail
cd "$(dirname "$0")/.."
project="$PWD"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export PYTHONDONTWRITEBYTECODE=1
unset PYTHONOPTIMIZE
bash experiments/prepare.sh "$project" "$work/study"
(
  cd "$work/study"
  export TMPDIR="$PWD"
  bash cut/blocks_test.sh
  bash equiv/run.sh ../base
  for f in summary.csv nested.csv; do cmp "equiv/$f" "$project/experiments/equiv/$f"; done
  cd gate
  python3 -B check_plan.py > "$work/ledgers.json"
  cmp logs/plan.json "$work/ledgers.json"
)
(
  cd "$work"
  cp -R "$project/directory/idx" "$project/directory/common" .
  mkdir build tmp checks
  export TMPDIR="$PWD/tmp"
  g++ -O3 -pipe -std=c++20 common/normalize.cpp -lz -o build/normalize
  bash idx/build.sh
  build/check atlas > results.json
  cmp "$project/directory/checks/atlas.json" results.json
)
echo 'Block propagation, substitution, Plan A and compact directory checks passed.'
