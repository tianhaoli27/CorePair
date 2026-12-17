#!/usr/bin/env bash
# Create an empty measurement directory beside the caller's existing inputs.
set -euo pipefail
cd "$(dirname "$0")"
if [[ $# != 2 ]];then echo 'Use bash prepare.sh BASE_DIRECTORY NEW_DIRECTORY' >&2;exit 2;fi
base=$(realpath "$1")
test -f "$base/MANIFEST.sha256"
cmp "$base/MANIFEST.sha256" "$base/SHA256SUMS"
(cd "$base" && sha256sum --strict --quiet -c MANIFEST.sha256)
mkdir -- "$2"
w=$(realpath "$2")
mkdir -p "$w"/{checks/guard,data,truss,cut,support}
ln -s "$base" "$w/base"
cp -a common equiv gs gate parallel "$w/"
cp checks/packed-ledgers.json checks/source_names.json "$w/checks"
cp truss/*.{sh,py,hpp,cpp} "$w/truss/"
cp cut/*.{sh,py,hpp,cpp} "$w/cut/"
cp support/*.{sh,py,hpp,cpp} "$w/support/"
printf 'New measurement directory: %s\n' "$w"

