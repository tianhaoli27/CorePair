#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
: "$BIN"
mkdir -p "$BIN"
export PYTHONDONTWRITEBYTECODE=1
compat="$PWD/src/compat"
CXX=(g++ -pipe -std=c++20 -O3)
"${CXX[@]}" src/truss.cpp -o "$BIN/truss"
"${CXX[@]}" src/reuse.cpp -o "$BIN/reuse"
"${CXX[@]}" -I"$compat/views/src" src/transfer.cpp -o "$BIN/transfer"
"${CXX[@]}" "$compat/views/src/triple_rows.cpp" -o "$BIN/triple"
"${CXX[@]}" -I"$compat/residual" src/native.cpp -o "$BIN/native"
python3 scripts/make_cv.py
for unit in src/significance.cpp "$BIN/cv.cpp"; do
  tag=sig
  if [[ "$unit" == "$BIN/cv.cpp" ]]; then tag=cv; fi
  "${CXX[@]}" -I"$compat/residual/pinned" -I"$compat/factors" "$unit" -lcrypto -o "$BIN/$tag"
done
"${CXX[@]}" "$compat/inputs/normalize.cpp" -o "$BIN/normalize"
python3 "$compat/factors/prepare_exporter.py" "$compat/residual/pinned" "$BIN/export"
"${CXX[@]}" "$BIN/export/build_factors.cpp" -lcrypto -o "$BIN/exporter"
for unit in decouple decouple_atlas; do
 g++ -pipe -std=c++20 -O3 -I"$compat/residual" -I"$compat/views/src" "src/$unit.cpp" -o "$BIN/$unit"
done
g++ -pipe -std=c++20 -O3 -DFOCAL -I"$compat/residual" -I"$compat/views/src" src/decouple.cpp -o "$BIN/decouple2"
