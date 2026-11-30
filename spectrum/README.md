# Structural spectrum over real graph cores

The complete edge bank was evaluated at five thresholds per graph. Maximum coreness came from an independent linear-time bucket decomposition of the canonical topology. The final threshold on every graph is its actual maximum. Each row in `raw/spectrum.csv` contains medians from three fresh frozen-serial processes pinned to logical CPU 4. A fourth process exports the complete vertex ledger. The run completed all 25 configurations.

| Graph | Maximum coreness | Thresholds |
|---|---:|---|
| Amazon | 6 | 2, 3, 4, 5, 6 |
| DBLP | 113 | 10, 40, 80, 112, 113 |
| Pokec | 47 | 8, 24, 35, 44, 47 |
| LiveJournal | 360 | 8, 90, 180, 270, 360 |
| Orkut | 253 | 8, 64, 128, 192, 253 |

## Read a row

For a core with m edges and threshold k, the active-edge numerator counts edges with at least one degree-k endpoint. A silent edge has two positive-slack endpoints. The deep-edge numerator counts edges induced by the (k+2)-core. These two classifications answer different questions. The bucket decomposition records both the number of vertices per core level and the number of edges whose smaller endpoint core number reaches that level. Separate executions of the original fixed-threshold peel check the (k+2)-core counts.

The ordinary singleton-profile count equals the number of active corona groups. Logical postings equal explicit active postings plus two singleton endpoint postings per silent edge. The CSR probe count records each adjacency entry visited to reconstruct those silent postings. Its primary denominator is the 2m entries of the current core. The table also reports probes per logical posting where this denominator is positive. Additional scans performed inside a peel have their own cost in the query time.

The solver's witness-hit count includes one unit for each represented pair of silent edges sharing a star. The duplicate-hit count subtracts corrected group pairs from witness hits. The verifier also removes the silent-star multiplicities from witness hits and subtracts the number of distinct non-star replays to reach the same number. Joint replays count each certified ordinary key once and each represented silent star once. Adding singleton profiles gives the total number of singleton-plus-joint peels. The propagation share uses the hidden incidences on vertices immune to all single-edge removals. An empty field denotes a zero denominator.

Load time includes file input and construction of the full graph CSR. Core time includes peeling and construction of the induced core. Profile and query come from the original executable's phase timers. Their sum is formed for each process before taking the median. The all-in field is the solver's clock through finalization, with CSV export disabled. Peak RSS is the median wait4 high-water mark across the three time-only processes. The 640 MiB reserve and a process address-space cap bounded by 8 GiB, 9.7 GiB physical, host/cgroup memory and available memory less the reserve apply to every launch. The design retains the operating system page cache. Input acquisition and normalization precede the experiment.

## Evidence paths

| Evidence | Files |
|---|---|
| Input hashes, selected thresholds, compiler and protocol | `raw/design.json` |
| Core counts at every integer threshold | `raw/GRAPH.cores.csv` and process receipt `raw/GRAPH.cores.json` |
| Independent checks of all deep-edge numerators | `raw/GRAPH.deepcheck.csv` and `raw/GRAPH.deepcheck.json` |
| Frozen engine stdout, stderr, exact sums, node hash, peak RSS and CPU pin | `raw/GRAPH_kK_nodes.{csv,json,stderr}` |
| Three fresh process outputs and resource receipts | `raw/GRAPH_kK_t1.*`, `raw/GRAPH_kK_t2.*`, `raw/GRAPH_kK_t3.*` |
| Complete new vertex tables | Nineteen `raw/GRAPH_kK.nodes.csv.gz` files |
| Six identical inherited ledgers and exact byte comparisons | `raw/ledger_references.json` and the two archives in `../history/` |
| All plotted values and structural counters | `raw/spectrum.csv` |
| Renderer | `plot_spectrum.py` |
| Optional fair endpoint control | `raw/max_shell/summary.csv` and per-process files in that directory |
| Verification result | `raw/verification.json` |

The two old archives supply Amazon 5, DBLP 10, Pokec 8 and 24, LiveJournal 8, and Orkut 8. Each new export was compared byte for byte, streaming both full CSVs, before removing the redundant copy from distribution. Every new export's exact SHA-256 and row count remain in its process receipt. The machine verifier reads all six prior CSVs as well as the nineteen new CSVs. The normalized topology is excluded from distribution.

At maximum coreness, an additional three within-round comparisons per graph used the archive's deep-shell and implicit programs under the same fixed limit, 3 GiB on LiveJournal and 6 GiB on Orkut. The two programs ran in forward, reverse, forward order. Each graph's complete deep-shell node file was also exported, streamed and reconciled with the corresponding implicit ledger. The elapsed-time and RSS ratios in the endpoint summary are deep-shell divided by implicit within the same paired round. The original historical k=8 capacity medians remain in the earlier artifact. Independent spectrum-run medians describe the new CPU-4 protocol.

## Reproduce

The offline check requires Python 3.11+ and reads the included raw files and both older archives.

~~~bash
python3 spectrum/verify_spectrum.py
python3 spectrum/plot_spectrum.py spectrum/raw/spectrum.csv spectrum-replot.pdf
~~~

The online replay requires the canonical little-endian `graph.u32` files. Use `inputs/prepare_graphs.py` from the repository root to prepare Amazon, DBLP, Pokec, LiveJournal and Orkut. The replay validates the SHA-256 of every graph before timing. The example assumes that each small or large graph directory contains subdirectories named after the lowercase graphs. Point `--cpu` at an eligible logical CPU. Use a fresh output directory. The optional deep-shell experiment requires the binaries prepared by the primary replay.

~~~bash
RUN=$(mktemp -d)
FROZEN=history/CorePair_Pokec_CrossPlatform_Data.zip
SMALL=/path/to/normalized/small
LARGE=/path/to/normalized/large
python3 spectrum/run_spectrum.py --frozen "$FROZEN" --small-graphs "$SMALL" \
  --large-graphs "$LARGE" --work "$RUN/build" --raw "$RUN/raw" \
  --lock "$RUN/large.lock" --cpu 4 --timeout 100 --rounds 3
python3 spectrum/check_deep.py --work "$RUN/build" --raw "$RUN/raw" \
  --small-graphs "$SMALL" --large-graphs "$LARGE" --lock "$RUN/large.lock" --cpu 4
python3 spectrum/max_shell.py --frozen "$FROZEN" --large-graphs "$LARGE" \
  --work "$RUN/build" --raw "$RUN/raw" --lock "$RUN/large.lock" --cpu 4
python3 spectrum/verify_spectrum.py --raw "$RUN/raw" --history history \
  --write "$RUN/raw/spectrum.csv" --write-shell "$RUN/raw/max_shell/summary.csv"
~~~

The full primary replay writes all 25 per-vertex files. `reference_ledgers.py` is the distribution step that verifies and moves the six exact repeats to a separate scratch directory. The per-process timeouts and memory-surveillance results are retained in JSON. All released spectrum and endpoint-control runs completed.
