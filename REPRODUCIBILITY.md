# CorePair reproducibility guide

Tianhao Li, Menglu Sun, Farhan Ullah, and Yue Zhao

Start with `sh scripts/check_quick.sh` from the repository root. This verifies the public tree against `SHA256SUMS`, rebuilds the engines, and exercises independent point, residual, weighted, and index-identity fixtures. The full verifier command in the [README](README.md#reproduce-the-experiments) also authenticates the nested archive manifests, reconstructs the archived evidence, and checks the complete wide-integer cycle. `--only-new` skips execution of the predecessor's full verifier while keeping the current-artifact checks and historical archive integrity checks.

Use a fresh scratch directory for each timing or rendering run. The archived `*_raw.csv`, gzip streams, and JSON receipts remain the observations of record. Peak RSS, wall clocks, and compiler fingerprints describe the environment in which each run was collected. Output times from a fresh host can differ. Compare input hashes, complete result sets, counters, and per-vertex digests for correctness. Use the original toolchain and workload settings for timing comparisons.

## Verification entry points

Run these commands from the repository root on little-endian Linux. Install the compiler, OpenSSL headers and pinned Python dependencies as described in the [README](README.md#reproduce-the-experiments). GCC/libstdc++ 14.2 matches the recorded bank-selection environment.

| Check | Command | Scope |
| --- | --- | --- |
| Quick correctness | `sh scripts/check_quick.sh` | Authenticate repository files, rebuild the engines and replay the point, residual, weighted and index-identity fixtures. |
| External point queries | `python3 -B point_lookup/verify.py` | Check 52 archived requests, sorted answers and 312 paired timing observations against the original trace. |
| Protection-policy scope | `python3 -B protection/policy_scope.py --check` | Reconstruct all 14 core–budget comparisons, the seven-policy frontier and the hidden-score tie comparison. |
| Complete offline evidence | `python3 -B verify_pvldb_evidence.py` | Authenticate the nested archives and replay all current and historical verification stages, including Atlas checks and the wide-integer cycle. |

For the complete run, place temporary files on a writable disk with several GiB free:

```sh
mkdir -p .work/verify-tmp
export TMPDIR="$PWD/.work/verify-tmp"
sh scripts/check_quick.sh
python3 -B point_lookup/verify.py
python3 -B protection/policy_scope.py --check
python3 -B verify_pvldb_evidence.py
```

The [GitHub Actions workflow](.github/workflows/quick-check.yml) runs the quick check on Linux for pushes and pull requests. The other three commands above can be run separately with the same checkout and dependency environment.

## Paper exhibits

This guide maps Figures 1–8 and Tables 1–8 to archived measurements, construction rules and regeneration scripts. `prior/` below denotes the unpacked root of `history/CorePair_PVLDB_Artifact.zip`. `cross/` denotes the unpacked root of `history/CorePair_Pokec_CrossPlatform_Data.zip`. Both archives are in the repository. Figure 1 and Table 1 describe the query plans and index layout; the remaining entries identify the empirical inputs and their regeneration commands.

| Exhibit | Recorded inputs or construction | Regeneration and validation |
| --- | --- | --- |
| Figure 1 and Table 1 | Logical query plan and thirteen factor arrays. The shared array format and identity record are in `factors/index.hpp`, `factors/factor_writer.hpp`, and `factors/index_metadata.hpp`. Concrete sizes and hashes are in `factors/results/*.manifest.json`. | `factors/verify_factors.py` checks the shipped layout and reference hashes. |
| Figure 2 | Four-vertex, two-round witness in `prior/theory/theory_evidence.json`. | `prior/theory/verify_theory.py` and `prior/theory/plot_motif.py`. |
| Table 2 | Seven complete banks in `prior/legacy/results/full_census.csv`. Exact ledger sources and hashes are indexed by `prior/legacy/results/input_members.csv` and `matched_exports.csv`. | `prior/legacy/derive_frozen_evidence.py` reconstructs the census and hard-witness counters from the cross-platform archive. |
| Figure 3 | Matched Pokec k=8 and k=24 Linux/Windows trials in `prior/legacy/results/platform_trials.csv`; the record of rounds and checks is in `cross/audit/paired_timings/results/`. | `prior/legacy/plot_platform.py`. `cross/audit/paired_timings/audit_paired_timings.py` reconstructs the original paired blocks. The four full vertex exports and their static native-build evidence are in `cross/evidence/windows/CorePair_Tier2_Windows_Receipts.zip`. |
| Table 3 | Six paired guarded residual and frozen implicit jobs per full-bank core in `residual/guarded_results/jobs.jsonl.gz`. Use `variant=guarded` and `requested_bank=0` in `residual/comparisons.csv`. `environment.json` identifies inputs and executables and `nodes.json` records full export hashes. | `residual/run_pairs.py --variant guarded --hash-only` runs new jobs. `residual/verify_residual.py` recomputes the summaries and checks the shipped receipts. `--replay-oracle` adds exhaustive Atlas checks. |
| Table 5 | Seven configurations, 21 index builds and 21 fresh reader opens in `factors/results/{build_raw,reader_raw}.csv`; 150,528 three-way observations in `*.points.csv.gz`. The table uses the positive active–active stratum. | `factors/build_cases.py`, `factors/point_cases.py`, `factors/summarize.py`, `paper/point_table.py`, and `factors/verify_factors.py`. `clock_control.csv` records timer overhead. |
| Figure 7 and Table 6 | `mixed/results/*_curve.csv`, `*_mixed.csv`, `*_writers.csv`, and `*_ledgers.csv`. Derived prefixes and session totals are in `prefix_medians.csv` and `session_summary.csv`. | `mixed/run_sessions.py`, `mixed/summarize.py`, `paper/plot_sessions.py`, and `paper/mixed_table.py`. The archived crossover is the first sustained strict crossing. |
| Table 7 | `mixed/results/*_banks.csv`, `*_bank_timing.csv`, and `*_fresh_b.csv`; summaries in `bank_projection.csv` and the same-bitmap measurement at mixed step six. | `mixed/run_sessions.py`, `mixed/summarize.py`, and `paper/bank_table.py`. The table distinguishes fresh B, resident C, and the resident same-bitmap comparison. |
| Figure 4 | Controlled layout kernels, CSR visits and rollbacks in `prior/stress/results/`, including retained superseded measurements. | `prior/stress/run_stress.py`, `count_csr.py`, `measure.cpp`, `verify_stress.py`, and `plot_stress.py`. The frozen sources used by the root builds are in `stress/engines/`. |
| Figure 5 and Table 4 | LiveJournal and Orkut capacity processes and node exports in `prior/scale/raw/`; `capacity_claims.csv` records the exact two-row capacity summary. | `prior/scale/capacity.py`, `scale/verify_scale.py`, and `scale/plot_capacity.py`. The [capacity protocol](#large-network-and-historical-runs) identifies memory and measurement boundaries. |
| Figure 6 | Five thresholds per network in `spectrum/raw/spectrum.csv`; all 25 cases have process receipts. Nineteen vertex tables are stored directly and six are referenced by `ledger_references.json`. | `spectrum/run_spectrum.py`, `check_deep.py`, `max_shell.py`, `verify_spectrum.py`, and `plot_spectrum.py`. |
| Figure 8 | Seven top-100 ranking comparisons and endpoint rescues in `prior/utility/results/` and `prior/anchors/results/`. | `prior/utility/query_utility.py`, `utility/plot_utility.py`, `anchors/verify_anchors.py`, and `anchors/plot_rescues.py`. |
| Table 8 | All-target and hidden-target rescues for 98 whole-network interventions in `protection/results/policy_outcomes.csv`. The manuscript displays Amazon k=5 at 1%, and Pokec k=24 at 1% and 5%. `protection/results/raw/` links solver counters, vertex selections and deltas to primary records. | `prior/anchors/anchor_replay.py` produces the underlying physical solves. `protection/global_protection.py rebuild`, `protection/verify_protection.py`, and `paper/protection_table.py` reconstruct and check the table. |

## Render from archived measurements

Activate the environment described in the [README](README.md#reproduce-the-experiments). From the repository root:

```sh
out=$(mktemp -d)
unzip -q history/CorePair_PVLDB_Artifact.zip -d "$out"
prior="$out/CorePair_PVLDB_Artifact"
python3 -B "$prior/theory/plot_motif.py" "$prior/theory/theory_evidence.json" "$out/figure02.pdf"
python3 -B "$prior/legacy/plot_platform.py" "$prior/legacy/results/platform_trials.csv" "$out/figure03.pdf"
python3 -B paper/point_table.py --out "$out/table05.tex"
python3 -B paper/plot_sessions.py --out "$out/figure07.pdf"
python3 -B paper/mixed_table.py --out "$out/table06.tex"
python3 -B paper/bank_table.py --out "$out/table07.tex"
python3 -B "$prior/stress/plot_stress.py" --out "$out/figure04.pdf"
python3 -B "$prior/scale/plot_capacity.py" "$prior/scale/raw" "$out/capacity_stages.csv" "$out/figure05.pdf"
python3 -B spectrum/plot_spectrum.py spectrum/raw/spectrum.csv "$out/figure06.pdf"
python3 -B "$prior/utility/plot_utility.py" "$prior/utility/results" "$out/figure08.pdf"
python3 -B paper/protection_table.py --out "$out/table08.tex"
```

To reconstruct the inputs for Tables 2–4, use `legacy/derive_frozen_evidence.py FROZEN --out OUT` from the predecessor, `residual/verify_residual.py` from this repository, and `scale/verify_scale.py --write-capacity OUT.csv` from the predecessor. The index layout for Table 1 is recorded in `factors/results/*.manifest.json`.

### Tie-breaking at the 5% pin budget

The AstroPh 10 comparison in Section 8.2 uses the same 409 pins and the same 12,604,512,151 eligible edge pairs for each policy. The pre-intervention denominators are 1,600,468,084 total exits and 34,878 hidden exits. The three policies save 265,172,508 total exits with excess exposure, 24,804,492 with hidden exposure and canonical-ID ties, and 660,432,589 with hidden exposure and total exposure as the secondary score. Each saves all 34,878 hidden exits. [Integer counts and hashes](protection/results/astro_tiebreak.csv)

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

The downloader checks the source gzip's SHA-256 before moving it into the cache, compiles the frozen sorter, and verifies both normalized files before publishing `graphs/DATASET/`. A previously downloaded source must have the exact upstream filename and bytes. Pass `--sources /path/to/cache` to use that copy. Delete or replace a corrupted local cache entry before retrying. If SNAP changes a source file, recover the matching version through an authorized source verified against the published checksum. The repository distributes Graph Atlas fixtures and derived results under the notices described in [THIRD_PARTY.md](THIRD_PARTY.md). Pokec, LiveJournal, and Orkut compressed inputs exceed GitHub's 100 MiB per-file limit. The other raw SNAP downloads use the same upstream workflow. See [GitHub's file-size limits](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github).

## Repeat the main measurements

Run these commands in a separate writable copy of the repository. The factor and mixed drivers share the copy's `factors/results` for the regenerated index manifests and point selection order. The commands replace result files in that copy. Keep the case ordering and three matched rounds when comparing with the archived runs. The archived timings used an AMD EPYC 9V74, GCC 14.2 and CPU 1. Select an eligible logical CPU on your host. The point and session drivers use an 8 GiB address-space cap.

For an initial real-network check, prepare only `astro` and run `mixed/run_sessions.py` with `--cases astro10 --trials 3` and a fresh output directory. This uses the archived point selection and reproduces the weighted, bitmap, and point ledger comparisons on one core.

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

`factors/verify_factors.py` also accepts `--frozen-census` with the full census from the predecessor. The measured point route order is D/S/R and the session plan order rotates ABC/BCA/CAB. Keep the same seeds, compiler and libstdc++ implementation for restricted-bank selection. The clock control covers 100,000 back-to-back reads. Summary scripts that accept `--write`, `--write-derived` or an output path under `results/` can replace archived tables. Run those commands only against a scratch copy.

## Large network and historical runs

- **Capacity and Figure 5.** Use the extracted [capacity protocol](history/README.md) under `scale/README.md` in the predecessor. Run LiveJournal before Orkut. The protocol retains the page cache, runs one full node export separately, and measures three time-only processes per graph. Its memory cap accounts for current host or cgroup limits and reserved headroom. Run the large-graph workloads sequentially on a host with ample available memory. The Orkut run can cross the 512 MiB reserve on an 8 GiB guest. Use a guest with more headroom and keep the guard enabled. The OpenMP appendix is a separate run and assumes eight eligible CPUs for its full schedule.
- **Threshold spectrum.** Prepare Amazon, DBLP, Pokec, LiveJournal and Orkut through the dataset command above. Pass the same `graphs/` directory to `--small-graphs` and `--large-graphs` in [spectrum/README.md](spectrum/README.md). Both directory arguments are explicit. Point all capacity-related drivers at the same `--lock` path and leave the historical process timeouts and memory caps in effect for comparable runs.
- **Cross-platform.** The archived Windows receipts can be verified without executing the included PE binaries. Fresh Windows measurements use native 64-bit Python and MSYS2 MinGW-w64, a compatible compiler path passed explicitly, and the same normalized Pokec snapshot. The run notes in the cross-platform archive describe the Windows Job Object caps and matched order. Linux RSS and Windows working set or commit are different measurements.
- **Protection.** Run `protection/verify_protection.py --prior-artifact "$prior"` to validate the recorded raw sources. To rebuild the deterministic derived tables, run `protection/global_protection.py rebuild --frozen history/CorePair_Pokec_CrossPlatform_Data.zip --prior-artifact "$prior" --output "$out/protection"`. See [protection/README.md](protection/README.md) for the independent Atlas first-round check and the whole-network re-solve inputs.

## Integrity and provenance

`SHA256SUMS` covers all tracked payloads except the two checksum lists. `MANIFEST.sha256` is an identical compatibility copy. Verify with `sha256sum --strict -c SHA256SUMS`. After editing repository payloads, stage all payload changes, run `python3 -B scripts/refresh_checksums.py`, and stage both refreshed lists. `python3 -B scripts/refresh_checksums.py --check` checks coverage against the Git index. The nested archives carry their own original-format manifests. `provenance/build.json` binds the measured binaries in `bin/` to their source fingerprints. The [archived build recipe](provenance/build-measured.sh) supplies the fingerprinted build entry point from the original delivery. The supported root `build.sh` writes to a separate working directory. `provenance/baselines.json` binds the two distributed historical archives used by the verifiers. [Historical archive notes](history/README.md) explain the public packaging changes. Original timing and measurement receipts remain the source for the paper's numbers. The historical ranking replay compares two derived floating-point columns with absolute tolerances (`2e-11` for the tie-averaged intersection and `1e-14` for Spearman correlation). It checks every other column, row order, and shortlists exactly.
