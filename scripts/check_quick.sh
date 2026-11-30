#!/bin/sh
# Rebuild the engines and check the small offline oracles.
set -eu
root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
mkdir -p "${1:-"$root/.work/quick"}"
work=$(CDPATH= cd -- "${1:-"$root/.work/quick"}" && pwd)
archived="$root/bin"
case "$work" in
    "$archived"|"$archived/"*) echo 'Choose a work directory outside the archived bin/.' >&2; exit 2 ;;
esac
cd "$root"
cmp SHA256SUMS MANIFEST.sha256
sha256sum --strict --quiet -c SHA256SUMS
sh build.sh "$work/bin"
cpu=$(python3 -c 'import os; print(min(os.sched_getaffinity(0)))')
python3 -B factors/check_small.py --solver "$work/bin/build_factors" \
    --point "$work/bin/point" --out "$work/points" --cpu "$cpu"
cmp "$work/points/small_points.csv" factors/results/small_points.csv
cmp "$work/points/small_points.json" factors/results/small_points.json

g++ -O3 -DNDEBUG -std=c++20 residual/residual_corona.cpp -o "$work/bin/residual_corona"
g++ -O3 -DNDEBUG -std=c++20 residual/residual_guarded.cpp -o "$work/bin/residual_guarded"
python3 -B review/fixture_checks.py --factor-include "$root/factors" \
    --exporter "$work/bin/build_factors" --residual "$work/bin/residual_corona" \
    --residual-guarded "$work/bin/residual_guarded" --weighted "$work/bin/weighted" \
    --out "$work/fixtures.json"
cmp "$work/fixtures.json" review/fixtures.json

python3 -B review/check_index_identity.py --builder "$work/bin/build_factors" \
    --weighted-file "$work/bin/weighted_file" --session "$work/bin/session" \
    --scratch "$work" > "$work/index_identity.json"
cmp "$work/index_identity.json" review/index_identity.json
printf 'CorePair quick checks passed. Receipts: %s\n' "$work"
