#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
source_root=$PWD
test -d ../base/recursive/src
test -f ../common/data_run.py
workspace=$(mktemp -d "$PWD/recheck.XXXXXXXX")
printf 'Fresh working tree: %s\n' "$workspace"
mkdir "$workspace"/{data,common,gate}
ln -s "$(realpath ../base)" "$workspace/base"
cp ../common/{guard.py,data_run.py,small.py,normalize.cpp} "$workspace/common/"
for lock in bench large; do
    ln -s "$source_root/../common/$lock.lock" "$workspace/common/$lock.lock"
done
cp prepare_build.py gate.hpp run.cpp watch.cpp independent.cpp run.py counter.py check_plan.py check_guard.py summarize.py "$workspace/gate/"
cp cost.cpp cost.hpp prepare_cost.py run_cost.py cost_summary.py probe_protocol.md prepare_early.py early_protocol.md early_summary.py tables.py "$workspace/gate/"
cd "$workspace/gate"
export TMPDIR="$PWD" PYTHONDONTWRITEBYTECODE=1
python - "$source_root/../data" <<'PY'
import sys,subprocess,hashlib,json,pathlib
inputs=json.loads(pathlib.Path('../base/recursive/scripts/sources.json').read_text())
for g in ('alpha','otc','epinions','pokec'):
    name=inputs[g]['file']
    src=pathlib.Path(sys.argv[1])/name
    out=pathlib.Path('../data')/name
    if src.is_file():out.symlink_to(src.resolve())
    elif g!='pokec':subprocess.run(['curl','-fSL','--retry','3',inputs[g]['url'],'-o',out],check=True)
    if out.is_file():
        with out.open('rb') as fp:assert hashlib.file_digest(fp,'sha256').hexdigest()==inputs[g]['sha256']
PY
python prepare_build.py
g++ -std=c++20 -O3 -DNDEBUG -I ../base/recursive/src independent.cpp -o build/independent
g++ -std=c++20 -O3 -DNDEBUG watch.cpp -o build/watch
oracle_cpu=$(python -c 'import os; print(max(os.sched_getaffinity(0)))')
python ../common/guard.py gate-oracle -- taskset -c "$oracle_cpu" build/check directed > logs/oracle.jsonl
python ../common/guard.py gate-counter -- taskset -c "$oracle_cpu" python counter.py > logs/counter.jsonl
python ../common/guard.py gate-plan -- taskset -c "$oracle_cpu" python check_plan.py > logs/plan.json
python ../common/guard.py gate-edges -- taskset -c "$oracle_cpu" python check_guard.py > logs/edge-cases.jsonl
if [[ ${1:-all} != --cost-only ]]; then
python ../common/guard.py gate-final-small -- python run.py alpha otc rings epinions > logs/small-run.log 2>&1
python ../common/data_run.py directed -- python run.py pokec > logs/big-run.log 2>&1
python summarize.py
diff -u "$source_root/validation.csv" validation.csv
diff -u "$source_root/structure.csv" structure.csv
fi
python prepare_cost.py
python ../common/guard.py gate-cost-oracle -- taskset -c "$oracle_cpu" build/costcheck directed >cost-logs/oracle.jsonl
python ../common/guard.py gate-cost -- python run_cost.py >cost-logs/paired.log 2>&1
python cost_summary.py
diff -u "$source_root/cost_structure.csv" cost_structure.csv
python prepare_early.py
python ../common/guard.py gate-early-oracle -- taskset -c "$oracle_cpu" build/earlycheck directed >early-logs/oracle.jsonl
python ../common/guard.py gate-early -- python build/run_early.py >early-logs/paired.log 2>&1
python early_summary.py
diff -u "$source_root/early_structure.csv" early_structure.csv
sha256sum logs/* cost-logs/* early-logs/* *.csv > checksums.txt
