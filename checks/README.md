# Reading the evidence

The [publication index](publication.json) maps figures and tables to pages. The [measurements](current.csv) and [abstract evidence](abstract-evidence.tsv) identify the runs behind the reported values. The detailed claim ledger and its links keep original comparison IDs and locators so the clock verifier can reproduce each reference run. Measurement page fields are historical locators; citation pages and numbers follow the reference article. Page 13 of the technical notes describes the full-signature and ablation timings as separate controls.

## Numerical claims in the abstract

| Claim | Reported value | Evidence |
| --- | --- | --- |
| Orkut 8-core candidate pairs | 6.74 quadrillion | CP1016, choose two of 116,065,583 edges |
| Orkut interacting pairs | 1.48 million | CP0127, Table 4, 1,479,233 pairs |
| AstroPh 50-core silent stars and interacting pairs | 44 stars covering 56,100 pairs | [Figure 3d](current.csv), AstroPh 50 symbolic S and L keys, [cut measurements](../experiments/cut/summary.csv) |
| Pokec 8-core index sizes | 242.27 and 22.54 MiB | Table 5b, [standard and direct file sizes](../directory/results/capacity.csv) |
| Orkut complete pass | 12.55 seconds | CP1021, Table 4, 12.547 seconds |

## Evidence resolution

[Publication index](publication.json) records the technical notes digest and the reference locations of displays and numbered results. The separately distributed article and LaTeX archive have no fixed file digests in this repository. To compare an article file against the reference layout and bibliography, run `python3 -B scripts/verify_publication.py ARTICLE.pdf`. Running the command without a filename checks the local technical notes, citation list and exhibit locations. Pass `--sources SOURCE.zip` to check the archive and bibliography; when both files are supplied their citation groups must agree. Citation frequencies are allowed to change. The citation index preserves the reference BibTeX spelling and markup.

Use the 1,022 [claim IDs](claim-evidence.csv) to join [local file references](ledger-links.csv) on `id`. Multiple direct paths are separated by a vertical bar. The [exhibit map](exhibits.csv) identifies members within the two historical ZIPs. In compact source descriptions, `core/` denotes the repository root, `history/legacy/` denotes the legacy section in the census archive, and `exhibits/pairs.csv` denotes [pairs.csv](pairs.csv).

- [Source digests](source-code.sha256) identify the included typesetting fragments. The integrity check authenticates the included diagrams and typesetting fragments. [Citation entries](citations.tsv) record 48 references, with BibTeX fields and stable claim IDs.
- [Table cells](table-cells.tsv) and [independent calculations](table-source-checks.tsv) cover 284 values in Tables 2–7, 9 and S1. Table 1 gives analytical bounds. The [local grouping script](../local_join/summarize.py) checks Table 3(b) and Table S25. Table S2 uses the ordered [sampling calculation](../sampling/scripts/table.py). The two [Amazon controls](../EXHIBITS.md#controls) use their own raw-data check.
- [Measurements](measurements.tsv), [summary measurements](abstract-evidence.tsv) and [platform pairs](pairs.csv) specify row selections, units and cohorts. The 126 measurement selectors preserve the historical input cohorts. Their page references predate the current layout. The summary retains all twelve measurements. Its `in_abstract` column marks the two measurements stated directly in the abstract. The table above maps all numerical claims in the abstract to their sources. Of 137 [input mappings](raw-sources.tsv), 121 are byte matches. The other records use portable command roots or neutral source labels. Their measured values and record order are preserved. Nine logical reference paths use the validation store.
- The [initial control summary](../recursive/results/initial-control.csv) provides 67 historical comparison rows and their upstream digests. The article uses the subsequent complete signed and core-bank receipts. Keep the cohorts distinct.
- The [clock replay](../experiments/provenance/verify.sh) retains the original ledger inputs in its [ledger snapshot](../experiments/provenance/ledger/) and checks that the referenced current claims and links agree. The [record identity map](../provenance/record-identities.tsv) lists the input and distributed digests of data files and process streams. The original build identities accompany the distributed counterparts in [build metadata](../provenance/build.json) and [driver metadata](../provenance/distributed-drivers.json).

## Bank densities in Figure 8

`python3 -B scripts/verify_grid.py` joins the timing records on network, bank size, cohort and repetition. Each comparison discards the warm-up, checks output fingerprints and uses seven measured pairs of runs. The Epinions diamond marks the bracket for a change in the faster median from 3.406% to 3.453% of input arcs. In the confirmation runs the faster median changes more than once. The two validation grids test a distinct criterion. At every sampled point of the final consecutive run, Implicit wins at least six of seven paired comparisons in each cohort. Those points are 5%, 7.5% and 10% for Epinions, and 20% and 25% for Bitcoin OTC.

## Input identities

| Object | Identity |
| --- | --- |
| Core solver commit | `eef457d25917660d54b08fa10d413c0054cac1d6` |
| Core solver tree | `b1d3283a08ee3ef157e28c0677d01429bbbb3d98` |
| Directed experiment source archive, SHA-256 | `9113791d120032b28db9d000caaec5e94c28bd9e2a68471a77ce0d3c8fb16188` |
| Controlled experiment source archive, SHA-256 | `9f29f52076046ea7ab2ef49c3c23c87bf96672da74fa4837e01d447081788242` |

The original protection plot remains as a supplemental exhibit. The article display and citation indices refer to the reference article; the unchanged legacy measurement ledger retains historical record locators. The temporal checkpoint ledger is at [experiments/temporal](../experiments/temporal/README.md).
