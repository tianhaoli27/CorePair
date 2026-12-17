# Weighted residual aggregation and query sessions

The driver runs three single-threaded plans against the same immutable snapshot.
A installs each singleton residual, filters active candidates by shared boundary
length, regroups eligible second failures by conditional corona and applies
weighted class credits and singleton deductions. B is the fused weighted
boundary join. C opens one set of thirteen arrays and uses that same copy for
projection and point decoding. Each A/B aggregate starts with empty profiles.
Their interactive requests reuse the graph and a sparse rollback simulator.

## Build and replay

Use the commands in [the measurement guide](../REPRODUCIBILITY.md#measurement-setup). The binary set is built by `sh build.sh OUTPUT`. Artifacts in results keep the raw operations, full-ledger hashes, standalone comparisons, bitmap definitions, same-host fresh bank passes and measured prefix medians. `results/environment.json` identifies the binary for each timed entry point.

## Workloads and clocks

* Curve. A and B load the graph and extract its core once. C starts a fresh
  builder on the same graph, closes the index and opens it in a fresh reader.
  Sixteen consecutive requests alternate inverse endpoint-degree and
  seeded hash-skew policies. Inverse coefficients are 512 through 65,536
  by powers of two. The eight skew seeds are in run_sessions.py. Every request
  includes generating weights, aggregating, finalizing and consuming the
  complete in-memory ledger. Prefixes are CLOCK_MONOTONIC observations from the
  parent origin, with no extrapolation from component medians.
* Mixed. The requests in order are one unit census, four nonuniform
  policies, four caller-supplied 50% bitmap banks with distinct seeds, and
  1,024 positive active--active point queries. The point IDs and order come
  from trial 0, stratum aa_plus, sorted by sample number. Files for
  the common request inputs are prepared before the session. All plans read
  the bitmap, apply weights and return complete results during the query.
  The point block includes reading the common request trace and consuming
  sorted vertex IDs. A/B allocate one fresh sparse simulator for this block
  and charge all 1,024 rollbacks. C reuses its open reader.
* Measurement order. Untimed full exports precede each timing series. Each
  curve and mixed protocol has three matched rounds in orders ABC, BCA, CAB.
  A cold session total is the external parent-to-child-return wall time, which
  includes process exit. A cold prefix ends after the corresponding answer
  in the child. A resident prefix starts immediately after setup and ends at
  the same answer. Each C timing round that starts at the graph writes a new
  physical index. During repeated projection the resident reader issues zero
  peel calls. The first and first sustained strict crossings are both in the
  summary; the paper reports the latter. Ties do not count as wins.
* Boolean bank table. The fresh B process selects the seed-71 bank from normalized input and includes setup and ledger finalization. Resident C consumes the supplied bitmap and builds Boolean weights inside its query clock. Both run on the same host and CPU. The operation clocks at mixed step six compare B and C with both resident and the same supplied bitmap.

## Raw files

| Path under mixed/results | Contents |
|---|---|
| snapshot_checks.csv | Source gzip, canonical binary graph and ID-map hashes and lengths for seven distinct real networks |
| CASE_curve.csv, CASE_mixed.csv | Every plan, trial and request. Build, load, weight setup, projection, operation and prefix clocks; external session wall time; RSS; peel counts; complete-result checksums |
| CASE_curve_writers.csv, CASE_mixed_writers.csv | Each timed fresh builder's complete solver counters, result fingerprint and external wall time |
| CASE_banks.csv, CASE_bank_timing.csv | Supplied bitmap fingerprints and preparation clocks; three measured projections at each of six fractions |
| CASE_fresh_b.csv, CASE_standalone.csv | The three fresh B passes per fraction, and independently compiled weighted unit-ledger receipts |
| CASE_ledgers.csv | Complete byte-comparison receipts for seven aggregate policies and the sorted point answers in each timed configuration |
| atlas_ledgers.csv, atlas.json | SHA-256 values for independent induced-subset truth, compiled weighted RCA and compiled factors at every graph/threshold/policy; maximum-weight and zero-bank checks |
| livejournal8_ledgers.csv, livejournal8.json | Five additional complete ledger comparisons on a seventh distinct network, including arbitrary unsigned-32-bit weights with a bitmap and the reference historical unit census |
| session_summary.csv, prefix_medians.csv, bank_projection.csv | Derived cold/resident totals, both crossover definitions, every prefix median/range and exact Boolean bank timings |

The seven timed cores are Amazon 5, AstroPh 10, DBLP 10, YouTube 8,
Wiki-Talk 10, Pokec 8 and Pokec 24. The writer reproduces each recorded
13-array manifest before timed execution. For each of these cores the four
seed-71/unit/nonuniform comparisons also have recorded full-ledger SHA-256
anchors. The remaining three half-bank exports and the 1,024-row point export
are freshly byte-compared across all plans. LiveJournal adds unit, inverse,
skew, 50% Boolean and masked arbitrary-weight controls. Raw benchmark graphs
and intermediate full text exports can be regenerated using the commands
above. All data required by the offline verifier are included in this package.
