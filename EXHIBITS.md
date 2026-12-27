# Exhibit index

Each entry gives the manuscript location, data, driver, clock, expected result and check. The [main index](checks/exhibits.csv) lists 44 figures and tables in the article and technical notes. The [supplemental index](checks/supplemental-exhibits.csv) covers the protection plot. Paths use the repository root. A name after `!` denotes a member of the preceding ZIP. The archive remains unopened until a check needs it.

[Technical and Reproducibility Notes](docs/technical_notes.pdf) · [Amazon controls](#controls) · [Claim index](checks/claim-evidence.csv)

## Setup

Use the [environment and dependency guide](REPRODUCIBILITY.md) first. Set `TPL` to an authenticated template directory. Choose a new work root and use the following definitions for the commands below.

```bash
W=$(mktemp -d)
PINNED="$PWD/history/CorePair_Pokec_CrossPlatform_Data.zip"
P0="$W/CorePair_PVLDB_Artifact"
G="$W/data/graphs"
unzip -q history/CorePair_PVLDB_Artifact.zip -d "$W"
```

Run each shared command once. Rendering creates all figures, a standalone PDF of the three TikZ examples and the technical notes. The table command verifies values against the supplied TeX sources through the cell map. Table 1 is an analytical specification. The online graph command is `python3 -B scripts/benchmark.py graphs "$W/data"`. Set `G` to a verified local cache to reuse inputs. Campaigns require new output directories. The capacity check reconstructs evidence from recorded runs. The procedure for fresh capacity runs is in `$P0/scale/README.md`. Verification and rendering do not measure query latency.

<a id="f1"></a>

## Figure 1 · Disjoint supports before replay

§1 · CPU-independent · Python 3.11+, local fixtures and rendering stack. No clock comparison.

- **Evidence**  `checks/figure1.json`
- **Code**  `checks/figure1.py`, `figures/diagrams.tex`
- **Replay or check**  `python3 -B checks/figure1.py`
- **Render or map**  `python3 -B scripts/render.py "$W/render" "$TPL"`
- **Expected**  `figures/01_overview.tex` — Of the 55 unordered pairs, the illustrated AA factor covers nine and contributes 36 excess rows.
- **Verification**  Compare the AA factor with `checks/figure1.json`. The AS and SS examples are separate controls.

<a id="f2"></a>

## Figure 2 · Loss propagation

§2 · CPU-independent · Python 3.11+, local fixtures and rendering stack. No clock comparison.

- **Evidence**  `figures/02_cascade.tex`
- **Code**  `scripts/verify_release.py`, `figures/diagrams.tex`
- **Replay or check**  `bash offline.sh integrity`
- **Render or map**  `python3 -B scripts/render.py "$W/render" "$TPL"`
- **Expected**  `figures/02_cascade.tex` — Removing edges 12 and 23 together empties the 2-core.
- **Verification**  Recompute both singleton survivors and the pair in supports().

<a id="f3"></a>

## Figure 3 · Structural rules and executor agreement

§4.1 · Intel Xeon Platinum 8573C · Linux, C++20, Python, authenticated inputs and rendering stack. Five independent processes per cell. Keep wall, service and joint loop separate.

- **Evidence**  `validation/results/raw/D.jsonl`, `validation/results/raw/D2.jsonl`, `validation/results/processed/D_cells.csv`, `validation/results/processed/D_gaps.csv`, `validation/results/processed/D_struct.csv`, `validation/results/processed/D_contrasts.csv`
- **Code**  `validation/src/decouple.cpp`, `validation/scripts/dec_stats.py`, `plots/supports.py`
- **Replay or check**  `python3 -B scripts/benchmark.py controls "$W/controls" --graphs "$G"`
- **Render or map**  `python3 -B scripts/render.py "$W/render" "$TPL"`
- **Expected**  `figures/attribution.pdf` and `figures/04_transfer.tex` — 168 scored cells, 840 processes. The Amazon contrast schedules 1,513,403 and 52 branches.
- **Verification**  Check bank digests, outputs, dispatch counts and gaps. Exclude seven reference processes.

<a id="f4"></a>

## Figure 4 · Screening and ranking

§4.2 · Intel Xeon Platinum 8573C · Linux, C++20, Python, authenticated inputs and rendering stack. Ordered replay. Separate build from incremental work. See Table S2 for the paired total.

- **Evidence**  `sampling/results/raw/V.jsonl`, `sampling/results/processed/V.csv`, `sampling/results/processed/phase-medians.csv`
- **Code**  `sampling/src/significance.cpp`, `sampling/scripts/process.py`, `sampling/scripts/verify.py`, `plots/supports.py`
- **Replay or check**  `python3 -B scripts/benchmark.py ordered "$W/ordered" --graphs "$G"`
- **Render or map**  `python3 -B scripts/render.py "$W/render" "$TPL"`
- **Expected**  `figures/screening.pdf` — Six cores, four fractions and seven seeds per core plus six screens.
- **Verification**  Check digests, 174 accuracy and tie records, and plots/supports.json. No earlier timing input.

<a id="f5"></a>

## Figure 5 · Threshold spectrum

§6 · AMD EPYC 9V74 · Linux, C++20, Python, authenticated inputs and rendering stack. Three process trials where feasible. Preserve recorded fast paths and size checks.

- **Evidence**  `spectrum/raw/spectrum.csv`
- **Code**  `spectrum/run_spectrum.py`, `spectrum/verify_spectrum.py`, `plots/collect.py`, `plots/draw.py`
- **Replay or check**  `python3 -B scripts/benchmark.py spectrum "$W/spectrum" --graphs "$G"`
- **Render or map**  `python3 -B scripts/render.py "$W/render" "$TPL"`
- **Expected**  `figures/spectrum.pdf` — Five thresholds on each of five networks.
- **Verification**  Run bash offline.sh archives and compare plots/values.json.

<a id="f6"></a>

## Figure 6 · Repeated weights

§7.2 · AMD EPYC 9V74 · Linux, C++20, Python, authenticated inputs and rendering stack. Cumulative prefixes of 16 requests, retaining the recorded build charge.

- **Evidence**  `mixed/results/prefix_medians.csv`, `mixed/results/session_summary.csv`
- **Code**  `mixed/run_sessions.py`, `mixed/summarize.py`, `mixed/session.cpp`, `plots/collect.py`, `plots/draw.py`
- **Replay or check**  `python3 -B scripts/benchmark.py sessions "$W/sessions" --graphs "$G"`
- **Render or map**  `python3 -B scripts/render.py "$W/render" "$TPL"`
- **Expected**  `figures/06_reuse.pdf` — Three panels of prefix costs.
- **Verification**  Check mixed summaries and every plotted prefix in plots/values.json.

<a id="supp-protection"></a>

## Supplemental exhibit · Ranking overlap and endpoint rescues

§8 · AMD EPYC 9V74 · Linux, C++20, Python, authenticated inputs and rendering stack. Derived rankings and rescues. No timing ratio.

- **Evidence**  `$P0/utility/results/rankings.csv`, `$P0/utility/results/hardening.csv`
- **Code**  `$P0/utility/query_utility.py`, `$P0/utility/verify_utility.py`, `plots/collect.py`, `plots/draw.py`
- **Replay or check**  `(cd "$P0" && python3 utility/query_utility.py "$PINNED" "$W/utility" && python3 utility/verify_utility.py)`
- **Render or map**  `python3 -B scripts/render.py "$W/render" "$TPL"`
- **Expected**  `figures/07_protection.pdf` — Jaccard overlap and coverage under the stated pin budget.
- **Verification**  Rebuild from the two recorded CSVs. Full upstream rerun via bash offline.sh extended.

<a id="f7"></a>

## Figure 7 · A signed-arc counterexample

§9.1 · CPU-independent · Python 3.11+, local fixtures and rendering stack. Signed SNAP projection. No timed claim.

- **Evidence**  `recursive/results/fig-a-trace.csv`, `validation/results/raw/triple.csv`
- **Code**  `recursive/src/triple_rows.cpp`, `recursive/scripts/prepare.py`, `figures/diagrams.tex`
- **Replay or check**  `python3 -B scripts/benchmark.py epinions "$W/epinions"`
- **Render or map**  `python3 -B scripts/render.py "$W/render" "$TPL"`
- **Expected**  `figures/08_signature.tex` — Five states at vertex 90.
- **Verification**  Compare the rebuilt trace byte for byte with both stores.

<a id="f8"></a>

## Figure 8 · Banks, rewrites and reuse

§9.2 · Intel Xeon Platinum 8573C · Linux, C++20, Python, authenticated inputs and rendering stack. Read each panel from its own cohort. Distinguish compiled and cold sessions.

- **Evidence**  `recursive/results/density.jsonl`, `recursive/results/density-summary.csv`, `recursive/results/phase-brackets.jsonl`, `recursive/results/density-extra.jsonl`, `recursive/results/phase-confirm.jsonl`, `recursive/results/phase-confirm-medians.jsonl`, `recursive/results/phase-validation.jsonl`, `recursive/results/phase-validation-metrics.jsonl`, `recursive/results/phase-envelope.jsonl`, `recursive/results/fan.jsonl`, `recursive/results/fan-summary.csv`, `recursive/results/sessions.jsonl`, `recursive/results/session-summary.csv`
- **Code**  `recursive/src/engine.cpp`, `recursive/scripts/density.py`, `recursive/scripts/crossings.py`, `recursive/scripts/confirm_phase.py`, `recursive/scripts/phase_envelope.py`, `scripts/verify_grid.py`, `recursive/scripts/fan.py`, `recursive/scripts/sessions.py`, `recursive/scripts/analyze.py`, `plots/collect.py`, `plots/draw.py`
- **Replay or check**  `python3 -B scripts/benchmark.py roles "$W/roles"`
- **Render or map**  `python3 -B scripts/render.py "$W/render" "$TPL"`
- **Expected**  `figures/09_directed.pdf` — Median reversal, two validation grids, fan-out and 16 cumulative requests.
- **Verification**  Run `python3 -B scripts/verify_grid.py` to reconstruct the marked reversals and the tested grid points. Check fan-out and index outputs separately.

The diamonds locate intervals in which median wall times reverse order. For the [two-cohort check](checks/README.md#bank-densities-in-figure-8), the suffix consists of Epinions 5%, 7.5% and 10%, and Bitcoin OTC 20% and 25%.

<a id="t1"></a>

## Table 1 · Execution and index bounds

§3 · CPU-independent · Python 3.11+, local fixtures. Analytical costs.

- **Evidence**  `tables/table1.tex`
- **Code**  `factors/factor_writer.hpp`, `factors/index.hpp`, `residual/residual_guarded.cpp`, `tables/table1.tex`
- **Replay or check**  `bash offline.sh correctness`
- **Render or map**  `cat tables/table1.tex`
- **Expected**  `tables/table1.tex` — 13 arrays and access bounds.
- **Verification**  Inspect the writer and reader side by side. Verify index identity and point answers. The bounds require mathematical review.

<a id="t2"></a>

## Table 2 · Full-bank census

§4 · AMD EPYC 9V74 · Linux, C++20, Python, authenticated inputs. Exact counts. No rate conversion.

- **Evidence**  `$P0/legacy/results/full_census.csv`, `history/CorePair_Pokec_CrossPlatform_Data.zip`
- **Code**  `$P0/legacy/derive_pinned_evidence.py`, `scripts/tables.py`
- **Replay or check**  `python3 "$P0/legacy/derive_pinned_evidence.py" "$PINNED" --out "$W/derived"`
- **Render or map**  `python3 -B scripts/tables.py`
- **Expected**  `tables/table2.tex` — Full-bank rows by graph and threshold.
- **Verification**  Check printed cells with python3 -B scripts/tables.py. Cross-check pinned census hashes with bash offline.sh archives.

<a id="t3"></a>

## Table 3 · Residual aggregation, boundary join and incremental maintenance

Panel (a) · §4.3 · AMD EPYC 9V74 · Linux, C++20, Python, authenticated inputs. Separate kernel medians, process wall and peak RSS.

- **Evidence**  `residual/comparisons.csv`, `residual/summary.csv`
- **Code**  `residual/run_pairs.py`, `residual/verify_residual.py`, `residual/residual_guarded.cpp`, `scripts/tables.py`
- **Replay or check**  `python3 -B scripts/benchmark.py sessions "$W/sessions" --graphs "$G"`
- **Render or map**  `python3 -B scripts/tables.py`
- **Expected**  `tables/table3.tex` — Full and restricted banks.
- **Verification**  Check printed cells with python3 -B scripts/tables.py. Verify comparison cells and Atlas with bash offline.sh archives.

Panel (b) · §4.1 · Intel Xeon Platinum 8573C. The [recorded runs](local_join/results/maintenance) compare Plan B with incremental maintenance using one or eight workers. Run `python3 -B local_join/summarize.py` to reproduce [the rows](tables/gsrows.tex) from the three process times per method and worker count.

<a id="t4"></a>

## Table 4 · Capacity at k = 8

§6 · AMD EPYC 9V74 · Linux, C++20, Python, authenticated inputs. Three fresh processes. Keep profile plus query distinct from file-to-answer time.

- **Evidence**  `$P0/scale/raw/capacity_claims.csv`, `$P0/scale/raw/livejournal.k8.timing1.csv`, `$P0/scale/raw/livejournal.k8.timing2.csv`, `$P0/scale/raw/livejournal.k8.timing3.csv`, `$P0/scale/raw/orkut.k8.timing1.csv`, `$P0/scale/raw/orkut.k8.timing2.csv`, `$P0/scale/raw/orkut.k8.timing3.csv`
- **Code**  `$P0/scale/README.md`, `$P0/scale/capacity.py`, `$P0/scale/verify_scale.py`, `scripts/tables.py`
- **Replay or check**  `(cd "$P0" && python3 scale/verify_scale.py --pinned "$PINNED")`
- **Render or map**  `python3 -B scripts/tables.py`
- **Expected**  `tables/table4.tex` — LiveJournal and Orkut.
- **Verification**  Check printed cells with python3 -B scripts/tables.py. Execute scale/README.md in the extracted archive for a fresh run.

<a id="t5"></a>

## Table 5 · Resident index and point probes

§7.1 · AMD EPYC 9V74 · Linux, C++20, Python, authenticated inputs. Warm filesystem open and resident point probes have different clocks.

- **Evidence**  `factors/results/layout_summary.csv`, `factors/results/point_summary.csv`
- **Code**  `paper/point_table.py`, `factors/build_cases.py`, `factors/point_cases.py`, `scripts/tables.py`
- **Replay or check**  `python3 -B scripts/benchmark.py sessions "$W/sessions" --graphs "$G"`
- **Render or map**  `python3 -B scripts/tables.py`
- **Expected**  `tables/table5.tex` — Index sizes, open costs and lookup summaries.
- **Verification**  Check printed cells with python3 -B scripts/tables.py. Check full projected sets with bash offline.sh archives.

<a id="t6"></a>

## Table 6 · Mixed workloads

§7.2 · AMD EPYC 9V74 · Linux, C++20, Python, authenticated inputs. Three request orders. Cold totals include construction and exit.

- **Evidence**  `mixed/results/session_summary.csv`
- **Code**  `paper/mixed_table.py`, `mixed/run_sessions.py`, `mixed/summarize.py`, `scripts/tables.py`
- **Replay or check**  `python3 -B scripts/benchmark.py sessions "$W/sessions" --graphs "$G"`
- **Render or map**  `python3 -B scripts/tables.py`
- **Expected**  `tables/table6.tex` — Cold and resident session results.
- **Verification**  Check printed cells with python3 -B scripts/tables.py. Verify output ledgers and preserve order identifiers.

<a id="t7"></a>

## Table 7 · Network-wide protection

§8 · AMD EPYC 9V74 · Linux, C++20, Python, authenticated inputs. Counts and proportions. No runtime comparison.

- **Evidence**  `protection/results/policy_outcomes.csv`, `protection/results/policy_scope.csv`
- **Code**  `protection/global_protection.py`, `protection/verify_protection.py`, `paper/protection_table.py`, `scripts/tables.py`
- **Replay or check**  `python3 -B protection/global_protection.py rebuild --pinned "$PINNED" --prior-artifact "$P0" --output "$W/protection"`
- **Render or map**  `python3 -B scripts/tables.py`
- **Expected**  `tables/table7.tex` — 98 intervention rows and 14 policy cells.
- **Verification**  Check printed cells with python3 -B scripts/tables.py. Check every policy in bash offline.sh archives.

<a id="t8"></a>

## Table 8 · Triangle support and rollback

Full and restricted banks share the truss computation. Use [costs](experiments/truss/costs.csv), [inventory](experiments/truss/inventory.csv) and [paired ratios](experiments/truss/contrasts.csv). The faster measured rollback baseline defines gain. Only GrQc has both full-bank pointwise controls.

<a id="t9"></a>

## Table 9 · Safe and unsafe sharing

§9.2 · Intel Xeon Platinum 8573C · Linux, C++20, Python, authenticated inputs. Use the ablation cohort for grouped and ungrouped costs.

- **Evidence**  `recursive/results/ablation.jsonl`, `recursive/results/ablation-errors.jsonl`, `recursive/results/ablation-summary.csv`, `recursive/results/density-summary.csv`, `recursive/results/pokec-graph.json`, `recursive/scripts/sources.json`
- **Code**  `recursive/src/ablate.cpp`, `recursive/scripts/ablation.py`, `recursive/scripts/analyze.py`, `scripts/tables.py`
- **Replay or check**  `python3 -B scripts/benchmark.py recursive "$W/recursive"`
- **Render or map**  `python3 -B scripts/tables.py`
- **Expected**  `tables/table9.tex` — Four directed networks with nested and control views.
- **Verification**  Check printed cells with python3 -B scripts/tables.py. Check signatures and sparse control outputs. Never substitute a timeout for a runtime.

<a id="fs1"></a>

## Figure S1 · Controlled layout sweep

§5 · AMD EPYC 9V74 · Linux, C++20, Python, authenticated inputs and rendering stack. Instrumented counts are separate from timing builds.

- **Evidence**  `$P0/stress/results/summary.csv`, `$P0/stress/results/csr_visits.csv`
- **Code**  `$P0/stress/run_stress.py`, `$P0/stress/count_csr.py`, `$P0/stress/verify_stress.py`, `plots/collect.py`, `plots/draw.py`
- **Replay or check**  `(cd "$P0/stress" && python3 run_stress.py --output "$W/stress" --scratch "$W/sbuild" --lock "$W/lock" && python3 count_csr.py --results "$W/stress" --scratch "$W/count" --lock "$W/lock" && python3 verify_stress.py --results "$W/stress" --write-derived)`
- **Render or map**  `python3 -B scripts/render.py "$W/render" "$TPL"`
- **Expected**  `figures/03_layout.pdf` — Layout curves and CSR visits.
- **Verification**  Join on case and layout, compare the generated data and technical notes.

<a id="fs2"></a>

## Figure S2 · Capacity phases

§6 · AMD EPYC 9V74 · Linux, C++20, Python, authenticated inputs and rendering stack. Per-process decomposition. Export runs are separate.

- **Evidence**  `$P0/scale/raw/capacity_phases.csv`, `$P0/scale/raw/capacity_claims.csv`, `$P0/scale/raw/livejournal.k8.timing1.csv`, `$P0/scale/raw/livejournal.k8.timing2.csv`, `$P0/scale/raw/livejournal.k8.timing3.csv`, `$P0/scale/raw/orkut.k8.timing1.csv`, `$P0/scale/raw/orkut.k8.timing2.csv`, `$P0/scale/raw/orkut.k8.timing3.csv`
- **Code**  `$P0/scale/README.md`, `$P0/scale/capacity.py`, `$P0/scale/verify_scale.py`, `plots/collect.py`, `plots/draw.py`
- **Replay or check**  `(cd "$P0" && python3 scale/verify_scale.py --pinned "$PINNED")`
- **Render or map**  `python3 -B scripts/render.py "$W/render" "$TPL"`
- **Expected**  `figures/04_capacity.pdf` — Four stages on two large graphs.
- **Verification**  Compare three trials per graph with Table 4 and the recorded phase file.

<a id="fs3"></a>

## Figure S3 · Threshold detail

§6 · AMD EPYC 9V74 · Linux, C++20, Python, authenticated inputs and rendering stack. Same campaign as Figure 5.

- **Evidence**  `spectrum/raw/spectrum.csv`
- **Code**  `spectrum/run_spectrum.py`, `spectrum/verify_spectrum.py`, `plots/collect.py`, `plots/draw.py`
- **Replay or check**  `python3 -B scripts/benchmark.py spectrum "$W/spectrum" --graphs "$G"`
- **Render or map**  `python3 -B scripts/render.py "$W/render" "$TPL"`
- **Expected**  `figures/05_thresholds.pdf` — Threshold panels for the technical notes.
- **Verification**  Run bash offline.sh archives, then compare the serialized series.

<a id="ts1"></a>

## Table S1 · Bank projections

§7.2 · AMD EPYC 9V74 · Linux, C++20, Python, authenticated inputs. Resident projections and fresh requests remain separate.

- **Evidence**  `mixed/results/bank_projection.csv`
- **Code**  `paper/bank_table.py`, `mixed/run_sessions.py`, `mixed/summarize.py`, `scripts/tables.py`
- **Replay or check**  `python3 -B scripts/benchmark.py sessions "$W/sessions" --graphs "$G"`
- **Render or map**  `python3 -B scripts/tables.py`
- **Expected**  `docs/tex/bank_sweep.tex` — Bank table for the technical notes.
- **Verification**  Check printed cells with python3 -B scripts/tables.py. Compare every formatted cell in docs/tex/bank_sweep.tex.

<a id="ts2"></a>

## Table S2 · Ordered partial replay

§4.2 · Intel Xeon Platinum 8573C · Linux, C++20, Python, authenticated inputs and rendering stack. Shared preparation and ordered replay. Take the total on each paired run before summarizing.

- **Evidence**  `sampling/results/raw/V.jsonl`, `sampling/results/processed/phase-medians.csv`, `sampling/results/processed/V.csv`
- **Code**  `sampling/scripts/process.py`, `sampling/src/significance.cpp`, `sampling/scripts/table.py`
- **Replay or check**  `python3 -B scripts/benchmark.py ordered "$W/ordered" --graphs "$G"`
- **Render or map**  `python3 -B scripts/render.py "$W/render" "$TPL"`
- **Expected**  `sampling/table-s2.tex` — Ten rows.
- **Verification**  Regenerate the fragment from the ordered campaign and compare the entire TeX file.

<a id="controls"></a>

## Amazon controls · Technical and Reproducibility Notes, page 1

Three independent rewiring runs hold the degree vector of the Amazon 5-core fixed. Each run accepts 416,768 edge swaps. The timing control uses one bank of 8,192 edges selected with seed 71. On one AMD EPYC 9V74 logical CPU, each method has one warm-up and five timed processes. The post-construction ratio is 543.14×. The cold ratio is 88.72×. The two modes are pairwise peeling with cached silent closures and the overlap join. Figure 4 uses a separate Amazon workload.

Run the offline check with Python 3.12 and the standard library.

```bash
python3 -B scripts/verify_controls.py
```

- The [verifier](scripts/verify_controls.py) reads the [cross-platform records](history/CorePair_Pokec_CrossPlatform_Data.zip), then `CorePair_Pokec_CrossPlatform_Data/baseline/CorePair_Pokec_Tier2_Data.zip` and `CorePair_Pokec_Tier2_Data/baseline/CorePair_SecondOrder_Resilience_Data.zip` from memory.
- Under `CorePair_SecondOrder_Resilience/raw/`, read `degree_preserving/raw/amazon_{0,1847,2909,5437}_native.json`, `openmp/manifest.json` and `openmp/runs.csv`. Select the Amazon `silent` and `overlap` single-thread runs with bank size 8,192. Exclude the warm-up identified by a negative repetition number. The verifier checks the reported 114,998 counters per run and takes ratios before rounding.
- The [census archive](history/CorePair_PVLDB_Artifact.zip) contains `CorePair_PVLDB_Artifact/legacy/results/degree_swaps.csv` and `rollback_controls.csv` in the same directory. [Notes source](docs/tex/technical_notes.tex) gives the rounded values.
- The same command checks the separate aggregate counts in §7.2. It matches the three plan receipts in `mixed/results/*_ledgers.csv` once per input, excludes point queries, and compares each Boolean slice with the corresponding resident unit-weight result.

<a id="ts25"></a>

## Table S25 · Local grouping in the active join

§3.1 and §5 · AMD EPYC 9V74. The [108 matched triples](local_join/results/paired.csv) cover six cycle banks and three real graphs. Each timing excludes singleton profiling. The [counts](local_join/results/counts.csv) record how many union tests each loop performs.

Run `python3 -B local_join/summarize.py` to reproduce [the rows](docs/tex/localrows.tex). See the [experiment instructions](local_join/README.md) for the independent checks and full-bank runs.

## Additional panels and proofs

| Exhibit | Local evidence |
| --- | --- |
| Algorithm 2 | [Plan A](experiments/gate/PLAN_A.md) and [all 1,512 checks](experiments/gate/logs/plan.json) |
| Figure 3d | [Controlled propagation](experiments/cut/summary.csv), bounded and symbolic AstroPh rows |
| Table 5b | [File sizes](directory/results/capacity.csv) and [wall times](directory/results/summary.csv) |
| Table 5c | [GS and Plan C](experiments/gs/results/summary.json) with reset charged per request |
| Tables S3–S4 | [Context proof](experiments/equiv/PROOF.md) and [nested cases](experiments/equiv/nested.csv) |
| Tables S5–S9 | [Propagation](experiments/cut/summary.csv) and [truss](experiments/truss/MEASUREMENTS.md) |
| Tables S10–S14 | [Direct writer and service clocks](directory/README.md) |
| Tables S15–S18 | [Independent maintenance](experiments/gs/results/summary.json) |
| Tables S19–S24 | [Adaptive rule](experiments/gate/early_regret.csv), [clock pairing](experiments/provenance/results/pairs.csv), [object lifetimes](directory/results/lifetime.csv), [parallel loops](experiments/parallel/summary.csv) |

Run **bash offline.sh measurements** to check the records and regenerate the additional measurement tables. The main display numbers and current page locations are in [the publication map](checks/publication.json).
