#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
export TMPDIR=$PWD PYTHONDONTWRITEBYTECODE=1
ulimit -c 0
ulimit -v 1048576
target=$(mktemp -d "$PWD"/.check.XXXXXXXX)
trap 'rm -rf -- "$target"' EXIT
exec 9>>../common/bench.lock
flock -x 9
test -r blocks.cpp
file=../base/validation/counterexamples/atlas.txt
sha256sum api.hpp blocks.cpp test.cpp test.sh "$file" >&2
g++ --version | head -n1 >&2
g++ -std=c++20 -O3 -march=native -DCERTIFY test.cpp blocks.cpp -lcrypto -o "$target/recount"
"$target/recount" "$file"
