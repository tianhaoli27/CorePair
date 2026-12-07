# CorePair

**CorePair: Factorized Query Processing for Exact Second-Order Graph Core Resilience**

Tianhao Li, Menglu Sun, Farhan Ullah, and Yue Zhao

Tianhao Li, Menglu Sun, and Yue Zhao are at Wenzhou-Kean University, Wenzhou, China. Farhan Ullah is at Prince Mohammad Bin Fahd University, Khobar, Saudi Arabia.

CorePair answers exact queries about two edge failures on the same immutable graph snapshot. Given a simple undirected graph, a core threshold *k*, and two distinct eligible edges in the original *k*-core, a point query returns the sorted canonical IDs of the vertices that leave the core after both deletions. The input dictionary `graph.ids.u32` maps each canonical vertex ID to its source label. Aggregate queries count departures over an eligible edge bank and support per-edge weights and caller-supplied bank bitmaps.

The [reproducibility guide](REPRODUCIBILITY.md#paper-exhibits) maps Figures 1–8 and Tables 1–8 to archived measurements, construction rules and regeneration scripts.

## System architecture

The implicit boundary join extracts the *k*-core, groups active edges by their degree-*k* corona, and identifies candidate interactions at surviving boundary vertices. The factor writer records singleton departures and joint corrections in 13 little-endian arrays. The experiments compare guarded residual-corona aggregation (Plan A), an implicit CSR boundary join for direct aggregation and factor construction (Plan B), and a resident factor index for point decoding and weighted projection (Plan C). The session driver runs the plans against the same workloads.

| Component | Implementation |
| --- | --- |
| Core extraction, singleton propagation, and implicit join | [`stress/engines/`](stress/engines/) |
| Factor materialization, index layout, and point decoder | [`factors/`](factors/) |
| Weighted aggregation, bank selection, and session scheduling | [`weights/`](weights/) and [`mixed/`](mixed/) |
| Residual-corona baseline and independent correctness checks | [`residual/`](residual/) and [`review/`](review/) |

## Technical contributions

- An exact factorization separates singleton losses from additional joint losses. Active corona groups and shared silent-edge centers let multiple edge pairs reuse the same correction.
- The implicit CSR plan reconstructs silent-edge endpoint postings from the graph and uses boundary witnesses to admit representative joint peels.
- The persistent index supports exact departure sets and repeated weighted or restricted-bank censuses. The experiments compare direct and resident plans with startup, index construction, and per-request work accounted for separately.

## Requirements and build

Use little-endian Linux, Python 3.11 or newer, a GCC C++20 toolchain, and OpenSSL 3 development headers. The benchmark scripts use Linux CPU affinity and memory accounting. Match the archived x86-64 GCC/libstdc++ 14.2 environment for timing comparisons and seeded bank selection.

On Debian 13 or a compatible distribution, install the build tools from the repository root:

```sh
sudo apt-get update
sudo apt-get install g++ libssl-dev python3 python3-venv coreutils diffutils gzip unzip util-linux
```

`sh build.sh` builds fresh executables in `.work/bin/`. Pass a directory to build elsewhere. The eight executables under `bin/` are the measured Linux x86-64 copies used for provenance checks.

## Quick start

Run the small offline checks from the repository root. They build from source, compare exact departure sets with independent peeling, and replay the point, residual, weighted, and snapshot-identity fixtures.

```sh
sh scripts/check_quick.sh
```

The generated point suite covers 110 graphs, 354 graph–threshold cells, and 25,611 unordered edge pairs. Its receipts are written under `.work/quick/`. To inspect a four-cycle directly:

```sh
work=$(mktemp -d)
python3 - "$work/graph.u32" <<'PY'
import struct
import sys
from pathlib import Path

edges = [(0, 1), (0, 3), (1, 2), (2, 3)]
Path(sys.argv[1]).write_bytes(b"".join(struct.pack("<II", *edge) for edge in edges))
PY
PAIRCORE_FACTORS="$work/index" .work/quick/bin/build_factors "$work/graph.u32" 2 0 71 indexstar 1
.work/quick/bin/point --verify-sha256 "$work/index"
.work/quick/bin/point enumerate "$work/index"
```

Each row begins with two zero-based core-edge IDs, followed by the sorted canonical vertex IDs of the departing vertices. All six rows in the example end in `0,1,2,3`. The `enumerate` command is bounded to small fixtures.

The [GitHub Actions workflow](.github/workflows/quick-check.yml) calls the same offline check on Linux. The quick check uses the Python standard library. The [reproducibility guide](REPRODUCIBILITY.md#verification-entry-points) lists all four verification entry points.

## Reproduce the experiments

Use Python 3.11–3.13 for the pinned verification and plotting dependencies:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
```

The external point-query trace and protection-policy scope each have a focused offline check:

```sh
python3 -B point_lookup/verify.py
python3 -B protection/policy_scope.py --check
```

Run the full offline verifier to authenticate the source and result files, audit the archived runs, and replay the independent Atlas, weighted, point, and protection checks. Set `TMPDIR` to a writable disk-backed directory with several GiB free for the 4,194,304-vertex cycle and full ledger comparisons.

```sh
mkdir -p .work/verify-tmp
TMPDIR="$PWD/.work/verify-tmp" python3 -B verify_pvldb_evidence.py --json .work/verification.json
```

To inspect the checkout without a build, run `sha256sum --strict -c SHA256SUMS` from the repository root.

The [reproducibility guide](REPRODUCIBILITY.md) maps all eight figures and eight tables to the recorded runs. Point lookups appear in Table 5, mixed sessions in Figure 7 and Table 6, and bank slices in Table 7. The guide gives commands for rendering the exhibits and repeating the timing runs in a separate scratch tree. [APPENDIX_REPRODUCIBILITY.md](APPENDIX_REPRODUCIBILITY.md) describes the timed regions, binary provenance, and index format.

The seven-core protection comparison includes the 5% AstroPh tie-break re-solve. A separate single-CPU pilot records the Guo–Sekerinski and CorePair answers and timings for 52 ordered requests. [Protection comparison](REPRODUCIBILITY.md#tie-breaking-at-the-5-pin-budget) · [External point queries](point_lookup/README.md)

## Datasets

The eight network inputs come directly from [Stanford SNAP](https://snap.stanford.edu/data/). The repository contains exact URLs, source SHA-256 values, row caps, and expected hashes for the normalized edge files and ID maps. Obtain one small network with:

```sh
python3 -B inputs/prepare_graphs.py --work "$PWD/.work/data" astro
```

See [dataset acquisition and sizes](REPRODUCIBILITY.md#datasets) for all inputs, the offline cache option, and data attribution. The offline checks use the included fixtures and research receipts.

## Repository layout

| Path | Contents |
| --- | --- |
| `factors/`, `mixed/`, `weights/` | Factor index, physical query plans, workload drivers, and recorded results |
| `residual/`, `spectrum/`, `protection/` | Residual baselines, threshold sweeps, protection experiments, and verification |
| `stress/`, `paper/` | Frozen solver sources and exhibit renderers |
| `point_lookup/` | External point-query driver, fixed trace, paired timings and answer checks |
| `inputs/`, `scripts/`, `review/` | Dataset preparation and correctness checks |
| `bin/`, `provenance/` | Measured executables, hashes, and environment receipts |
| `history/` | Predecessor census, capacity, stress, and Linux/Windows evidence |

The historical archives are dependencies of dataset normalization and the full offline verifier. Their raw measurements, solver sources, binaries and per-vertex exports are retained. Superseded implementation copies, research proposals and unrelated candidate studies are omitted. See [historical evidence](history/README.md).

## Citation

Cite Tianhao Li, Menglu Sun, Farhan Ullah, and Yue Zhao, *CorePair: Factorized Query Processing for Exact Second-Order Graph Core Resilience*. Include the [repository URL](https://github.com/tianhaoli27/CorePair) and the Git commit you used. Citation metadata is available in [CITATION.cff](CITATION.cff).
