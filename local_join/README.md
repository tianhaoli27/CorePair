# CorePair | Local grouping and independent checks

This extension accompanies Section 3.1, Section 5, Table 3(b) and Table S25. The [base snapshot](https://github.com/tianhaoli27/CorePair/tree/b7c152967b940b86cd9afee1a335e4d5757fc001) contains the other experiments. The article uses the original Plan B loop outside the three-way comparison.

## Start here

Use Linux on x86-64, Python 3.12 and GCC 14.2 with C++20 support. Run from this directory. These commands are offline and require no Python packages.

```bash
python3 summarize.py
bash verify.sh
```

The first command regenerates both table bodies in memory and checks them against the supplied TeX. The second checks file digests, tests the construction with a separate Python peel, compiles the serial engine and the subset enumerator, runs the Atlas comparisons and verifies the six cycle rows of the counts file. It writes build products to a temporary directory.

Expected totals include 1,831,590 pairs from 33,867 labeled graphs and 9,378 matched Atlas banks. The latter compare the three implementations of Plan B. The former check the mathematical identities using an independent subset enumerator. Repeated tests on the same snapshot are included in the count of substitution contexts.

## Include the three full real banks

Use the base repository at revision `b7c152967b940b86cd9afee1a335e4d5757fc001`. Set BASE to the local root. The normalizer accepts the three published SNAP files under `$WORK/sources` or fetches them on demand. Data source URLs and checksums are in `datasets.json`. Follow the base repository's REPRODUCIBILITY.md for the normalization toolchain and citations. The normalization step is the only one here that can use the network.

```bash
BASE=/path/to/CorePair
WORK=$(mktemp -d)
python3 -B "$BASE/inputs/prepare_graphs.py" --work "$WORK" astro amazon dblp
bash verify.sh "$WORK/graphs"
```

For previously prepared graphs, pass the directory containing `amazon/graph.u32`, `astro/graph.u32` and `dblp/graph.u32` directly to verify.sh. The script checks all three byte digests and all nine rows of counts.csv. The program uses every core edge on the real graphs. The cycle bank has one specified edge per branch.

## Measure on another machine

Choose one available logical CPU. The recorded campaign used CPU 8 on an AMD EPYC 9V74 under Linux, GCC 14.2 and `-std=c++20 -O3`. Use an empty temporary working directory so the recorded files stay intact.

```bash
CPU=8
D=$(mktemp -d)
python3 build.py "$D"
taskset -c "$CPU" "$D/join" "$WORK/graphs" 12 > "$D/paired.csv"
python3 summarize.py --timings "$D/paired.csv"
```

To time only the cycle cases, substitute a single dash for the graph directory. The summary script expects all nine cases and 12 rounds. The runner records one row per matched triple. In the order field, 0 means plain, 1 eager (`grouped`) and 2 delayed (`lazy`). Treat this field as a three-character string. Each case uses an untimed check followed by all six orders twice. Medians include every measured round. The process keeps profiles resident and measures one invocation of the query function at a time, including instrumentation. Timings vary with the host and allocator. Use exact counts to check replication.

## What is shared

- `src/paircore_implicit.cpp` and `src/corepair_common.hpp` match the base snapshot's stress/engines sources byte for byte. `build.py` keeps the original loop as mode 0 and inserts two alternatives at compile time. Inspect the generated matched.cpp in the build directory.
- `src/row_join.hpp` sorts equal loss vectors together. The eager join tests block pairs. The delayed join switches after a completed outer iteration once the row has incurred at least as many failed tests as postings. Both retain the original key space, silent handling and replay code.
- `src/driver.hpp` checks full nonstar key sets before timing. It also compares per-vertex excess counts, hits, adjacency probes and replay totals. `family.py` uses its own queue-based peel. `src/exhaustive.cpp` computes cores by induced-subset enumeration, separately from both.
- `results/paired.csv` contains 108 matched timing triples. `results/counts.csv` contains work counters. The Atlas and exhaustive summaries are in the two text files in results.
- `results/maintenance/*.bank.jsonl` are unmodified archived records from experiments/gs/results in the base snapshot. The independent comparator uses the seq route with one or eight private worker states. Correctness gates check Q and output hashes. Timed comparisons use wall_ns with three processes per method and worker count. This is the Xeon comparison from Table S18, not a time from the new EPYC campaign.
- `atlas.txt` is the fixture from validation/counterexamples in the base snapshot. See ATLAS_LICENSE.txt and LICENSE. See the base repository for additional third-party notices.

## Map to the paper

| Revised exhibit | Source |
| --- | --- |
| Figure 1 | The same six-vertex graph as the base example, drawn anew in TikZ. The LaTeX source includes checks/figure1.py. |
| Figure 3 | Base Figure 4, attribution and transfer of stars |
| Figure 4 | Base Figure 3, screening and ranking |
| Table 3(a) | Base Table 3 |
| Table 3(b) | Base Table S18 and the three archived bank records |
| Section 4.3 | Independent labeled-graph census in src/exhaustive.cpp |
| Proposition 8, Section 5, Table S25 | Local grouping, cycle family, real banks and timing triples in this directory |
| Other numbered tables and figures | Base EXHIBITS.md and Tables S1–S24 in the accompanying technical notes |

The 15-page technical notes travel with this directory. Base snapshot digests and exhibit page numbers refer to that snapshot. This directory has its own SHA256SUMS.
