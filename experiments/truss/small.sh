#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export TMPDIR=$PWD PYTHONDONTWRITEBYTECODE=1
for m in 64 128; do
    f=logs/oracle-small-$m.json
    test ! -e "$f"
    flock ../common/bench.lock taskset -c 7 ./v2 ../data/grqc.u32 4 "$m" oracle > "$f".tmp
    mv "$f".tmp "$f"
done
python run.py small
