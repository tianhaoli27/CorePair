#!/usr/bin/env bash
# Run in a fresh copy. Existing logs are preserved.
set -euo pipefail
cd "$(dirname "$0")"
export TMPDIR=$PWD PYTHONDONTWRITEBYTECODE=1
mkdir -p logs
if test -n "$(ls -A logs)"; then
    echo "Run this script from a fresh copy with an empty logs directory." >&2
    exit 2
fi
for g in grqc amazon dblp astro; do test -s "../data/$g.u32"; done
test -f ../checks/sources.json
for v in v1 v2; do
    python ../common/guard.py "truss-build-$v" -- taskset -c 7 ./build.sh "$v"
    python ../common/guard.py "truss-check-$v" -- ./oracle.sh "$v"
    if [[ $v == v1 ]]; then
        for g in grqc astro amazon dblp; do
            for k in 4 5 7 10; do ./v1 "../data/$g.u32" "$k" 0 shape; done
        done >logs/structure.txt
    fi
    python ../common/guard.py "truss-run-$v" -- python run.py "$v"
done
{
    g++ --version | sed -n '1p'
    python --version
    pkg-config --modversion openssl
    grep -m 1 'model name' /proc/cpuinfo
    grep 'Cpus_allowed_list' /proc/self/status
    echo 'g++ -std=c++20 -O3 -march=native -I../base/validation/src query.cpp -lcrypto -o v1'
    echo 'g++ -std=c++20 -O3 -march=native -I../base/validation/src -DCOMPACT query.cpp -lcrypto -o v2'
    sha256sum v1 v2 query.cpp compact.hpp ../base/validation/src/truss.cpp ../base/validation/counterexamples/atlas.txt
} >logs/build.txt
python summarize.py
python ../common/guard.py truss-shape -- taskset -c 7 ./inventory.sh
python ../common/guard.py truss-small -- ./small.sh
python explain.py
sha256sum logs/* > measurements.sha256
