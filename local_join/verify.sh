#!/usr/bin/env bash
set -euo pipefail
if (( $# > 1 )); then echo 'Usage: bash verify.sh [path-to-graphs]' >&2; exit 1; fi
graphs=-
if (( $# )); then graphs=$(cd "$1" && pwd); fi
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
if [[ -f SHA256SUMS ]]; then sha256sum --strict --quiet -c SHA256SUMS; fi
python3 -B summarize.py
python3 -B family.py 3 4 5 8 16 32 64
python3 -B build.py "$work"
"$work/exhaustive" | tee "$work/exhaustive.txt"
diff -u results/exhaustive.txt "$work/exhaustive.txt"
"$work/join" atlas atlas.txt | tee "$work/atlas.txt"
diff -u results/atlas.txt "$work/atlas.txt"
if [[ $graphs != - ]]; then
    python3 -B - "$graphs" <<'PY'
import hashlib, json, sys, pathlib
for entry in json.loads(pathlib.Path('datasets.json').read_text()):
    file = pathlib.Path(sys.argv[1])/entry['dataset']/'graph.u32'
    if hashlib.sha256(file.read_bytes()).hexdigest()!=entry['edge_file_sha256']:
        raise SystemExit(f'Unexpected normalized bytes for {file}')
PY
    cp results/counts.csv "$work/expected.csv"
else
    head -n 7 results/counts.csv >"$work/expected.csv"
fi
"$work/join" "$graphs" 0 >"$work/counts.csv"
diff -u "$work/expected.csv" "$work/counts.csv"
printf 'All selected checks passed. Graph root = %s\n' "$graphs"
