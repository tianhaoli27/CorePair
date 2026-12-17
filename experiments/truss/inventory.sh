#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export TMPDIR=$PWD PYTHONDONTWRITEBYTECODE=1
limit=$(ulimit -Sv)
if [[ "$limit" == unlimited || "$limit" -gt 2097152 ]]; then ulimit -Sv 2097152; fi
mkdir -p logs
test ! -f logs/inventory.jsonl
g++ -std=c++20 -O3 -march=native -I../base/validation/src inventory.cpp -lcrypto -o inventory
for z in grqc:4 astro:7 amazon:5 dblp:5; do
    graph=${z%:*}
    k=${z#*:}
    for mode in 2048 0; do
        flock ../common/bench.lock ./inventory ../data/"$graph".u32 "$k" "$mode"
    done
done | tee logs/inventory.jsonl

