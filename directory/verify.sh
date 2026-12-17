#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
unset PYTHONOPTIMIZE
export PYTHONDONTWRITEBYTECODE=1
sha256sum -c --strict --quiet SHA256SUMS
where=$(mktemp -d)
trap 'rm -rf -- "$where"' EXIT
python3 -B summarize.py "$where"
for f in results/*; do cmp "$f" "$where/$(basename "$f")"; done
echo 'Verified file digests, timing records, decoded answer signatures, and regenerated tables.'
