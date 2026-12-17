#!/bin/bash
# Use in a NEW WORKING COPY. This command regenerates results/{raw,processed}/V.*.
set -euo pipefail
cd "$(dirname "$0")"
: "${NET:?Absolute directory with normalized graphs is required}"
export PYTHONDONTWRITEBYTECODE=1
unset PYTHONOPTIMIZE EXT BANKSEED PAIRCORE_FACTORS PAIRCORE_NODES
export BIN="$(mktemp -d)"
trap 'rm -rf "$BIN"' EXIT
taskset -c 2 true
uname -srmo
head -n 9 /proc/cpuinfo
head -n 3 /proc/meminfo
g++ --version | head -n 1
python3 --version
python3 scripts/inputs.py
python3 scripts/make_cv.py
g++ -pipe -std=c++20 -O3 -Isrc/pinned -Isrc/factors "$BIN/cv.cpp" -lcrypto -o "$BIN/cv"
sha256sum src/significance.cpp scripts/make_cv.py "$BIN/cv.cpp" "$BIN/cv" | sed "s|$BIN|BUILD|g"
python3 scripts/cv.py
python3 scripts/process.py
