# Residual corona aggregation

This exact comparator treats an active first deletion as a materialized conditional core and groups the second deletions on that residual graph. It emits the same five CSV columns and the same 64-bit fingerprint as the historical implicit engine. The measurements include three implementations of the residual strategy.

| Name | Handling of original active second groups | Raw receipts |
| --- | --- | --- |
| Complete RCA | Visit every higher-numbered active group. | `complete_results/jobs.jsonl.gz` |
| RCA with shared-row reuse | Visit groups whose original singleton boundaries share at least one row. A disjoint pair retains its original singleton union. | `results/jobs.jsonl.gz` |
| RCA with a length bound | Transpose original active postings, sort them by lost-neighbor count and skip any suffix whose two list sizes fit in slack. Each admitted group still undergoes residual classification and conditional peeling. | `guarded_results/jobs.jsonl.gz` |

Each group includes its count of original eligible edges. `residual_corona.cpp` implements complete and shared-row RCA. `residual_guarded.cpp` implements the length-bound variant. `make_guarded.py` regenerates the second source by replacing the posting representation and its admission loop in the first. The guard uses a cardinality upper bound. It never examines a pair's union of unavailable neighbor IDs or looks up a CorePair answer.

## Conditional classes and weights

An originally active first representative touches a degree-k vertex that leaves the core. Its deleted edge therefore has an absent endpoint in the residual. Mark its singleton closure, decrement the degrees of surviving boundary vertices and retain the original CSR. Every surviving original degree-k component remains whole and retains all its neighbors. If one member had lost any neighbor, it and its entire original component would also have peeled. Residual degree-k components can therefore be reconstructed by joining only newly tight vertices to surviving original roots and to each other. A lazily cleared disjoint-set structure represents the resulting exact classes. Vertices whose residual degree remains above k cannot initiate a second cascade.

Only an original higher-numbered active group belongs to this first owner's active–active work. All eligible originally silent edges belong to active–silent work under the active owner. An original corona that has lost its seed disappears completely. Its incident second edges have no action on the residual, and monotonicity puts its original singleton losses within the first closure. A surviving original degree-k component still has every incident edge, so every eligible edge of one surviving original active group maps to one residual component. An originally silent edge can trigger residual failure only when incident to a newly tight survivor. The implementation checks bank membership and deduplicates such edges with two tight endpoints. It collects the eligible silent edges during the same CSR pass that joins the new tight vertices.

For each resulting class, one residual representative is peeled with rollback starting from the installed conditional degrees. Let Y denote this residual loss, w_i the number of first edges, and W the sum of second-edge weights owned by this class. Every vertex in Y first receives w_i W. For every selected original active second group j, its original singleton losses outside F_i are then subtracted with weight w_i w_j. These losses lie within Y. This per-original-group subtraction handles residual classes that mix silent edges and edges from different original active groups. Same-original-group second deletions already have a lost endpoint. Two originally silent deletions use the common degree-(k+1) center/star rule and one closure per nonempty star. No division by two is used.

Atlas graph 17 at k=2 illustrates the subtraction. With input edges 01, 02, 03, 12 and 23, first deleting 01 expels vertex 1. In the residual triangle on 0, 2 and 3, all three edges now have the same loss. The original singleton loss is empty for 02 and contains vertex 3 for either 03 or 23. The three second deletions contribute three, two and two excess vertices, respectively, before applying the eligible-bank ownership rule.

## Structure-sensitive work

For a first owner i, let T_i be its newly tight vertices, A_i the admitted active groups and C_i the distinct admitted residual components. The sparse disjoint-set construction scans exactly the sum of the original CSR degrees of vertices in T_i, and the same pass records in-bank silent edges. Each class in C_i pays one conditional peel visiting the CSR rows of its expelled vertices. Subtraction traverses the stored original single-loss lists for A_i. The complete implementation admits all higher-numbered original groups, the row-cache implementation admits the union of shared posting rows, and the bounded implementation first skips length-infeasible suffixes. The original graph, per-vertex arrays and sparse temporary structures are reused across first owners. A full graph copy or graph-wide decomposition per owner would add work absent from this comparator.

A residual component can combine multiple original groups, including a large number of distinct originally silent edge IDs. Such a component can require fewer representative peels than original group keys. A residual class that passes a coarse or length test can also have zero excess after subtracting the singleton unions. The work table reports admitted classes and positive classes separately. CorePair's `joint_replays` includes silent stars. Subtract its `silent_star_count` before comparing with RCA's `residual_classes`, which excludes stars.

## Independent truth

`oracle.py` replays the shipped NetworkX Atlas resource. It checks the common induced core against synchronous minimum-degree pruning, enumerates all distinct eligible pairs and compares every integer a, b and N with both RCA modes and with the strengthened source. The bank schemes include all core edges, the even/odd core-edge partitions, and a deterministically shuffled half-bank. A pair observation is one eligible pair in one graph, threshold and bank case. Both oracle ledgers retain all reached mixed classes and lost-seed skips. The copied atlas resource retains its license notice.

## Reproduction

Run the following commands from this directory. Linux, GCC and Python 3.11 or newer suffice. Create a JSON mapping from `amazon`, `astro`, `dblp`, `youtube`, `wiki` and `pokec` to their canonical little-endian graph.u32 files. The exact graph hashes are recorded in the environment receipts. Point all concurrent capacity experiments at the same lock file.

```sh
python -B verify_residual.py
python -B oracle.py --replay --output /tmp/rca_atlas_cases.csv.gz
python -B oracle.py --replay --variant guarded --output /tmp/rca_guarded_atlas_cases.csv.gz
python -B run_pairs.py --graphs graphs.json --build run/coarse --output run/results --large-lock run/memory.lock
python -B run_pairs.py --graphs graphs.json --build run/guarded --output run/guarded_results --variant guarded --hash-only --large-lock run/memory.lock --all-lock
python -B run_pairs.py --graphs graphs.json --build run/complete --output run/complete_results --variant complete --trials 4 --hash-only --large-lock run/memory.lock --all-lock
python -B compact_nodes.py --results run/results --make
```

Every timed engine is compiled with GCC 14.2, `-O3 -DNDEBUG -std=c++17`, pinned to CPU 3, and limited to 8 GiB of virtual address space. An alternating-order pair of fresh processes follows the per-method warm-up in each round. The coarse and length-bound series use six timed rounds per case. Complete RCA also has an independently paired four-round ablation on three restricted banks. The reference implementation uses its frozen `indexstar` mode. Full process time covers fork to exit. Kernel time adds the original profile and query intervals for each run. Peak RSS comes from wait4. Node exports are separate fresh invocations. Stronger and weaker variants each have their own paired reference measurements.

## Evidence files

| File in each result directory | Contents |
| --- | --- |
| `jobs.jsonl.gz` | Exact stdout, stderr, phase, method order, start time and external monitor receipts for each invocation. |
| `environment.json` | Compiler and binaries, input graph SHA-256, CPU and process limit. |
| `nodes.json` | SHA-256 and row count of each complete five-column export for each method. |
| `atlas_cases.csv.gz` in the two cached RCA series | Independent exhaustive double-deletion oracle ledger. |
| `results/compact_nodes` | Reversible finite-bank exports. One (vertex-ID gap, core degree) stream per threshold plus the exceptional a,b rows in each bank. N is reconstructed exactly. |
| `frozen/frozen_fullbank.csv` | Frozen canonical LF-file hashes and principal graph counts from the preceding cross-platform full-bank census. |
| `summary.csv`, `comparisons.csv` | Recomputed medians, spread, phase times, memory, exact answers and structural work across distinct cases and implementations. |

`python -B compact_nodes.py --extract pokec_k8_b8192 --output reproduced.csv` reconstructs the exact node CSV for a finite bank and prints its hash. Full-bank files are already part of the frozen graph receipts. The supplied verifier compares both fresh full-bank exports against those hashes. A fresh node export can be regenerated with `PAIRCORE_NODES=nodes.csv run/guarded/residual graph.u32 8 0 71 residual 1`. The restricted subsets use the frozen seeded selection order. Setting the bank size to zero selects every core edge.

The combined verification report in `results/verification.json` records the formal process count and vertex count over distinct graph, threshold and bank selections. The two implementations return the same oracle answer for each Atlas row. Their internal class counts can differ because the guard can remove zero-excess classes. Use `python -B verify_residual.py --replay-oracle` to recompile both sources, re-enumerate every pair and compare the resulting complete row streams byte for byte with the shipped oracle ledgers.

## Manuscript cross-check

The table in the paper uses only six-trial paired medians from `guarded_results/jobs.jsonl.gz`. In `comparisons.csv`, select `variant=guarded` and `requested_bank=0` for the seven full banks. The corresponding four finite Pokec rows record both bank sizes at both thresholds. The ratio for the largest residual kernel advantage on DBLP is CorePair kernel divided by RCA kernel. The four finite Pokec advantages invert that ratio. For the 24-core, `summary.csv` gives 5,975 residual classes, 156,800 CorePair replays and 12,415 shared stars. Subtracting the last count leaves 144,385 original-group nonstar replays. On Wiki-Talk, compare `residual_classes` for the coarse and guarded residual rows (994,139 and 178). The complete finite-bank ablation is in `complete_results/jobs.jsonl.gz`. Numeric cell timings are raw measurements taken on the host described in each paired series.
