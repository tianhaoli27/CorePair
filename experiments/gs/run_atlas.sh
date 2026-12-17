#!/bin/bash
set -eu
cd "$(dirname "$0")"
exec 7>>../common/bench.lock
flock 7
for t in 1 2 4 8;do
    OMP_NUM_THREADS=$t OMP_PROC_BIND=false taskset -c 0-7 build/planB atlas "$t" < ../base/validation/counterexamples/atlas.txt
done
