#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
src="$PWD"
out=$(mktemp -d "$PWD/replicate-pokec.XXXXXXXX")
printf 'New measurement directory: %s/gate/pokec_cost\n' "$out"
mkdir -p "$out"/{data,common,gate/pokec_cost}
ln -s "$(realpath ../base)" "$out/base"
cp ../common/{guard.py,data_run.py,small.py,normalize.cpp} "$out/common/"
for lock in bench large; do ln -s "$src/../common/$lock.lock" "$out/common/$lock.lock"; done
if test -f ../data/soc-pokec-relationships.txt.gz; then
    ln -s "$(realpath ../data/soc-pokec-relationships.txt.gz)" "$out/data/"
fi
cp prepare_build.py gate.hpp run.cpp watch.cpp independent.cpp run.py cost.cpp cost.hpp prepare_cost.py run_cost.py probe_protocol.md prepare_early.py early_protocol.md "$out/gate/"
cp pokec_cost/execute.py pokec_cost/summarize.py pokec_cost/render.py "$out/gate/pokec_cost/"
cd "$out/gate"
export TMPDIR="$PWD" PYTHONDONTWRITEBYTECODE=1
python prepare_build.py
g++ -std=c++20 -O3 -DNDEBUG -I ../base/recursive/src independent.cpp -o build/independent
g++ -std=c++20 -O3 -DNDEBUG watch.cpp -o build/watch
oracle_cpu=$(python -c 'import os; print(max(os.sched_getaffinity(0)))')
python ../common/guard.py gate-oracle -- taskset -c "$oracle_cpu" build/check directed >logs/oracle.jsonl
python prepare_early.py
python ../common/guard.py gate-early-oracle -- taskset -c "$oracle_cpu" build/earlycheck directed >early-logs/oracle.jsonl
cd pokec_cost
python ../../common/data_run.py directed -- python execute.py >status.log 2>&1
python summarize.py
python render.py
sha256sum execute.py summarize.py render.py status.log records.jsonl *.csv >SHA256SUMS
