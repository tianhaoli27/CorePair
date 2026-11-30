#!/bin/sh
# Build the measurement entry points in a work directory.
set -eu
root=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
out=${1:-"$root/.work/bin"}
mkdir -p "$out"
out=$(CDPATH= cd -- "$out" && pwd)
case "$out" in
    "$root/bin"|"$root/bin/"*)
        echo "Choose a build output outside the archived bin/ directory." >&2
        exit 2
        ;;
esac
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
