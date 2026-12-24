# Additional experiments

The [temporal study (§8)](temporal/README.md) provides the ordered settings, checkpoint results, timing logs and replay instructions. Run `python3 -B experiments/temporal/verify_recorded.py` to verify the recorded results.

The comparisons listed below use a Xeon Platinum 8573C. All measurements below are distributed with input and answer fingerprints. The check command rebuilds summaries in a temporary copy. It takes a project checkout as its input and performs no timed graph campaigns.

From the repository root run the following commands.

~~~bash
bash experiments/verify.sh "$PWD"
bash directory/verify.sh
bash offline.sh measurements
bash offline.sh examples
~~~

## Evidence and implementations

| Question | Source | Recorded comparison |
| --- | --- | --- |
| Do identical signatures permit substitution? | [Proof](equiv/PROOF.md), [verifier](equiv/verify.cpp), [distance](equiv/radius.cpp) | [Nested roles](equiv/nested.csv) and [finite systems](equiv/summary.csv) |
| Can a cut engine share a star? | [Rules](cut/METHOD.md), [stream](cut/engine.cpp), [delayed scan](cut/fast.cpp), [blocks](cut/blocks.cpp) | [48 triplets](cut/summary.csv), [phase clocks](cut/TABLES.md) |
| How many pairs need a joint truss peel? | [Model](truss/METHOD.md), [engine](truss/query.cpp), [compact join](truss/compact.hpp) | [Medians](truss/costs.csv), [ratios](truss/contrasts.csv), [memory](truss/inventory.csv) |
| What does one query cost after opening? | [GS adapter](gs/bench.cpp), [upstream pins](gs/upstream.json) | [Point and bank responses](gs/results/summary.json) |
| When does grouping pay? | [Full](gate/probe_protocol.md), [early](gate/early_protocol.md), [model](gate/cost.hpp) | [Held out](gate/early_regret.csv), [directed Pokec](gate/pokec_cost/comparison.csv) |
| How does Plan A handle overlapping rows? | [Ten steps](gate/PLAN_A.md), [independent implementation](gate/check_plan.py) | [Counts](gate/logs/plan.json) |
| What does a process clock include? | [Replay](provenance/trace.py), [parallel loops](parallel/cpomp.cpp) | [Original clocks](provenance/results/clocks.csv), [thread counts](parallel/summary.csv) |
| Which edges need records? | [Algebra](support/THEORY.md), [converter](support/main.cpp) | [Conversion](support/TABLES.md), [direct export](../directory/README.md) |

The three cut sets use arm 0 for the domain engine P, 1 for raw L and 2 for G in stream and bounded runs or S in symbolic runs. Size 0 means a full bank. The first row checks the full output without timing. [Process fields](checks/processes.csv) and [ordering](checks/windows.csv) retain source record positions. Observations interrupted before completion are listed in [exclusions](common/exclusions.json). Compiler receipts describe the binaries used at measurement time. The three local source identifier changes are documented in [source names](checks/source_names.json).

## Reproduction on new inputs

Use Linux, Python 3.12 with both python and python3 commands, Bash, GCC 14 with C++20 and OpenMP, OpenSSL, zlib, curl, flock and taskset. Choose a machine with access to CPUs 0 through 8, memory-backed files and sufficient memory for the chosen graph. Dataset URLs and input fingerprints are recorded in the project. The external maintainer is fetched and verified by the GS adapter. Its source is governed by upstream terms. No raw SNAP graph is bundled.

Run from the repository root. The new directory must be absent. The small checks do not require the full graph inputs.

~~~bash
project="$PWD"
work=$(mktemp -d)
bash experiments/prepare.sh "$project" "$work/run"
cd "$work/run"
export PYTHONDONTWRITEBYTECODE=1 TMPDIR="$PWD"
bash equiv/run.sh ../base
bash cut/blocks_test.sh
~~~

For timed campaigns, use the new directory and select the relevant module. The controls sharing the input directory should run in sequence.

~~~bash
python3 -B common/small.py
bash cut/reproduce.sh
bash truss/rerun.sh
bash gate/reproduce.sh
bash gate/pokec_cost/reproduce.sh
bash gs/rerun.sh
bash parallel/reproduce.sh
(
  cd support
  bash build.sh
  python3 ../common/guard.py support-check -- flock ../common/bench.lock gen/support atlas > logs/atlas.json
  python3 ../common/guard.py support-small -- python3 -B driver.py amazon dblp
  python3 ../common/data_run.py pokec -- python3 -B driver.py pokec
  python3 -B tables.py
)
~~~

See [the directory instructions](../directory/README.md) for the separate direct writer and truss lifetime runs. All recorded timings reflect the named workload, clock and host.
