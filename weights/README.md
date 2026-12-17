# Reweighting and restricted banks

Run this check from the root of the final artifact. It uses Python's standard library.

~~~sh
python3 -B weights/verify_weights.py
~~~

The verifier recomputes the phase-model table, budgeted bank table and fresh end-to-end batch medians from raw process outputs. It checks real per-vertex table hashes, original full-bank hashes, all independent small-graph answer totals and representative compressed node tables. Timing measurements are reproduced by the commands below. The complete normalized graphs and large indexes are regenerated locally.

## Run a query with your own weights

Build the compact index as described in `factors/README.md`. In the index's `edges.bin`, array position is the permanent core-edge ID. Supply one little-endian unsigned 32-bit integer per array position in a file such as `weights.u32`. An entry of zero excludes the edge. Weights can be arbitrary nonnegative integers representable by that type.

~~~sh
mkdir -p replay
g++ -std=c++20 -O3 -DNDEBUG -I stress/engines weights/weighted_file.cpp -o replay/weighted_file -lcrypto
replay/weighted_file resident replay/index/amazon5 5 weights.u32 weighted_nodes.csv
~~~

The output columns use the same names as the unit-weight ledger so that unit-weight CSVs can be checked byte for byte. With custom weights, `a_single` is the sum of weights of singleton causes, `b_union_correction` is the sum of pair products over excess causes, and `all_pair_losses` is the sum over every pair that expels the target. The reader returns the sum of all eligible pair weights in `pair_mass`. Divide the last node column by this denominator for a probability when it is positive. A bank with fewer than two positive-weight edges yields zero pair-loss mass. The resident reader opens only the factor files. A `direct` mode accepts the normalized original graph in place of the index and solves the same query by weighted core profiling and replay.

For each active group the reader accumulates its edge-weight sum and sum of squares. It adds those two moments to the targets in the singleton list. If U and U2 are the bank moments and A and A2 are the singleton-cause moments for a target, its ordinary pair mass is `((U*U-U2)-((U-A)*(U-A)-(U2-A2)))/2`. A corrected group pair contributes the product of its group sums to its excess list. A silent center contributes half the difference between the square of the incident-weight sum and the sum of incident-weight squares to its closure. Silent raw tokens have the weight of their single edge. All arithmetic in these moments and per-target masses is unsigned 128-bit. Global sums use a conservative fit test followed by checked addition if the bound exceeds 128 bits. Out-of-range input vector lengths are rejected.

## Measurements and comparisons

Seven graph/threshold configurations use their pinned normalized inputs and edge IDs. Experiments ran on logical CPU 2 with an 8 GiB per-process address-space cap. Every reported comparison has both paths on that same CPU. File reads and freshly written files use the normal OS page cache. CSV exports are separate from timing. The end-to-end index builder writes and closes all files. It measures buffered file completion.

**Eight weighted workloads.** The fixed sequence alternates integer inverse-degree weights with seeded skew weights. Inverse degree is `max(1, floor(c/(degree_H(u)+degree_H(v))))`, with scales 512, 1024, 2048 and 4096. The skew policy computes SplitMix64 on the core-edge ID xor the 32-bit seed shifted left by 32, then takes the remainder modulo 1,000. Buckets 0 through 9 receive weight 256, 10 through 99 receive 16, and the remaining 900 receive 1. Skew seeds are 17, 71, 997 and 12345. Seeds and scales of every executed query are in the raw logs.

**Comparator.** The direct C++ path constructs the original CSR and extracts the core once at batch start. It rebuilds weighted singleton profiles, the certificate join and corrected/star peels for each policy. The specialized path applies weights during replay directly to the requested output. The resident comparison loads all thirteen compact factor arrays once and invokes no graph peel. Both regenerate the weight vector for each policy and produce all vertex rows in memory, 128-bit graph totals and the same full-ledger fingerprint. Three paired fresh process batches follow an initial warm-up. Direct/resident launch order alternates between trials. RSS is the process high-water mark. Paired timings of eight policies on all seven configurations appear in `results/weighted_runs_*.csv`.

**Strict break-even.** The table uses fresh build wall time B (median of three CPU-2 builds), index open L, one-time direct graph/core setup G, resident time R and direct solve time F. For the same eight-policy mix, R and F are the arithmetic means of the eight corresponding per-policy medians. The model predicts the smallest positive q satisfying `B + L + q R < G + q F`, namely `max(1, floor((B+L-G)/(F-R))+1)` when F>R. The separate `predicted_crossing_fresh_graph_each_time` column uses the cost q(G+F) when each call starts a new graph process. The `first_strict_eight_policy_prefix` column retains the actual sequence of median phase costs instead of using the mean mix. These are measured-phase models.

The end-to-end campaign times fresh process wall clocks independently. At every tested q, the direct side opens and cores the graph once, then answers q distinct weight queries in one process. The factor side starts from that same file, builds and closes a new persistent index, opens it in a second process, then answers the same q requests. For each matched pair the harness checks every request's complete-ledger fingerprint before logging the final one. The fingerprint includes both halves of each per-target 128-bit mass. The separate full-row jobs compare the exported bytes by SHA-256. Workload order alternates by batch size and trial. Every tabulated q has three paired batches. After q=8, each new inverse-degree query uses scale `512*q` and every new skew query uses seed `9401+31*q`. The result archive contains 39 graph/batch-length cells, ranging from 1 to 32 policies, in `weighted_crossover_*.csv`. `crossover_summary.csv` preserves ratios of wall-time medians and the number of paired trials won. These direct measurements include process launches, file operations and allocator effects. On Wiki-Talk, q=5,6,8 straddle the crossing. On AstroPh, direct still has a lower median at q=16 and factors have a lower median at q=32.

**Restricted banks.** For each graph, take the first floor(m*p/100) edges in the pinned C++17 `std::shuffle` permutation of core edge IDs with `std::mt19937(71)`. Sorting those selected IDs gives the pinned solver's working bank. All six percentages use the same permutation. In the native implicit solver, partial-bank eligibility occupies `8*ceil(m/64)` bytes for silent membership over the full core-edge array. The full bank bypasses the bitmap. The recorded raw counters distinguish bank selection, profile, query, peak RSS and eligible edges. Separate node-export jobs with the untouched implicit engine are compared against restricted projection of the full index, assigning zero weight outside the bank. All 42 cells agree for all 9,366,666 target rows. For the five smaller networks, a second pinned engine with explicit postings gives identical rows at all percentages. The P8 and P24 full-bank file hashes agree with the cross-platform evidence in the historical archive.

**Independent truth.** The small-graph oracle enumerates vertex subsets in decreasing cardinality to find the greatest feasible core after each individual or paired deletion. It uses integer arithmetic and exhausts all failure pairs on the tested cores. The 85 Atlas graphs cover all graphs on two through five vertices and a fixed sample on six/seven, including the complete graph on seven vertices. At thresholds 1 through n−1, 378 graph/threshold cases yield 6,522 structural pairs and 3,688 per-vertex triples across four weight specifications. Twenty per-vertex totals exceed unsigned 64-bit capacity. Both native paths match the independently constructed counts. A second self-contained test exercises file-supplied weights with all-zero, single-supported, sparse nonuniform and all-UINT32_MAX policies. The Atlas data and its license are included under `weights/atlas/`.

## Reproduce

From the artifact root, adapt `factors/cases.example.csv` to the local normalized graph paths, build the exporter and retain its full indexes as in [the timing replay instructions](../REPRODUCIBILITY.md#repeat-the-main-measurements). In the commands below, `replay/cases.csv` is that local table, `replay/index` holds the seven full indexes and `replay/build_factors` is the factor builder. Adjust `--cpu` to a valid local logical CPU when needed. The standard library's deterministic shuffle on these runs was from libstdc++/GCC 14.2. A different standard-library shuffle can pick a different restricted bank.

~~~sh
mkdir -p replay/weights replay/weights_logs replay/weights_build
python3 -c "import csv,json; print(json.dumps({r['case']:r['graph'] for r in csv.DictReader(open('replay/cases.csv'))}))" >replay/inputs.json
g++ -std=c++20 -O3 -DNDEBUG -I stress/engines weights/weighted.cpp -o replay/weights/weighted -lcrypto
g++ -std=c++20 -O3 -DNDEBUG -I stress/engines weights/weighted_file.cpp -o replay/weights/weighted_file -lcrypto
g++ -std=c++20 -O3 -DNDEBUG stress/engines/paircore_implicit.cpp -o replay/weights/implicit
g++ -std=c++20 -O3 -DNDEBUG stress/engines/paircore.cpp -o replay/weights/explicit
python3 -B weights/bench_banks.py --inputs replay/inputs.json --implicit replay/weights/implicit --explicit replay/weights/explicit --out replay/weights_logs --tmp replay/weights/work --cpu 2
python3 -B weights/bench_weighted.py --inputs replay/inputs.json --index replay/index --binary replay/weights/weighted --out replay/weights_logs --tmp replay/weights/work --cpu 2
python3 -B factors/build_cases.py --solver replay/build_factors --cases replay/cases.csv --index replay/index --out replay/weights_build --cpu 2 --reps 3
cp replay/weights_build/build_raw.csv replay/weights_logs/weighted_build_raw.csv
cp replay/weights_build/build_environment.json replay/weights_logs/weighted_build_environment.json
python3 -B weights/bench_crossover.py --inputs replay/inputs.json --binary replay/weights/weighted --builder replay/build_factors --out replay/weights_logs --tmp replay/weights/work --cpu 2
python3 -B weights/oracle_weighted.py --binary replay/weights/weighted --builder replay/build_factors --out replay/weights_logs --tmp replay/weights/work --cpu 2
python3 -B weights/check_custom.py --reader replay/weights/weighted_file --builder replay/build_factors --tmp replay/weights/work --out replay/weights_logs/custom_weight_receipt.json
python3 -B weights/verify_weights.py --results replay/weights_logs --write
python3 -B weights/verify_weights.py --results replay/weights_logs
~~~

The recorded hashes in `bank_rows_*.csv` and `weighted_rows_*.csv` cover the complete per-target CSV bytes. `example_astro10_{inverse,skew}.csv.gz` contains two complete example exports. The outputs of independent subset enumeration are in `oracle_cases.csv.gz` and `oracle_truth.csv.gz`. All larger weighted tables can be written with the optional output-directory argument to the benchmark executable, or with the generic weight-file executable.

Snapshot validation, backward-compatible index binding and 256-bit graph diagnostics are documented in [the measurement guide](../REPRODUCIBILITY.md#measurement-setup).
