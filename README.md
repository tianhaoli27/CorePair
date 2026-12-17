# CorePair

[Technical and Reproducibility Notes (PDF)](docs/technical_notes.pdf) · [All figures and tables](EXHIBITS.md) · [Page index and PDF digests](checks/publication.json) · [Reproduction guide](REPRODUCIBILITY.md) · [Claim ledger](checks/claim-evidence.csv) · [Record index](provenance/record-identities.tsv) · [Input notices](THIRD_PARTY.md)

**CorePair: Factorizing Pair Supports for Second-Order Deletion Queries**

Tianhao Li, Menglu Sun, Qiutong Lyu, Bo Wu, Farhan Ullah and Yue Zhao

CorePair answers exact two-deletion queries on a fixed graph. It inverts the support lost after each single deletion and identifies disjoint pair supports before joint evaluation. The same virtual relation serves weighted counts, restricted edge banks and sorted point explanations. The artifact also tests when singleton outcomes permit sharing in conjunctive recursive views.

## What the support tells us

* **Discover.** On the DBLP 5-truss, seven of 2,096,128 pairs interact. Every positive key is distinct. [Triangle counts](experiments/truss/inventory.csv) and [matched rollback](experiments/truss/contrasts.csv) separate discovery from merging.
* **Factorize.** On AstroPh 50 a cut engine transfers silent stars and reaches 44 keys. [The controlled implementations](experiments/cut/summary.csv) cover 48 triplets.
* **Generalize.** Distinct lost triangle IDs determine deficits even when witnesses overlap. See [Table 8](EXHIBITS.md#t8).
* **Certify.** The two-position condition concerns concrete row obligations per input block. The [verifier](experiments/equiv/verify.cpp) tests agreement under further deletions. For directed Pokec use the [paired executable](experiments/gate/pokec_cost/comparison.csv) for BIT versus no dictionary.
* **Persist.** The compact [writer](directory/idx/sink.hpp) emits effective records directly. Compare [full session times](directory/results/paired.csv) and [resident GS requests](experiments/gs/results/summary.json) separately.

The article has twelve pages of main text and two pages of references. It gives the query, its correctness arguments and the comparisons behind the execution plans. The [technical notes](docs/technical_notes.pdf) collect full measurements, calculation procedures and further derivations, including the complexity of finding a shortest distinguishing context on page 4. The [experiment guide](experiments/README.md) maps the comparisons to their implementations. Use [the publication map](checks/publication.json) for current page numbers and file digests and [the measurement table](checks/current.csv) for the recomputed values.

## Start here

Use little-endian x86-64 Linux, Bash, Python 3.12, GCC with C++20, OpenSSL 3 development headers, coreutils, gzip, unzip and util-linux. Install the [Python dependencies](REPRODUCIBILITY.md#environment) before disconnecting the host. Run from the checkout root. Use a fresh temporary directory outside the checkout for every build.

```bash
sha256sum --strict --quiet -c SHA256SUMS
bash offline.sh integrity
bash offline.sh measurements
bash offline.sh correctness
bash offline.sh examples
bash offline.sh archives
```

| Level | What the command establishes | What to inspect |
| --- | --- | --- |
| 1 · Integrity | `integrity` checks payloads, nested manifests, raw logs, cohorts, table cells and evidence links. | [Input mappings](checks/raw-sources.tsv), [table cells](checks/table-source-checks.tsv) and [rendering](REPRODUCIBILITY.md#rendering) |
| 2 · Correctness | `correctness` builds fresh solvers and runs the independent oracles. `archives` rederives the census, capacity, rankings and recorded checks. | [Finite systems, minimal cuts and truss](validation/METHODS.md), [directed views](recursive/README.md) |
| 3 · Performance | [Fresh campaigns](REPRODUCIBILITY.md#performance) obtain verified graph inputs and launch independent processes in new directories. | [Ordered sampling](sampling/README.md), [controlled comparisons](EXHIBITS.md#f4), [external maintainer](recursive/README.md#external-comparator) |

`bash offline.sh all` combines the two levels, `integrity` and `correctness`. The larger archive and publication checks have separate entry points. Matching hashes confirm that the files agree with the recorded digests. Only a fresh campaign measures performance on the reader's host.

The measurements command reads the process records and regenerates the tables for the technical notes. The examples command rebuilds the block propagator, the substitution verifier and the two directory writers. It also runs the independent weighted Plan A implementation against 1,512 ledgers. Both commands use local inputs.

## Check the documents

The repository includes the technical notes and the sources for the figures and tables. The article PDF and its LaTeX archive are distributed separately. Verification uses SHA-256 and accepts any local filename.

Run `python3 -B scripts/verify_publication.py` to verify the local notes and every exhibit location. Supply the article PDF as the last argument to check its digest too. The [rendering instructions](REPRODUCIBILITY.md#rendering) rebuild the notes from [their TeX sources](docs/tex/technical_notes.tex), the measured tables and the vector figures. The [storage and timing protocol](REPRODUCIBILITY.md#measurement-setup) explains what each clock includes.

## Find a result

| Question | Main text | Additional measurements |
| --- | --- | --- |
| Which pairs require joint evaluation? | [Fig. 1](EXHIBITS.md#f1), [Fig. 2](EXHIBITS.md#f2), [Table 1](EXHIBITS.md#t1) | [Six-vertex check](checks/figure1.py) |
| How does screening affect the ranking? | [Fig. 3](EXHIBITS.md#f3) | [Table S2](EXHIBITS.md#ts2) |
| What changes when the representation is held fixed? | [Fig. 4](EXHIBITS.md#f4), [Table 2](EXHIBITS.md#t2), [Table 3](EXHIBITS.md#t3) | [Fig. S1](EXHIBITS.md#fs1), [Amazon controls](EXHIBITS.md#controls) |
| What determines capacity across thresholds? | [Fig. 5](EXHIBITS.md#f5), [Table 4](EXHIBITS.md#t4) | [Fig. S2](EXHIBITS.md#fs2), [Fig. S3](EXHIBITS.md#fs3) |
| When does a persistent index pay for itself? | [Fig. 6](EXHIBITS.md#f6), [Table 5](EXHIBITS.md#t5), [Table 6](EXHIBITS.md#t6) | [Table S1](EXHIBITS.md#ts1), [directory](directory/README.md) and [6,144 pairs](experiments/gs/results/summary.json) |
| How do protection choices affect other vertices? | [Fig. 7](EXHIBITS.md#f7), [Table 7](EXHIBITS.md#t7) | [Policy check](protection/README.md) |
| How much work does the truss boundary remove? | [Table 8](EXHIBITS.md#t8) | [Triangle losses](experiments/truss/inventory.csv) and [rollback counts](experiments/truss/costs.csv) |
| When is sharing safe in a recursive view? | [Fig. 8](EXHIBITS.md#f8), [Fig. 9](EXHIBITS.md#f9), [Table 9](EXHIBITS.md#t9) | [Counterexamples](validation/counterexamples/fixtures.json) |

The [machine-readable exhibit index](checks/exhibits.csv) records commands, expected files, platforms and clock definitions. Join the ledger to [local paths](checks/ledger-links.csv) on `id`. The [source map](checks/README.md) explains manuscript references, shared files and exclusions.

## Reuse

Cite the paper and the exact checkout you used. The [MIT license](LICENSE) covers CorePair code. [Third-party notices](THIRD_PARTY.md) identify separate data, font, template and comparator terms. The [citation file](CITATION.cff) gives the author order.
