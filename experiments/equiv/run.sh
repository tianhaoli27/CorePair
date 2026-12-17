#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export TMPDIR="$PWD" PYTHONDONTWRITEBYTECODE=1 LC_ALL=C
ulimit -v 524288
if test -f ../common/bench.lock; then
  exec 8<../common/bench.lock
  flock 8
fi
exe=$(mktemp ./check.XXXXXXXX)
trap 'rm -f "$exe"' EXIT
g++ -O3 -std=c++20 -Wall -Wextra -pedantic verify.cpp -o "$exe"
python3 instances.py "$@" | "$exe" examples.jsonl | tee results.jsonl
g++ -O3 -std=c++20 -Wall -Wextra -pedantic radius.cpp -o "$exe"
"$exe" | tee radius.jsonl
python3 summarize.py "$@"
sha256sum verify.cpp instances.py run.sh radius.cpp summarize.py results.jsonl radius.jsonl examples.jsonl nested.csv summary.csv > results.sha256
