# CorePair

**CorePair: Factorizing Pair Supports for Second-Order Deletion Queries**

Tianhao Li, Menglu Sun, Qiutong Lyu, Bo Wu, Farhan Ullah and Yue Zhao

[Technical notes (PDF)](docs/technical_notes.pdf) · [Reproduction guide](REPRODUCIBILITY.md) · [Figures and tables](EXHIBITS.md) · [Experiments](experiments/README.md)

When two edges are deleted from a graph, which vertices or edges disappear only because the deletions occur together? CorePair uses the effects of each single deletion to identify pairs that need joint evaluation. The same index supports weighted counts, queries over a subset of edges and explanations for individual pairs.

## A small example

Run this command from the repository root with Python 3. It reads the [DBLP truss results](experiments/truss/inventory.csv) without downloading the graph or compiling the solver.

```bash
python3 - <<'PY'
import csv
from math import comb

with open("experiments/truss/inventory.csv") as f:
    row = next(r for r in csv.DictReader(f)
               if r["graph"] == "dblp" and r["k"] == "5" and r["bank"] == "2048")
print(f"{comb(int(row['bank']), 2):,} edge pairs, {row['Q']} interacting pairs")
PY
```

Expected output is `2,096,128 edge pairs, 7 interacting pairs`. For each of those seven pairs, deleting both edges removes at least one edge from the 5-truss that would survive either deletion alone. [Table 8](EXHIBITS.md#t8) compares the work needed to find these pairs with the cost of [rolling back each trial](experiments/truss/contrasts.csv).

## Reproduce the experiments

Use Linux on x86-64 with Python 3.12, GCC with C++20 support, OpenSSL 3 and zlib development headers. Follow the [environment setup](REPRODUCIBILITY.md#environment) to install the remaining dependencies. Run the checks below from the repository root. They use local inputs and write temporary files outside the checkout.

```bash
sha256sum --strict --quiet -c SHA256SUMS
bash offline.sh integrity
bash offline.sh measurements
bash offline.sh correctness
bash offline.sh examples
bash offline.sh archives
```

| Command | What it checks |
| --- | --- |
| `integrity` | File digests, input snapshots, [table values](checks/table-source-checks.tsv) and [links between claims and records](checks/ledger-links.csv) |
| `measurements` | Tables regenerated from recorded runs, including the [directory timings](directory/results/paired.csv) |
| `correctness` | Newly compiled solvers against [independent checks](validation/METHODS.md) for small graphs and [recursive views](recursive/README.md) |
| `examples` | Block propagation, substitution, both directory writers and weighted queries over 1,512 ledgers |
| `archives` | Census counts, rankings, protection choices and capacity estimates from the [recorded measurements](history/README.md) |

`bash offline.sh all` runs only `integrity` and `correctness`. To measure performance on your machine, follow the [benchmark instructions](REPRODUCIBILITY.md#performance). The [timing protocol](REPRODUCIBILITY.md#measurement-setup) defines which operations each measurement includes.

The [local grouping experiments](local_join/README.md) cover Table 3(b) and Table S25. Run `python3 -B local_join/summarize.py` to regenerate the rows or `bash local_join/verify.sh` to run the independent checks.

The [temporal what-if study](experiments/temporal/README.md) includes the 104 settings, 1,248 exact checkpoints, 18 paired optimizer settings, raw per-case logs, and a replay command.

## Check the documents

Run `python3 -B scripts/verify_publication.py` to check the technical notes and the [reference page index](checks/publication.json). The article PDF and LaTeX archive are distributed separately and are not pinned by file digests. Optionally run `python3 -B scripts/verify_publication.py ARTICLE.pdf --sources SOURCE.zip` to compare their references with the recorded index and their citation groups with each other. The page index describes the reference layout, not every manuscript revision. The [rendering instructions](REPRODUCIBILITY.md#rendering) explain how to rebuild the notes from the [TeX sources](docs/tex/technical_notes.tex), tables and figures.

## Find a result

| Question | Main text | Additional measurements |
| --- | --- | --- |
| Which pairs require joint evaluation? | [Fig. 1](EXHIBITS.md#f1), [Fig. 2](EXHIBITS.md#f2), [Table 1](EXHIBITS.md#t1) | [Six-vertex check](checks/figure1.py) |
| How does screening affect the ranking? | [Fig. 4](EXHIBITS.md#f4) | [Table S2](EXHIBITS.md#ts2) |
| What changes when the representation is held fixed? | [Fig. 3](EXHIBITS.md#f3), [Table 2](EXHIBITS.md#t2), [Table 3](EXHIBITS.md#t3) | [Fig. S1](EXHIBITS.md#fs1), [Amazon controls](EXHIBITS.md#controls) |
| When does grouping reduce join work? | §3.1 and §5 | [Table S25](EXHIBITS.md#ts25) and [paired measurements](local_join/results/paired.csv) |
| What determines capacity across thresholds? | [Fig. 5](EXHIBITS.md#f5), [Table 4](EXHIBITS.md#t4) | [Fig. S2](EXHIBITS.md#fs2), [Fig. S3](EXHIBITS.md#fs3) |
| When does a persistent index pay for itself? | [Fig. 6](EXHIBITS.md#f6), [Table 5](EXHIBITS.md#t5), [Table 6](EXHIBITS.md#t6) | [Table S1](EXHIBITS.md#ts1), [directory](directory/README.md) and [6,144 pairs](experiments/gs/results/summary.json) |
| How do protection choices affect other vertices? | [Table 7](EXHIBITS.md#t7) | [Policy check](protection/README.md), [temporal study](experiments/temporal/README.md), [supplemental plot](EXHIBITS.md#supp-protection) |
| How much work does the truss boundary remove? | [Table 8](EXHIBITS.md#t8) | [Triangle losses](experiments/truss/inventory.csv) and [rollback counts](experiments/truss/costs.csv) |
| When is sharing safe in a recursive view? | [Fig. 7](EXHIBITS.md#f7), [Fig. 8](EXHIBITS.md#f8), [Table 9](EXHIBITS.md#t9) | [Counterexamples](validation/counterexamples/fixtures.json) |

The [exhibit index](checks/exhibits.csv) lists commands and expected files for each figure and table. Match the `id` column in the [claim ledger](checks/claim-evidence.csv) to the same column in the [file index](checks/ledger-links.csv) to locate the supporting records. See the [source map](checks/README.md) for shared inputs and the [record index](provenance/record-identities.tsv) for file digests.

## Reuse

Cite the paper and the exact checkout you used. The [MIT license](LICENSE) covers CorePair code. [Third-party notices](THIRD_PARTY.md) identify separate data, font, template and comparator terms. The [citation file](CITATION.cff) gives the author order.
