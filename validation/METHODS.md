# Independent checks and controlled runs

Run `bash offline.sh correctness` at the repository root. The reference JSON files are outputs, never solver inputs. Local fixtures describe the graphs. The finite-system generator fixes seed 7117. The cut-set solver shares the generated systems and consumes the exhaustive answers solely for comparison.

## Degree and single exits do not determine the ranking

The [switch fixture](counterexamples/fixtures.json) has two 2-cores with six vertices. In edge ID order the first has 01, 02, 03, 12, 14, 34, 35, 45. Replace IDs 0 and 5 with 04 and 13. The degree vector stays (3,3,2,3,3,2). IDs 1 and 3 remove vertex 2. IDs 6 and 7 remove vertex 5. All other single deletions are silent. Recomputing the 28 pairs in each graph gives exposure 8 for each of the four immune vertices in the first graph and 5 in the second.

Take 25 disjoint copies of each graph and exchange their places in a second instance, preserving local edge IDs. A pair crossing components cannot induce excess loss. The two top hundreds over immune vertices are disjoint, with a strict boundary at position 100. A procedure observing only the identical degree and singleton summaries has the same output distribution in both instances. Its expected hits sum to at most 100, so one instance has expected recall at most one half. This argument requires hiding silent edge endpoints. The fixture checker recomputes each component and also tests the eight continuation masks in the residual-ID example.

## Fixed points and cut sets

[logic.py](scripts/logic.py) recomputes survival under every deletion subset for 4,128 finite systems. [cuts.py](scripts/cuts.py) represents a failing row by the antichain of its smallest triggers of size at most two. Each unavailable input or failed recursive premise disables its witness. An obligation with m IDs and threshold t fails after m − t + 1 distinct witness losses. The dynamic program processes one ID at a time and takes set unions of triggers. Deleting supersets and sets larger than two is sound because subsequent unions never remove a fact. Iteration from no failed rows computes the failure complement of greatest-fixed-point survival. The independent comparison covers 197,988 row states. The two-path family exercises all cross-path choices.

[truss.cpp](src/truss.cpp) treats each present edge as a row with a separate presence test and a threshold of k − 2 incident triangles. Each triangle reads the other two edges as recursive premises. A pair hitting the same triangle twice disables one ID. Every eligible edge deletion removes its own row, leaving no silent input. The Atlas test uses k from 3 through 7, three banks and four weightings. The result includes 75,180 aggregate comparisons and 98,621 ordered explanations across 1,253 graphs. The [K4 check](scripts/certificates.py) contrasts adjacent and opposite deletions.

## Holding one decision fixed

[decouple.cpp](src/decouple.cpp) varies the permitted structural rules, representation and executor. The seven bank instances have two representations, two executors and six rule settings. A group key includes graph, threshold, bank, rule, representation and executor. Five blocks yield 840 scored rows in [D](results/raw/D.jsonl) and [D2](results/raw/D2.jsonl). Seven extra references authenticate answers. [dec_stats.py](scripts/dec_stats.py) checks digests before it computes paired contrasts. Keep scheduled branches, executed operations, represented pairs and returned rows distinct. The 1.10 spread threshold describes proximity on each clock. The native GS comparison has a separate driver and separate receipts.

[decouple_atlas.cpp](src/decouple_atlas.cpp) checks 1,837,824 counters against literal deletions. Recalculate the archive with `bash offline.sh integrity` and run the [fresh controls](../EXHIBITS.md#f4) for new timings. The two files ending in `.overlap.jsonl` record excluded trials. Their observations must stay outside reported estimates. The earlier replay series is retained to compare answers only. The [ordered driver](../sampling/README.md) supplies the timing evidence for Figure 3 and Table S2.
