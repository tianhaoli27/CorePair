#!/usr/bin/env bash
# Run in a separate sibling directory. Inputs and existing evidence are read-only.
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
wd=$(mktemp -d ../gs-repeat.XXXXXX)
echo "New run: $wd"
cp bench.cpp planB.cpp build.sh run_atlas.sh prepare.py upstream.json runner.py banks.py idle.py summarize.py "$wd"/
cd "$wd"
export TMPDIR="$PWD/tmp"
mkdir -p results tmp
name=$(basename "$PWD")
python3 ../common/guard.py "$name-build" -- bash build.sh
cp build/compiled.sha256 build/toolchain.txt results/
python3 ../common/guard.py "$name-atlas" -- bash run_atlas.sh >results/atlas.jsonl
python3 ../common/guard.py "$name-small" -- python3 runner.py points amazon 5 dblp 10
python3 ../common/data_run.py pokec -- python3 runner.py points pokec 24
python3 ../common/guard.py "$name-banks" -- python3 banks.py grqc 8 90 amazon 5 2048 dblp 10 2048
python3 ../common/guard.py "$name-idle" -- python3 idle.py
python3 summarize.py
find results -type f -print0 | sort -z | xargs -0 sha256sum >SHA256SUMS
sha256sum -c SHA256SUMS
