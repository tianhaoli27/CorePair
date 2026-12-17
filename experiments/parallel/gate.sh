#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export TMPDIR=$PWD OMP_DYNAMIC=false OMP_WAIT_POLICY=active OMP_PROC_BIND=false OPENBLAS_NUM_THREADS=1
dest="$1"
mkdir -p "$dest"
test ! -e "$dest/atlas.jsonl"
for t in 1 2 4 8; do
 ./cpomp atlas "$t" < ../base/validation/counterexamples/atlas.txt |tee -a "$dest/atlas.jsonl"
done
for inputs in 'amazon 5 2048' 'dblp 10 2048' 'grqc 8 90' 'astro 10 0'; do
 read -r g k b <<<"$inputs"
 ./cpomp check ../data/$g.u32 "$k" "$b" 7117 8 |tee "$dest/check-$g-$k-$b.jsonl"
done
sha256sum cpomp cpomp.cpp scratch.hpp ../base/residual/pinned/{paircore_implicit.cpp,corepair_common.hpp} ../base/validation/counterexamples/atlas.txt > "$dest/gate.sha256"
