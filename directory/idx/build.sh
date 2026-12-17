#!/bin/bash
set -euo pipefail
export TMPDIR="$PWD/tmp"
python3 idx/derive.py
flags=(-std=c++20 -pipe -O3 -march=native -Wall -Wextra -Wno-unused-parameter -Ibuild -Iidx -Iidx/gen)
g++ "${flags[@]}" idx/gen/build_factors.cpp -lcrypto -o build/standard
g++ "${flags[@]}" build/emit.cpp -lcrypto -o build/direct
if [[ "${1:-}" == writer ]];then exit 0;fi
g++ "${flags[@]}" idx/check.cpp -lcrypto -o build/check
g++ "${flags[@]}" idx/session.cpp -lcrypto -o build/session
sha256sum build/{standard,direct,session,check,normalize} > checks/readers.sha256
