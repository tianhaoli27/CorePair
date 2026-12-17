#!/bin/bash
set -eu
cd "$(dirname "$0")"
mkdir -p tmp gen logs
export TMPDIR="$PWD/tmp" PYTHONDONTWRITEBYTECODE=1
python3 ../base/factors/prepare_exporter.py ../base/stress/engines gen
cp ../base/factors/index.hpp gen/
python3 - <<'PY'
import pathlib,gzip
p=pathlib.Path
f=p('../base/weights/weighted.cpp').read_text()
assert f.count('struct Plan {')==f.count('Ledger factor_project(')==1
p('gen/moments.hpp').write_text('using U32=uint32_t;\nconstexpr U32 silent_flag=1U<<31;\n'+f[f.index('struct Plan {'):f.index('Ledger factor_project(')]+p('../base/mixed/factor_projection.hpp').read_text())
with gzip.open('../base/weights/atlas/atlas.dat.gz','rt') as z: p('gen/atlas.txt').write_text(z.read())
PY
CXXFLAGS=(-std=c++20 -O3 -march=native -Wall -Wextra -Wno-unused-parameter -Igen)
g++ "${CXXFLAGS[@]}" gen/build_factors.cpp -lcrypto -o gen/original
g++ "${CXXFLAGS[@]}" main.cpp -lcrypto -o gen/support
g++ --version | head -1
sha256sum main.cpp project.hpp gen/{support,original,build_factors.cpp,index.hpp,corepair_common.hpp,moments.hpp} ../base/{weights/weighted.cpp,mixed/factor_projection.hpp,factors/prepare_exporter.py} > logs/compiler.sha256

