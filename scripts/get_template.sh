#!/usr/bin/env bash
# Online dependency preparation only. The local paper-source directory works too.
set -euo pipefail
R=$(cd "$(dirname "$0")/.." && pwd)
D=$(realpath -m -- "${1:?choose a new template directory}")
if [[ -e "$D" ]]; then echo 'Template directory already exists' >&2; exit 2; fi
T=$(mktemp -d)
trap 'rm -rf -- "$T"' EXIT
git clone -q --bare https://github.com/vldbproceedings/VLDB-Template.git "$T/upstream"
rev=39c95f5c6fcbe652a83be24e4eff8f2134cd3fbc
git -C "$T/upstream" cat-file -e "$rev^{commit}"
for f in pvldb.sty acmart.cls; do git -C "$T/upstream" show "$rev:$f" > "$T/$f"; done
(cd "$T"; sha256sum --strict -c "$R/checks/template.sha256")
mkdir -p "$(dirname "$D")"
mkdir "$D"
cp "$T/pvldb.sty" "$T/acmart.cls" "$D/"
