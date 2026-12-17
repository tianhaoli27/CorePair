#!/bin/bash
set -eu
cd "$(dirname "$0")"
export TMPDIR=$PWD
g++ -std=c++20 -O3 -DNDEBUG -march=native -Wall -Wextra -fopenmp -I../base/residual/pinned cpomp.cpp -o cpomp -lcrypto
