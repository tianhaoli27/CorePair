#!/bin/sh
# Build the exact measurement entry points. OUT may be outside the source tree.
set -eu
root=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
out=${1:-"$root/bin"}
mkdir -p "$out"
out=$(CDPATH= cd -- "$out" && pwd)
cd "$root"
python3 -B factors/prepare_exporter.py stress/engines "$out/exporter"
compile() { g++ -O3 -DNDEBUG -std=c++20 "$@" -lcrypto; }
compile -I stress/engines "$out/exporter/build_factors.cpp" -o "$out/build_factors"
compile -I stress/engines factors/point.cpp -o "$out/point"
compile -I residual/frozen mixed/session.cpp -o "$out/session"
compile -I residual/frozen mixed/weighted_rca.cpp -o "$out/weighted_rca"
compile -I stress/engines weights/weighted_file.cpp -o "$out/weighted_file"
compile -I stress/engines weights/weighted.cpp -o "$out/weighted"
compile -I stress/engines stress/engines/paircore_implicit.cpp -o "$out/implicit"
compile factors/clock_control.cpp -o "$out/clock_control"
