# Recursive views and native comparisons

For the matched directed Pokec comparison, see the [paired executable](../experiments/gate/pokec_cost/comparison.csv). The separate ablation and residual-comparison clocks in this directory retain different object lifetimes. The larger resident explanation workload is documented in [the experiment guide](../experiments/README.md).


Use the [root campaign driver](../scripts/benchmark.py) with a new output directory for every run. Its working copy contains only inputs and code before a campaign. The original records stay read-only. [sources.json](scripts/sources.json) gives authoritative downloads and hashes of the compressed bytes, ID maps and derived inputs. Cache original gzip files under the names in that file and pass `--cache` to skip matching downloads.

## Directed views

`roles` covers Bitcoin Alpha, Bitcoin OTC and signed Epinions. `pokec` reads native directed arcs with the fixed outdegree label. `epinions` rebuilds the five rows of [the three-arc trace](results/fig-a-trace.csv). The C++ engine uses at most one recursive premise per witness. See the [finite-system and truss checks](../validation/METHODS.md) for the multiple-premise case.

Use the log stem to follow a result. The grouping variants are in `ablation` and `signature-audit`. The bank study uses `density` and `phase-*`. Path and fan-out results are in `path` and `fan`. The session, point and independent replay receipts accompany [the session summary](results/session-summary.csv). [analyze.py](scripts/analyze.py) rebuilds the reductions. [verify_results.py](scripts/verify_results.py) checks reference outputs, including 32 ledgers and 515 point requests. A CPU-censored execution supplies a bound, never a completed time or an equality check.

## External comparator

The external code is fetched independently. Review [the dependency notice](../THIRD_PARTY.md) before running. The launcher verifies both commits and the pinned header digests. Without local Git stores it obtains the sources from the upstream URLs in [build_native.py](scripts/build_native.py). To reuse objects locally set `BASE_GIT` and `GS_GIT` to repositories containing the listed commits. Use a fresh output path on a host with the requested CPUs.

```bash
W=$(mktemp -d)
python3 -B scripts/benchmark.py gs-trace "$W/trace" --corepair "$BASE_GIT" --maint "$GS_GIT"
python3 -B scripts/benchmark.py core "$W/bank" --corepair "$BASE_GIT" --maint "$GS_GIT"
```

[archive52.txt](results/archive52.txt) fixes the order of requests. The callback build records resident decoding, a journaled threshold callback and a journaled full scan. The second build records the original reset and scan. Eight passes over 52 requests yield 416 records per route. Examine initialization, reset, projection and query separately. Exact sorted answers are checked in [gs_points.cpp](src/gs_points.cpp). The wrapper then compares pass, request ID, route and exit cardinality. The older paired Linux trace under [point_lookup](../point_lookup/) is a separate cohort. The bank drivers use [core.py](scripts/core.py) and [core_h.py](scripts/core_h.py) for the two graph inputs. Distinguish original maintenance, callback adapter and branch restoration when reporting those results.
