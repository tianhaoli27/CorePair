# Persistent factors and point explanations

The factor builder writes thirteen v1 arrays and a two-line identity sidecar. Sorted point explanations, the singleton-cache ablation and sparse rollback use identical input pairs. See [the appendix](../APPENDIX_REPRODUCIBILITY.md) for the build, measurement and integrity commands.

The resident singleton-cache route reads only edge tokens, singleton exits and the CSR. For two silent edges it tests their endpoints and peels a shared degree-$(k+1)$ center. For an active edge it unions cached singleton losses, epoch-marks those vertices, applies the two failed edge losses once, then propagates only deficits across surviving boundaries. The output merges the extra exits with the union and maps to sorted canonical vertex IDs. The input dictionary maps them to source labels.

The complete observations are in `results/*.points.csv.gz`. In the order column D denotes decode, S the singleton cache and R sparse rollback. `results/point_summary.csv` contains medians, upper percentiles and speedup ratios for the 49 cells. `results/reader_raw.csv` records three opens per graph and `results/build_raw.csv` records all 21 builds. `results/small_points.csv` compares all eligible pairs with independent synchronous peeling on 354 graph–threshold cells. The graph fixtures include empty exits, shared centers and pairs in one active group.
