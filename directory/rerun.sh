#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
unset PYTHONOPTIMIZE HEAP_COUNTS PAIRCORE_VERIFY_SHA256 PAIRCORE_NODES PAIRCORE_FACTORS
export PYTHONDONTWRITEBYTECODE=1
python3 -B -c 'import os,sys;assert sys.version_info>=(3,11) and 0 in os.sched_getaffinity(0) and "8573C" in open("/proc/cpuinfo").read()'
where=$(mktemp -d "$PWD/replica.XXXXXXXX")
printf 'New measurement directory %s\n' "$where"
cp -R idx common truss summarize.py "$where/"
cd "$where"
mkdir build inputs checks logs tmp
export TMPDIR="$PWD/tmp"
g++ -O3 -pipe -std=c++20 common/normalize.cpp -lz -o build/normalize
taskset -c 0 bash truss/build.sh
HEAP_COUNTS=1 python3 common/guard.py heap python3 common/input.py release truss/check.py
python3 common/guard.py probe python3 common/input.py release truss/check.py
bash idx/build.sh
python3 common/guard.py atlas taskset -c 0 build/check atlas >checks/atlas.json
python3 common/guard.py experiment python3 common/input.py index idx/runner.py run
python3 -B summarize.py
cmp ../results/capacity.csv results/capacity.csv
sha256sum logs/* results/* checks/*.json >measurement.sha256
echo 'Validated capacity and result fingerprints. Independent timing files are under results/.'
