#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export TMPDIR=$PWD PYTHONDONTWRITEBYTECODE=1
limit=$(ulimit -Sv)
if [[ "$limit" == unlimited || "$limit" -gt 2100000 ]]; then ulimit -Sv 2100000; fi
v=$1
test -e "logs/atlas-$v.json"
for z in grqc:4 amazon:5 dblp:5 astro:7; do
 name=${z%:*}
 k=${z#*:}
 f=logs/oracle-$v-$name.json
 test -s "$f" && continue
 taskset -c 7 ./"$v" ../data/"$name".u32 "$k" 512 oracle > "$f".tmp
 mv "$f".tmp "$f"
 cat "$f"
done
