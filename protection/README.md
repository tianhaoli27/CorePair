# Global protection outcomes

`results/policy_outcomes.csv` contains the exact all-target and hidden-target rescue counts for the same 98 whole-network public interventions on seven graph–threshold instances. Each of seven pre-failure selectors (`a`, `degree_high`, `degree_low`, `screen`, `b`, `hidden_b`, `hidden_prop`) receives ceil(1% n) or ceil(5% n) seats. All denominators and numerators are decimal integers. The `*_pct` fields are deterministic rounded displays at twelve decimal places. An unchanged denominator across interventions preserves the meaning of each objective. For `undominated_among_seven_on_all_and_hidden=1`, no competing policy in that graph–budget cell weakly improves both raw rescue counts and strictly improves one.

## Counters and population

Let H be the original k-core and D its complete bank of m distinct eligible edges. The original all-target objective sums N over V(H), counting `(original target vertex, distinct unordered pair from D)` exactly once. The original hidden objective sums h over the same V(H), where h=N for a=0 and zero otherwise. For each policy the original and protected counters use exactly the same D. An edge is identified by its original endpoint pair. Every original protected vertex has k+2 unbreakable links to a clique of k+3 auxiliary vertices. Every clique vertex has k+2 protected clique neighbors independent of the original graph and therefore survives every eligible failure. Each pin also survives every failure. No auxiliary vertex contributes an exit, and no unselected original vertex has a new incident edge. Thus the augmented solver's `total=base+extra` is exactly the post-intervention sum over original targets. The `global_all_edges_total` column in the old solver stdout uses a different possible bank and does not enter these calculations. The original seed solver re-exported each control ledger and checked every original target for monotonicity in its protected runs.

For any selected set S, all-target rescues on pins equal sum of original N over S. All-target rescues at other vertices equal the reduction in the solver total minus that sum. We read the independently observed change on each original hidden vertex in the compact physical-replay delta export and match it to the original full ledger. The post-solve hidden census can include targets that were formerly first-order vulnerable. It is not used in place of the matched original population.

## Which rescued exits required propagation?

Here “immediate” means the vertex is below k directly after the two failed edges are deleted from the initial H, before any peeling wave. Every other original exit requires a neighbor to leave first. The number of immediate incidences for any original target of initial degree d is

```
C(m,2) - C(m-d,2)    if d=k      (at least one failure is incident)
C(d,2)                if d=k+1    (both failures are incident)
0                     otherwise.
```

This formula applies to the complete core-edge bank. Summing over all target vertices, or only those with a=0, gives the two appropriate immediate denominators. On single-immune vertices, d=k is impossible for a nonempty complete incident bank, recovering the original hidden direct-loss identity. An unpinned original target keeps the same initial degree and eligible incident edges after intervention, so an originally immediate exit at any such target still occurs. Therefore **every bystander rescue was a propagated baseline exit**. Every original immediate exit on a pin is saved. Subtracting the original immediate incidences on pins from total saves gives all originally propagated rescues for that objective. Results include all-target and hidden-target partitions both on and off pins; a hidden bystander is a vertex target class, not necessarily a source or a first-wave initiator.

`atlas_round_check.py` independently enumerates every core-edge pair and every possible single pin for each graph–threshold in the frozen Graph Atlas. It explicitly tracks the original first peeling wave and the complete protected survivor set, and checks the immediate formula at every vertex. It additionally compares the support clique to literal pinning on every graph through five vertices. `results/atlas_round_checks.csv.gz` publishes every graph–threshold count, including empty cores. `results/atlas_round_checks.json` supplies the source digest and totals.

## Verification and raw inputs

From the containing artifact directory, run:

```sh
python protection/global_protection.py verify
python protection/verify_protection.py
```

Both commands use the Python standard library. For independent reconstruction from the full frozen ledgers and previous primary counterfactual receipts, use the paths to the prior unpacked PVLDB artifact (containing `anchors/results/` and `utility/results/`) and the original data archive:

```sh
python protection/global_protection.py rebuild --frozen /path/to/CorePair_Pokec_CrossPlatform_Data.zip --prior-artifact /path/to/previous_artifact --output /tmp/corepair_protection_replay
python protection/atlas_round_check.py /path/to/CorePair_Pokec_CrossPlatform_Data.zip /tmp/corepair_protection_replay
```

`results/raw/solver_counters.csv` projects the seven control and 98 protected stdout rows and records their source paths and SHA-256 digests. `raw/hidden_deltas.csv` identifies each prior compressed positive-change export, its digest, the selected IDs digest, and endpoint/bystander sums obtained by reading it. `raw/frozen_degree_totals.csv` groups every original ledger row by degree and `raw/selected_degree_totals.csv.gz` provides the same group sums for each chosen policy set. Every selected row has its integer vertex ID matched to the original table, and sorted little-endian uint32 IDs must reproduce its primary selection digest. `raw/cases.csv` maps each input to the original table and its frozen SHA-256. The global study reuses existing measured runs and introduces no new large-graph timing sample.
