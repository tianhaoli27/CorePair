#!/usr/bin/env bash
# No network calls. Every writer uses a private directory.
set -euo pipefail
cd "$(dirname "$0")"
unset PYTHONOPTIMIZE
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
mode=${1:-all}
T=$(mktemp -d)
trap 'rm -rf -- "$T"' EXIT
export TMPDIR="$T" MPLCONFIGDIR="$T/mpl"
integrity() { python3 -B scripts/verify_release.py; }
correctness() {
    bash local_join/verify.sh
    sh scripts/check_quick.sh "$T/quick"
    python3 -B validation/scripts/certificates.py --verify
    for n in logic cuts; do
        python3 -B "validation/scripts/$n.py" > "$T/$n.json"
        cmp "$T/$n.json" "validation/results/raw/$n.json"
        cat "$T/$n.json"
    done
    python3 -B checks/figure1.py > "$T/fig.json"
    cmp "$T/fig.json" checks/figure1.json
    g++ -pipe -O3 -std=c++20 validation/src/truss.cpp -o "$T/truss"
    g++ -pipe -O3 -std=c++20 -Ivalidation/src/compat/residual -Ivalidation/src/compat/views/src validation/src/decouple_atlas.cpp -o "$T/decouple"
    for i in truss decouple; do
        "$T/$i" <validation/counterexamples/atlas.txt > "$T/$i.json"
        cmp "$T/$i.json" "validation/results/raw/$i-oracle.json"
        cat "$T/$i.json"
    done
    g++ -pipe -std=c++20 -O3 -DNDEBUG recursive/src/oracle.cpp -o "$T/oracle"
    python3 -B recursive/scripts/make_atlas.py "$T/atlas.bin"
    "$T/oracle" atlas "$T/atlas.bin" > "$T/atlas.json"
    cmp "$T/atlas.json" recursive/results/offline-atlas.json
    "$T/oracle" directed > "$T/directed.json"
    cmp "$T/directed.json" recursive/results/innovation-oracle.json
    "$T/oracle" alias > "$T/alias.json"
    cat "$T/atlas.json" "$T/directed.json" "$T/alias.json"
    echo 'Level 2 passed. No production clocks were measured.'
}
case "$mode" in
 examples) bash scripts/check_examples.sh ;;
 measurements)
    bash experiments/verify.sh "$PWD"
    bash directory/verify.sh
    python3 -B scripts/measurements.py experiments directory "$T/measurements.tex"
    cmp "$T/measurements.tex" docs/tex/measurements.tex
    python3 -B scripts/check_current.py
    ;;
 integrity) integrity ;;
 correctness) correctness ;;
 all) integrity; correctness ;;
 archives) python3 -B scripts/recorded_checks.py ;;
 extended) python3 -B verify_pvldb_evidence.py ;;
 *) echo 'Usage: bash offline.sh [integrity|measurements|examples|correctness|all|archives|extended]' >&2; exit 2 ;;
esac
