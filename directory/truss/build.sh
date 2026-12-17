#!/bin/bash
set -euo pipefail
python3 truss/instrument.py
flags=(-std=c++20 -pipe -march=native -O3 -Ibuild -Itruss/cut -Itruss/truss -Itruss)
g++ "${flags[@]}" -DCERTIFY truss/cut/{test,fast}.cpp -lcrypto -o build/recount
build/recount truss/src/atlas.txt > checks/recount.jsonl
g++ -pipe -std=c++20 -O3 -march=native -DCOMPACT -Itruss/src truss/truss/query.cpp -lcrypto -o build/atlas
build/atlas <truss/src/atlas.txt >checks/truss.json
g++ "${flags[@]}" build/probe.cpp truss/cut/{main,fast}.cpp -o build/probe -lcrypto
sha256sum build/probe build/recount build/atlas >checks/diag.sha256
