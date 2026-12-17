#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
mkdir -p build results tmp
export TMPDIR=$PWD/tmp PYTHONDONTWRITEBYTECODE=1
python3 -B prepare.py
flags=(-std=c++20 -march=native -O3 -DNDEBUG -fopenmp -fpermissive -Wno-deprecated-declarations -Wno-register -ffunction-sections -fdata-sections -Ibuild -Icore-maint -Icore-maint/ours-csr-new -Icore-maint/gm_graph/inc -I../base/factors)
for module in gseq gpar gadget build_factors bench; do
    case "$module" in
    gadget) file=core-maint/gadget/gadget.cc;;
    bench) file=bench.cpp;;
    *) file=build/$module.cpp;;
    esac
    if [[ -f "$file" ]]; then g++ "${flags[@]}" -c "$file" -o build/"$module".o; fi
done
g++ -fopenmp -Wl,--gc-sections build/build_factors.o -lcrypto -o build/build_factors
if test -f build/bench.o; then g++ -fopenmp -Wl,--gc-sections build/{bench,gseq,gpar,gadget}.o -lcrypto -o build/bench; fi
g++ -std=c++20 -O3 -DNDEBUG -march=native -Wall -Wextra -fopenmp -I../base/residual/pinned planB.cpp -o build/planB -lcrypto
g++ --version | head -1 >build/toolchain.txt
sha256sum build/planB planB.cpp build/build_factors build/bench bench.cpp prepare.py build.sh > build/compiled.sha256
