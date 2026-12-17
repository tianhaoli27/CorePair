#!/usr/bin/env bash
# Replay the original clock receipts with their authenticated ledger inputs.
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
if (( $# < 1 || $# > 2 )); then
    echo 'Usage: verify.sh ARTIFACT_ROOT_OR_ZIP [SECOND_ROOT_OR_ZIP]' >&2
    exit 2
fi
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
# Stage only the recorded inputs. Current ledgers may have different citation
# records; the claims and paths used by this replay must still agree exactly.
replay() {
    python3 -B - "$1" "$2/input" <<'PY'
import csv, hashlib, io, sys, zipfile
from pathlib import Path
base, target = map(Path, sys.argv[1:])
root = Path.cwd()
z = zipfile.ZipFile(base) if base.is_file() else None

def read(name):
    return z.read(name) if z else (base/name).read_bytes()

def rows(data):
    records = list(csv.DictReader(io.StringIO(data.decode('utf-8-sig'))))
    result = {r['id']:r for r in records}
    assert len(result) == len(records)
    return result

with (root/'results/claim_links.csv').open() as f:
    ids = {r['id'] for r in csv.DictReader(f)}
for line in (root/'inputs.sha256').read_text().splitlines():
    expected, name = line.split(maxsplit=1)
    current = read(name)
    data = current
    if name in ('checks/claim-evidence.csv', 'checks/ledger-links.csv'):
        if hashlib.sha256(current).hexdigest() != expected:
            data = (root/'ledger'/Path(name).name).read_bytes()
            old, new = rows(data), rows(current)
            for key in ids:
                assert old[key] == new[key], (name, key)
    assert hashlib.sha256(data).hexdigest() == expected, name
    p = target/name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)
if z:
    z.close()
PY
    python3 -B trace.py --base "$2/input" --out "$2/output"
    diff -qr results "$2/output"
}
replay "$1" "$t/a"
echo 'Input 1 matches the supplied CSV files.'
if (( $# > 1 )); then
    replay "$2" "$t/b"
    diff -qr "$t/a/output" "$t/b/output"
    echo 'Input 2 produces byte-identical CSV files.'
fi
