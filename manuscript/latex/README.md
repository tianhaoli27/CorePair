# CorePair

CorePair: Factorized Query Processing for Exact Second-Order Graph Core Resilience  
Tianhao Li, Menglu Sun, Farhan Ullah, and Yue Zhao

## Build

From the extracted directory, run

    sh build.sh

The PDF is written to `build/CorePair_PVLDB.pdf`. The LaTeX and BibTeX logs are in the same directory. The build uses pdfLaTeX and BibTeX from TeX Live 2026. It requires the usual ACM class dependencies, the Libertine, Inconsolata and newtx fonts, and the bookmark, pbalance, algorithms and algorithmicx packages. The script uses a fixed source date. Each build regenerates its auxiliary file and bibliography before resolving references and balancing the final page.

`main.tex` is the entry point. The PVLDB style, ACM class, bibliography style, bibliography database and eight vector figures are included. All figures are ready for inclusion by pdfLaTeX.

## Experimental exhibits

The [reproducibility guide](../../REPRODUCIBILITY.md#paper-exhibits) maps the manuscript exhibits to the code, archived measurements and verification procedures in this package. Point results and vertex ledgers use canonical vertex IDs. Indexing the input dictionary `graph.ids.u32` by a canonical ID gives the source label.

| Subject | Exhibits |
| --- | --- |
| Architecture and peeling example | Figures 1–2, Table 1 |
| Paired layout timings | Figure 3 |
| Controlled layouts, capacity phases, core thresholds | Figures 4–6, Table 4 |
| Query sessions and protection rankings | Figures 7–8 |
| Full-bank census and guarded residual kernels | Tables 2–3 |
| Point queries, mixed sessions and bank slices | Tables 5–7 |
| Protection outcomes | Table 8 |

The [historical evidence directory](../../history/README.md) contains the census, stress, capacity and cross-platform records used by the guide.

The original manuscript sources are distributed under the included MIT license. The publication notice and upstream template files retain their respective terms.
