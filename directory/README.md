# Compact directory and object lifetimes

Run **bash directory/verify.sh** from the project root to validate digests, all point traces and regenerated CSV and JSON files. This offline path needs Bash, Python 3.11 or later and GNU coreutils.

The [Plan B sink](idx/sink.hpp) emits marked edge records and the histogram directly. The [generator](idx/derive.py) specializes both exporter entry points using local pinned sources. The [full-bank verifier](idx/full.hpp) checks both orderings of every interacting pair. Silent edges may join two stars and leave the default histogram only once. Each record uses 32-bit fields, with fewer than 2^31 edge IDs. Endpoint queries require the graph.

| File | Scope |
| --- | --- |
| [Capacity](results/capacity.csv) | Complete file bytes, default pairs, canonical stream and output digests |
| [Writers](results/stages.csv) | Input, core, selection, profile, query, finalization, process |
| [Readers](results/sessions.csv) | Four service processes for each of four builds per layout |
| [Cumulative times](results/chains.csv) | Wall includes one build and whole readers, cost uses selected stages |
| [Pairing](results/paired.csv) | Same-round differences and ratios, separate median ratios |
| [Release](results/release.csv) and [lifetime](results/lifetime.csv) | Original truss clocks and separate scope probes |

The two layouts are standard with fused projection and direct with support projection. Files matching logs/times-*.u32.gz hold four blocks of 4,096 little-endian nanosecond values, with certified requests first. The brief labels diag and heap distinguish lightweight scope clocks from heap instrumentation. The latter is separate from process comparisons.

For fresh measurements run **bash directory/rerun.sh** from an independent checkout. It creates a new replica directory. The supplied runner checks access to CPU 0 on a Xeon Platinum 8573C. It uses Linux procfs, memfd, C++20, OpenSSL, zlib, curl, taskset and the [SNAP input list](common/sources.json). Performance runs require network access for the datasets.
