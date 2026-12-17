#!/usr/bin/env bash
# Run only in a clean study directory with verified graph inputs.
set -euo pipefail
cd "$(dirname "$0")"
test -f ../checks/sources.json
test -f ../base/validation/counterexamples/atlas.txt
test ! -d logs || { echo 'Provide a new directory without logs.' >&2; exit 2; }
mkdir -p tmp logs/{fast,blocks}
export TMPDIR=$PWD/tmp PYTHONDONTWRITEBYTECODE=1
python3 -B nested.py >logs/directed.jsonl
for b in stream fast blocks;do
  d=logs; pre=; script=run.py
  if [[ $b != stream ]];then d=logs/$b; pre=$b"_" ; script=run_$b.py;fi
  python3 ../common/guard.py "cut-$b-oracle" -- bash "$pre"test.sh >"$d/recount.jsonl" 2>"$d/recount.log"
  bash "$pre"build.sh >"$d/build.log" 2>&1
  python3 ../common/guard.py "cut-$b-measure" -- python3 "$script" >"$d/campaign.log" 2>&1
done
python3 -B tables.py

