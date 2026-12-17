#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export TMPDIR=$PWD PYTHONDONTWRITEBYTECODE=1 
mkdir -p logs
ref="${BASE:-../base}/validation"
echo '832cbd29e4833b721337cea97b00543fd16e6577244699d4254c356867e85078  truss.cpp' | (cd "$ref/src"; sha256sum -c -)
echo '22b1aab0a3d8052d09c531fccae0b5207c12a78c0363f4a350521e9478a3ec6b  atlas.txt' | (cd "$ref/counterexamples"; sha256sum -c -)
flags=(-std=c++20 -O3 -march=native -I"$ref/src")
if [[ "${1:-all}" != v2 ]]; then
  g++ "${flags[@]}" query.cpp -lcrypto -o v1
  ./v1 < "$ref/counterexamples/atlas.txt" |tee logs/atlas-v1.json
fi
if [[ "${1:-all}" != v1 ]]; then
  g++ "${flags[@]}" -DCOMPACT query.cpp -lcrypto -o v2
  ./v2 < "$ref/counterexamples/atlas.txt" |tee logs/atlas-v2.json
fi
