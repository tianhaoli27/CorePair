#!/usr/bin/env bash
# Non-network build. Never replace measured binaries.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
out=$(realpath -m -- "${1:?supply an unused build directory}")
test ! -e "$out" || { echo "New build directory required" >&2; exit 2; }
export PYTHONDONTWRITEBYTECODE=1
unset PYTHONOPTIMIZE
mkdir -p "$out"/{controls,ordered,views}
cp -R "$root/recursive/"{scripts,src} "$out/views/"
python3 -B "$out/views/scripts/build.py"
python3 -B "$root/scripts/build_native_local.py" "$out/views"
BIN="$out/controls" bash "$root/validation/scripts/build.sh"
BIN="$out/ordered" python3 -B "$root/sampling/scripts/make_cv.py"
g++ -O3 -pipe -std=c++20 -I"$root/sampling/src/pinned" -I"$root/sampling/src/factors" \
  "$out/ordered/cv.cpp" -lcrypto -o "$out/ordered/cv"
echo "All standalone extensions built. The upstream GS targets use a separate, pinned build."
