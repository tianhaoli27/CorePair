#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p tmp logs
export TMPDIR="$PWD/tmp"
flags=(-std=c++20 -march=native -O3 -I../base/validation/src -I../truss)
g++ --version|head -1
g++ "${flags[@]}" -c fast.cpp -o tmp/engine.o
g++ "${flags[@]}" -c main.cpp -o tmp/main.o
for f in core views truss family; do
  g++ "${flags[@]}" "$f.cpp" tmp/{main,engine}.o -o "tmp/fast-$f" -lcrypto
done
sha256sum *.cpp *.hpp tmp/fast-{core,truss,views,family} ../truss/{query.cpp,truss_api.hpp,compact.hpp} ../base/residual/pinned/{paircore_implicit.cpp,corepair_common.hpp} ../base/recursive/src/{pairs,view}.hpp ../base/validation/src/truss.cpp > logs/fast/compiled.sha256
rm tmp/{engine,main}.o
