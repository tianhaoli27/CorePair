#!/bin/sh
set -eu
cd "$(dirname "$0")"

export LC_ALL=C TZ=UTC
export SOURCE_DATE_EPOCH=1796515200 FORCE_SOURCE_DATE=1
mkdir -p build
rm -f build/CorePair_PVLDB.aux build/CorePair_PVLDB.bbl
typeset_paper() {
    pdflatex -no-shell-escape -halt-on-error -file-line-error \
        -interaction=nonstopmode -jobname=CorePair_PVLDB \
        -output-directory=build main.tex
}

typeset_paper
bibtex build/CorePair_PVLDB
for pass in 1 2 3 4; do
    typeset_paper
done
