# Independent checks for CorePair

The four fixtures in `fixtures.json` exercise the boundary cases in the C++ exporter, point decoder, three residual-corona plans and both weighted aggregation plans. The reference enumerates feasible vertex subsets after every eligible failure. All arithmetic in the reference uses Python integers. The receipt records every expected weighted vertex row and the actual half-bank edge IDs. It contains no timing observations.

| Path | Independent check |
| --- | --- |
| Point lookup | All 34 raw unordered pairs agree on the complete sorted list of canonical vertex IDs. Four same-edge requests and four out-of-range requests are rejected. Four partial binary export attempts are rejected by the full-bank materializer. |
| Residual coronas | The complete, common-boundary and length-filtered implementations agree on all 96 vertex rows across full and half banks. In the four-vertex diamond, one residual corona mixes an originally silent edge and an originally active group with different excess lists. |
| Weighted reuse | Six profiles per graph cover unit weights, scaled inverse-degree weights, seeded skew, an empty bank, a half bank and half-bank skew. Independent reconstruction and direct weighted solving agree with the subset oracle on 192 vertex rows. |
| IDs and group membership | A four-cycle has gaps in the canonical vertex IDs retained by its core and a silent center at both ends of each edge. A triangle exposes two distinct failures in the same active group. Two triangles sharing a vertex expose a positive active–active correction. |

From the repository root, `sh scripts/check_quick.sh` builds and runs these fixtures. The following command repeats just the four-fixture checker after a default quick run and compares its receipt with `review/fixtures.json`. The C++ enumerator used by the test is compiled from `review/enumerate_point.cpp` and the same `factors/index.hpp` as the point benchmark.

```sh
native="$(pwd)/.work/quick/bin"
python3 -B review/fixture_checks.py --factor-include factors \
  --exporter "$native/build_factors" --residual "$native/residual_corona" \
  --residual-guarded "$native/residual_guarded" --weighted "$native/weighted" \
  --out .work/checked_fixtures.json
cmp .work/checked_fixtures.json review/fixtures.json
```

## Release checks

The root verifier checks the binary/source and input fingerprints, all 150,528 measured three-way comparisons, array identities, original integer oracles and independent membership data. It recompiles the native fixture engines and checks the complete 129-bit cycle. The two historical input archives and the remaining evidence families are authenticated separately.

The build fingerprints are in provenance/build.json. See provenance/sample_comparisons.json for the historical sample and array comparisons, and provenance/integrated_verification.json for the numerical checks.
