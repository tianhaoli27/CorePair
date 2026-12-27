# Reproducing CorePair

## Environment

Use a Linux x86-64 host with a local, executable temporary filesystem. The reference toolchain uses GCC 14, libstdc++, OpenSSL 3, Bash, GNU coreutils and Python 3.12. Support for C++20, OpenMP and zlib is required for the full build. On a Debian host the corresponding build packages include `g++ libssl-dev zlib1g-dev python3 python3-venv coreutils diffutils gzip unzip util-linux git`. Use a virtual environment outside the checkout.

```bash
W=$(mktemp -d)
python3 -m venv "$W/venv"
. "$W/venv/bin/activate"
python3 -m pip install -r requirements-artifact.txt
export PYTHONDONTWRITEBYTECODE=1
unset PYTHONOPTIMIZE
```

The artifact environment pins the Python versions exercised for integration. The original `requirements.txt` remains available for the core-only pipeline. The default graph generator uses the standard library. NetworkX is optional for a second Atlas generator. Install the rendering stack only for PDF production. Use a fresh destination for every command that builds binaries or runs a campaign. All commands start at the repository root unless indicated.

## Verification entry points

| Command | Scope | Acceptance |
| --- | --- | --- |
| `bash offline.sh integrity` | Level 1 | Check payload hashes, nested manifests, all ledger IDs and exhibit paths. The [record index](provenance/record-identities.tsv) identifies members with an exclamation mark between archive levels. It hashes gzip files before expansion. Recompute summaries and tables, reject an invalid block or mixed cohort. |
| `bash offline.sh correctness` | Level 2 | Rebuild the core solvers, check index identity, replay finite systems, minimal cuts, signed graphs, truss, controlled counters and examples. Match the JSON receipts. |
| `bash offline.sh all` | Levels 1 and 2 | Run the two preceding default gates in order. No graph downloads. |
| **bash offline.sh measurements** | Comparisons and paired clocks | Check the [measurement sources](experiments/README.md), rebuild the additional tables and compare current values. |
| **bash offline.sh examples** | Independent finite tests | Recompile the block propagator, verifier and compact writers. Recheck the Plan A ledgers. |
| `bash offline.sh archives` | Historical data and independent checks | Rederive the original census, rankings, interventions, thresholds, capacity and layout controls. Verify the stored weighted rows and full point sets. |
| `bash offline.sh extended` | Additional historical stress tests | Execute the full verifier, including the wide weighted cycle and embedded predecessor replay. Reserve several GiB of temporary storage. |
| `python3 -B scripts/refresh_checksums.py --check` | Git checkout only | Ensure the index covers exactly the payload files named by both manifests. |

A zero exit code means the specified checks passed. A nonzero exit terminates the run. Inspect the first failed record, confirm the interpreter, permissions and hash list, then retry in a clean checkout. Keep failing output. Never refresh the expected values to clear a failure. None of these commands establishes a new timing result.

### Clean builds

```bash
sh build.sh "$W/core-bin"
bash scripts/build_additions.sh "$W/extensions"
```

The first command preserves the verification copies under `bin/`. The second builds the recursive solvers, controlled drivers, truss and ordered sampler with local sources. It verifies all 19 pinned inputs for the native comparator. The original notice in THIRD_PARTY.md ends just before the additional input section. The local build verifies the distributed source digests, including the notice prefix. The independent Git build verifies the original digests. The root checksums cover the full notice. The external GS implementation has an independent [build procedure](recursive/README.md#external-comparator). The pinned C++ entry points embedded in test programs can produce compiler diagnostics for renamed, unused main functions.

## Local grouping

From the repository root, run `python3 -B local_join/summarize.py` for Table 3(b) and Table S25. Run `bash local_join/verify.sh` for the cycle tests, Atlas comparisons and independent enumeration. With normalized Amazon, AstroPh and DBLP inputs, use `bash local_join/verify.sh "$G"` to check the three full banks as well. The [measurement protocol](local_join/README.md) gives the compiler flags, CPU settings and trial order.

## Rendering

Install Matplotlib, NumPy, Liberation Sans, Poppler tools and pdfLaTeX with the ACM dependencies, Libertine and TikZ. Matplotlib falls back to DejaVu Sans if needed. The reference build uses TeX Live 2025. Point `TPL` at the directory containing the two class files from the manuscript, or fetch these files once online using the first command below. The renderer verifies both hashes before use.

```bash
bash scripts/get_template.sh "$W/template"
TPL="$W/template"
python3 -B scripts/tables.py
python3 -B scripts/render.py "$W/render" "$TPL"
```

`render.json` reports byte equality for nine plots and the technical notes. Both serialized plot inputs and the timing fragment must match exactly. The 15-page notes include the local grouping measurements on the last page. The standalone example sheet is `diagrams/diagrams.pdf`. Its three TikZ inputs must match the manuscript hashes. Inspect `add/technical_notes.pdf` and compare it with [the reference PDF](docs/technical_notes.pdf). Set `STRICT_PDF=1` to require identical PDF bytes on a matching toolchain. A renderer or font change can affect bytes without changing the values. The checks include page counts, embedded fonts, raster objects and TeX overflows. The [exhibit index](EXHIBITS.md) maps the manuscript numbers to asset names.

## Performance

Use an otherwise idle machine with CPU affinity available. Run one campaign at a time. The recorded controls and sampler use CPU 2. The directed suites use logical CPUs 0 through 8 across experiments. Reserve at least 10 GiB RAM for large jobs and a separate volume with space for graph inputs, sorted runs, request files and indexes. Several campaigns require tens of GiB of working storage. Start with the signed example or a single normalized graph. Keep the recorded caps even if a run times out. The driver refuses to reuse a destination. If a command stops, inspect its output and choose another directory.

```bash
python3 -B scripts/benchmark.py epinions "$W/trace"
python3 -B scripts/benchmark.py graphs "$W/data"
G="$W/data/graphs"
python3 -B scripts/benchmark.py controls "$W/controls" --graphs "$G"
python3 -B scripts/benchmark.py ordered "$W/ordered" --graphs "$G"
python3 -B scripts/benchmark.py sessions "$W/sessions" --graphs "$G"
python3 -B scripts/benchmark.py spectrum "$W/spectrum" --graphs "$G"
```

An existing directory with authenticated `graph.u32` and `graph.ids.u32` per dataset may replace the download step. For the controls use Amazon, AstroPh and DBLP. Ordered sampling additionally needs Pokec and LiveJournal. The graph preparer accepts `--cache` with the original SNAP files. Fresh measurements live under the specified work root with a separate `run.json`. The driver checks deterministic fields for controls, ordered replay, the signed trace and GS probes. Compare clocks only within one campaign and hardware configuration. Do not compare a native external engine with a controlled executor unless the support rules and clock have been aligned.

| Other campaign | Command | Outputs and prerequisites |
| --- | --- | --- |
| Signed roles, path rewrites, repeat requests | `python3 -B scripts/benchmark.py roles "$W/roles"` | Directed receipts and reductions under `results/` |
| Native directed Pokec | `python3 -B scripts/benchmark.py pokec "$W/pokec"` | Stress, signature and point records with fixed CPU caps |
| External trace and bank sweeps | `python3 -B scripts/benchmark.py core "$W/gs"` | Requires both Git source objects, as described in [the comparator guide](recursive/README.md) |
| All three preceding suites in one new directory | `python3 -B scripts/benchmark.py recursive "$W/views"` | Alternative to separate campaigns. The raw cache can be shared. |
| Full controls and secondary validation cohorts | `python3 -B scripts/benchmark.py validation "$W/validation"` | Includes the earlier comparison series. Only the ordered campaign supplies Figure 4 and Table S2. |

The [historical protocols](#large-network-and-historical-runs) cover capacity, synthetic sweeps, Windows and intervention replay. For the stress driver use [Figure S1](EXHIBITS.md#fs1). The [paper index](checks/exhibits.csv) identifies the expected reference file for each result. A fresh run may yield different latency or peak RSS. Compare exact digests, row counts, rank tie sets and point projections first. The main core campaigns use AMD EPYC 9V74. The directed, external comparison, controlled and ordered receipt families use Intel Xeon Platinum 8573C. Windows receipts form an independent paired block. Cold wall, resident service, preparation, joint loop and reset are distinct measurements.

## Additional core protocols

### Tie-breaking at the 5% pin budget

The AstroPh 10 comparison in Section 8 uses the same 409 pins and the same 12,604,512,151 eligible edge pairs for each policy. The pre-intervention denominators are 1,600,468,084 total exits and 34,878 hidden exits. The three policies save 265,172,508 total exits with excess exposure, 24,804,492 with hidden exposure and canonical-ID ties, and 660,432,589 with hidden exposure and total exposure as the secondary score. Each saves all 34,878 hidden exits. [Integer counts and hashes](protection/results/astro_tiebreak.csv)

From the repository root, prepare AstroPh, extract the original census solver and compare its new results with the recorded CSV.

```sh
case_dir=$(mktemp -d)
python3 -B inputs/prepare_graphs.py --work "$case_dir/data" astro
unzip -q history/CorePair_PVLDB_Artifact.zip -d "$case_dir"
python3 -B protection/astro_tiebreak.py --prior "$case_dir/CorePair_PVLDB_Artifact" \
  --graph "$case_dir/data/graphs/astro/graph.u32" > "$case_dir/astro_tiebreak.csv"
cmp protection/results/astro_tiebreak.csv "$case_dir/astro_tiebreak.csv"
```

The score-level comparison for all 14 core–budget settings records how many zero-score slots remain, whether the two rules select the same vertices, and the total rescue lower bound on the pins. The exact network-wide total for the new rule is populated for the AstroPh 5% re-solve. Run `python3 -B protection/policy_scope.py --check` for an offline reconstruction from the recorded ledgers. [Core and budget counts](protection/results/policy_scope.csv)

## Datasets

The sizes below are decimal MB. The compressed sizes are the upstream HTTP `Content-Length` values. The normalized size includes the packed uint32 endpoints and the dense-to-original uint32 ID map. Scratch sorting, factor arrays, text ledgers and timing replays require additional space. Reserve several GiB for a large case and use a disk-backed filesystem for Orkut.

| CLI name | SNAP source | Compressed MB | Normalized MB | Normalized vertices | Undirected edges |
| --- | --- | ---: | ---: | ---: | ---: |
| `amazon` | [Amazon co-purchases](https://snap.stanford.edu/data/com-Amazon.html) | 4.50 | 8.75 | 334,863 | 925,872 |
| `astro` | [AstroPh collaboration](https://snap.stanford.edu/data/ca-AstroPh.html) | 1.45 | 1.66 | 18,771 | 198,050 |
| `dblp` | [DBLP collaboration](https://snap.stanford.edu/data/com-DBLP.html) | 4.14 | 9.67 | 317,080 | 1,049,866 |
| `youtube` | [YouTube communities](https://snap.stanford.edu/data/com-Youtube.html) | 10.59 | 28.44 | 1,134,890 | 2,987,624 |
| `wiki` | [Wiki-Talk temporal edge list](https://snap.stanford.edu/data/wiki-talk-temporal.html) | 48.12 | 26.68 | 1,094,018 | 2,787,967 |
| `pokec` | [Pokec relationships](https://snap.stanford.edu/data/soc-Pokec.html) | 132.45 | 184.95 | 1,632,803 | 22,301,964 |
| `livejournal` | [LiveJournal communities](https://snap.stanford.edu/data/com-LiveJournal.html) | 124.26 | 293.44 | 3,997,962 | 34,681,189 |
| `orkut` | [Orkut communities](https://snap.stanford.edu/data/com-Orkut.html) | 447.25 | 949.77 | 3,072,441 | 117,185,083 |

The official download URLs, compressed SHA-256 values, row caps and normalized hashes are in [`inputs/datasets.json`](inputs/datasets.json). These are normalized graph counts. The sorter canonicalizes endpoint order, discards loops and duplicate undirected edges, and assigns dense IDs in original-ID order. For Wiki-Talk the normalizer consumes only the two endpoint columns. The source list uses Pokec relationships and the Wiki-Talk edge list. Their companion profile and username files are outside this study. Use each SNAP dataset page's source citation when redistributing or reporting results.

```sh
work=$(mktemp -d)
python3 -B inputs/prepare_graphs.py --work "$work" \
  amazon astro dblp youtube wiki pokec livejournal orkut
```

The downloader checks the source gzip's SHA-256 before moving it into the cache, compiles the pinned sorter, and verifies both normalized files before publishing `graphs/DATASET/`. A previously downloaded source must have the exact upstream filename and bytes. Pass `--sources /path/to/cache` to use that copy. Delete or replace a corrupted local cache entry before retrying. If SNAP changes a source file, recover the matching version through an authorized source verified against the published checksum. The repository distributes Graph Atlas fixtures and derived results under the notices described in [THIRD_PARTY.md](THIRD_PARTY.md). Pokec, LiveJournal, and Orkut compressed inputs exceed GitHub's 100 MiB per-file limit. The other raw SNAP downloads use the same upstream workflow. See [GitHub's file-size limits](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github).

## Repeat the main measurements

Run these commands in a separate writable copy of the repository. The factor and mixed drivers share the copy's `factors/results` for the regenerated index manifests and point selection order. The commands replace result files in that copy. Keep the case ordering and three matched rounds when comparing with the recorded runs. The recorded timings used an AMD EPYC 9V74, GCC 14.2 and CPU 1. Select an eligible logical CPU on your host. The point and session drivers use an 8 GiB address-space cap.

For an initial real-network check, prepare only `astro` and run `mixed/run_sessions.py` with `--cases astro10 --trials 3` and a fresh output directory. This uses the recorded point selection and reproduces the weighted, bitmap, and point ledger comparisons on one core.

```sh
mkdir -p .work
work=$(mktemp -d "$PWD/.work/session-replay.XXXXXX")
cpu=$(python3 -c 'import os; print(min(os.sched_getaffinity(0)))')
sh build.sh "$work/bin"
python3 -B inputs/prepare_graphs.py --work "$work" amazon astro dblp youtube wiki pokec
python3 - "$work" <<'PY'
import csv
import json
import sys
from pathlib import Path

work = Path(sys.argv[1])
with Path("factors/cases.example.csv").open(newline="") as source:
    rows = list(csv.DictReader(source))
inputs = {}
for row in rows:
    graph = Path(row["graph"])
    row["graph"] = str(work / graph)
    inputs[graph.parent.name] = row["graph"]
with (work / "cases.csv").open("w", newline="") as target:
    writer = csv.DictWriter(target, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
(work / "graphs.json").write_text(json.dumps(inputs))
PY
python3 -B factors/build_cases.py --solver "$work/bin/build_factors" \
  --cases "$work/cases.csv" --index "$work/index" --out factors/results --cpu "$cpu" --reps 3
python3 -B factors/point_cases.py --point "$work/bin/point" \
  --cases "$work/cases.csv" --index "$work/index" --out factors/results \
  --cpu "$cpu" --samples 1024 --trials 3
taskset -c "$cpu" "$work/bin/clock_control" > factors/results/clock_control.csv
python3 -B factors/summarize.py factors/results
python3 -B paper/sharing.py > factors/results/sharing_summary.csv
python3 -B mixed/run_sessions.py --bin "$work/bin" --graphs "$work/graphs" \
  --scratch "$work/sessions" --out mixed/results --cpu "$cpu" --trials 3
python3 -B mixed/summarize.py
python3 -B factors/verify_factors.py --indices "$work/index"
python3 -B residual/run_pairs.py --graphs "$work/graphs.json" --build "$work/residual-bin" \
  --output "$work/residual-results" --cpu "$cpu" --variant guarded --hash-only \
  --all-lock --large-lock "$work/memory.lock"
```

`factors/verify_factors.py` also accepts `--pinned-census` with the full census from the predecessor. The measured point route order is D/S/R and the session plan order rotates ABC/BCA/CAB. Keep the same seeds, compiler and libstdc++ implementation for restricted-bank selection. The clock control covers 100,000 back-to-back reads. Summary scripts that accept `--write`, `--write-derived` or an output path under `results/` can replace recorded tables. Run those commands only against a scratch copy.

## Large network and historical runs

- **Capacity and Figure S2.** Use the extracted [capacity protocol](history/README.md) under `scale/README.md` in the predecessor. Run LiveJournal before Orkut. The protocol retains the page cache, runs one full node export separately, and measures three time-only processes per graph. Its memory cap accounts for current host or cgroup limits and reserved headroom. Run the large-graph workloads sequentially on a host with ample available memory. The Orkut run can cross the 512 MiB reserve on an 8 GiB guest. Use a guest with more headroom and keep the guard enabled. The OpenMP comparison is a separate run and assumes eight eligible CPUs for its full schedule.
- **Threshold spectrum.** Prepare Amazon, DBLP, Pokec, LiveJournal and Orkut through the dataset command above. Pass the same `graphs/` directory to `--small-graphs` and `--large-graphs` in [spectrum/README.md](spectrum/README.md). Both directory arguments are explicit. Point all capacity-related drivers at the same `--lock` path and leave the historical process timeouts and memory caps in effect for comparable runs.
- **Cross-platform.** The recorded Windows receipts can be verified without executing the included PE binaries. Fresh Windows measurements use native 64-bit Python and MSYS2 MinGW-w64, a compatible compiler path passed explicitly, and the same normalized Pokec snapshot. The run notes in the cross-platform archive describe the Windows Job Object caps and matched order. Linux RSS and Windows working set or commit are different measurements.
- **Protection.** Run `protection/verify_protection.py --prior-artifact "$prior"` to validate the recorded raw sources. To rebuild the deterministic derived tables, run `protection/global_protection.py rebuild --pinned history/CorePair_Pokec_CrossPlatform_Data.zip --prior-artifact "$prior" --output "$out/protection"`. See [protection/README.md](protection/README.md) for the independent Atlas first-round check and the whole-network re-solve inputs.

## Integrity and provenance

`SHA256SUMS` covers all tracked payloads except the two checksum lists. `MANIFEST.sha256` is an identical compatibility copy. Verify with `sha256sum --strict -c SHA256SUMS`. After editing repository payloads, stage all payload changes, run `python3 -B scripts/refresh_checksums.py`, and stage both refreshed lists. `python3 -B scripts/refresh_checksums.py --check` checks coverage against the Git index. The nested archives carry their own original-format manifests. `provenance/build.json` records separate digests for measured programs and distributed copies. The [binary verification procedure](provenance/README.md#binary-verification) checks both sets offline. The [recorded build recipe](provenance/build-measured.sh) supplies the fingerprinted build entry point from the original delivery. The supported root `build.sh` writes to a separate working directory. `provenance/baselines.json` binds the two distributed historical archives used by the verifiers. [Historical archive notes](history/README.md) explain the public packaging changes. Original timing and measurement receipts remain the source for the paper's numbers. The historical ranking replay compares two derived floating-point columns with absolute tolerances (`2e-11` for the tie-averaged intersection and `1e-14` for Spearman correlation). It checks every other column, row order, and shortlists exactly.

## Measurement setup

`provenance/build.json` records the source fingerprints, compiler, flags, and linked OpenSSL library for the timed executables. The builder and point and session receipts identify each timed executable. The seven configurations use six networks. `provenance/inputs.json` records their compressed inputs, canonical edge arrays and dense ID maps. `inputs/datasets.json` adds official download URLs and the two capacity graphs. Linux x86-64 and GCC/libstdc++ 14.2 match the recorded timing and bank-selection environment.

The index builder rotates the order of the seven cases over three fresh-process repetitions. Its wall clock charges graph input, snapshot digest, core extraction, array serialization, digest finalization and metadata publication. Each open starts a new reader with the OS page cache retained. The point driver draws 1,024 pairs per configuration and stratum, gives all routes a warm-up pass, shuffles the pairs in each pass and rotates a seeded permutation of decode, singleton cache and sparse rollback. Each route runs first once per pair in the three recorded repetitions. All routes produce sorted canonical vertex IDs. The input dictionary `graph.ids.u32` maps them to source labels. Vector equality is checked outside the clock, and all three digests, times, edge IDs, order and counts are exported. The nearest-rank P50/P99 uses all 3,072 observations per cell. `clock_control.csv` measures 100,000 back-to-back clock reads.

Cold session clocks include either graph/core setup or index build, write, close and open. Each prefix ends after its request and ledger fingerprint. The final cold wall value includes process exit. Resident C starts after open. Plans rotate ABC/BCA/CAB. Each mask/trace is supplied to every plan. Table S1's fresh B starts from normalized input, selects its bank with seed 71 and charges the full in-process pass, including finalization. Resident C includes reading the supplied bitmap. The same-bitmap comparison uses individual operation clocks at step six of the mixed session for both B and C. `*_ledgers.csv` binds the three answers to their SHA-256 digests. `*_standalone.csv` adds byte-checked unit exports from the two standalone weighted interfaces.

## Index format and integrity

The index uses the little-endian v1 arrays. The two-line `index.meta` sidecar records the layout, threshold, dimensions, canonical input digest, node and edge directory SHA-256 digests, and the thirteen file lengths. The second line authenticates the first. These fixed-size checks cost O(1) in index cardinality. Opening also materializes the arrays, verifies offset endpoints and scans the offset arrays for monotonicity. Those scans are linear in the number of offsets. Construction uses OpenSSL EVP and hashes the directory bytes while writing them; the graph digest consumes the already-read input buffer. A writer holds the `.building` lock and publishes the descriptor by rename after all streams close.

For explicit directory-content verification use `.work/bin/point --verify-sha256 INDEX` after `sh build.sh`, the public `Index::verify_integrity()` method, or set `PAIRCORE_VERIFY_SHA256=1` for an open. To require a specific input, supply the snapshot to the reader or set `PAIRCORE_EXPECT_SNAPSHOT_SHA256`. Older short v1 descriptors are accepted. For unbound older arrays use `python3 factors/bind_v1.py INDEX MANIFEST --snapshot GRAPH`; the binder checks every array first. For whole-index content verification compare all thirteen array hashes against the case manifest with `factors/verify_factors.py --indices`.

## Independent checks and exhibit regeneration

Run the [verification entry points](#verification-entry-points) before regenerating timing summaries. They cover the point decoder, external query trace, protection-policy scope, snapshot identity, residual baselines, restricted banks, and Atlas and wide-integer controls. The [exhibit commands](#rendering) write plots and table fragments to a separate directory.

`paper/sharing.py` computes Q/K, B/V and the population of vertices with minimum deletion count one, two or above two. For the sparse positive-pair baseline it charges the shared node, degree, edge and singleton directories, 8 bytes per positive key, an 8-byte offset per key and one sentinel, and 4 bytes per excess incidence. The CorePair denominator is the sum of actual lengths of the 13 arrays. Both sizes exclude the identity sidecar.

The full verifier covers all independent small-graph, Atlas, static census, cross-platform, external-engine, real-threshold, and protection data. The 4,194,304-vertex cycle checks all exported rows from the direct and resident paths against an independent 129-bit global target. The two packages under `history/` retain the earlier input normalization, original census, capacity, stress, downstream and cross-platform receipts. The LiveJournal point-in-time validation and older weighted component series keep their original measurement scope. Table 5(a) and the standard mixed-session clocks in Table 6 use the stored measurement binaries. The direct writer and GS comparisons have separate drivers under directory/ and experiments/gs/.
