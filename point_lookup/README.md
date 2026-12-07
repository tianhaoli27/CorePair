# Resident point queries on AstroPh 10

The trace contains the 52 ordered two-deletion requests from the archived AstroPh correctness comparison. They cover 49 distinct unordered pairs. Each input line contains the archived row number, two zero-based core-edge IDs and the expected sorted canonical vertex IDs. Rows with three fields have an empty answer. The source trace is `raw/external_core/astro/queries.csv` in the nested original census archive.

Both routes start from the same induced 10-core with 8,177 vertices and 158,774 edges. The CorePair route calls the released `Index::decode`. The adapter calls the unmodified sequential Guo–Sekerinski `EdgeRemove` twice, scans the core-number vector in canonical order and emits each vertex that falls below 10. The clock includes both deletions and the scan. Factor decoding includes lookup, merging the support and writing canonical IDs to the result vector. Snapshot construction, index opening, rebuilding the maintainer state before each paired trial, validation and output to disk occur outside the clocks. The measurements describe this adapter and these archived requests.

One untimed pass precedes six timed passes. A seed-71 shuffle sets the order of each pass. Each route runs first three times per request on one logical CPU. Both routes have preallocated output vectors. They returned the archived sorted answer on all 312 paired observations. The two route columns in `observations.csv` are nanoseconds. The reported percentiles use nearest rank over all 312 observations per route.

| Route | P50 (µs) | P99 (µs) |
| --- | ---: | ---: |
| CorePair factor lookup | 1.101 | 28.750 |
| Two Guo–Sekerinski deletions and sorted projection | 9.477 | 85.567 |

This pilot uses a mixture of archived correctness requests. Table 5 reports results by stratum under its own sampling and timing protocol. The machine, compiler, flags, trace and source fingerprints for this run are in `summary.json`.

An offline check compares the trace with the archived external answers and recomputes the reported percentiles from the six paired passes. Run `python3 -B point_lookup/verify.py` from the repository root.

## Reproduce

Use a Linux x86-64 host with GCC, OpenMP, OpenSSL and Python. Run the commands below from the root of this artifact. The adapter builds against the cited maintainer revision.

```sh
repo=$PWD
here="$repo/point_lookup"
case_dir=$(mktemp -d)
git clone -q https://github.com/Itisben/Parallel-CoreMaint.git "$case_dir/maintainer"
git -C "$case_dir/maintainer" checkout -q --detach cd488d838ddc31474242d0e3006aaaed08bbd57a
upstream="$case_dir/maintainer/core-maint"
sh "$repo/build.sh" "$case_dir/bin"
python3 -B "$repo/inputs/prepare_graphs.py" --work "$case_dir/data" astro
PAIRCORE_FACTORS="$case_dir/index" "$case_dir/bin/build_factors" \
  "$case_dir/data/graphs/astro/graph.u32" 10 0 71 indexstar 1 > "$case_dir/build.csv"
g++ -std=gnu++20 -O3 -DNDEBUG -fopenmp -fpermissive \
  -ffunction-sections -fdata-sections -Wno-deprecated-declarations \
  -I"$upstream" -I"$upstream/gm_graph/inc" -I"$repo/factors" \
  "$here/point_check.cpp" "$upstream/ours-csr-new/seq-csr-new.cpp" \
  "$upstream/gadget/gadget.cc" -Wl,--gc-sections -lcrypto -o "$case_dir/point_check"
point_cpu=$(python3 -c 'import os; print(min(os.sched_getaffinity(0)))')
OMP_NUM_THREADS=1 taskset -c "$point_cpu" "$case_dir/point_check" \
  "$case_dir/index" "$here/queries.txt" > "$case_dir/observations.csv"
```

The driver exits with an error if either implementation disagrees with the archived vertex list.
