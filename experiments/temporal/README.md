# Temporal what-if queries (§8)
The study constructs a training core and a held-out deletion-pair workload from daily SocioPatterns school and workplace contacts and weekly CollegeMsg messages. The bank contains up to 512 least frequent training edges. Pairs with both edges absent in the next window form the held-out workload; loss incidence is evaluated by the recursive core query. `sources.json` pins input fingerprints, source pages, and data terms; raw traces and derived input graphs are not redistributed.

## Recorded evidence
- `reference_results/case_metadata/`: the five ordered configuration lists, including 12 high-school and 3 primary-school fixed-threshold settings, their adaptive counterparts, 11 fixed and 23 adaptive workplace settings, and 40 CollegeMsg settings. Adaptive thresholds round up 50%, 75%, and 90% of training degeneracy (minimum two), deduplicate, and retain eligible cases.
- `contacts/states.csv` and `college/states.csv` under `reference_results/`: 104 settings × 6 policies × 2 budgets = 1,248 independently verified checkpoints. Alpha −1 is singleton greedy; 0, 25, 50, 75 and 100 assign the normalized weight of hidden rescue. Guard chooses the highest training hidden rescue among policies meeting the singleton training all-rescue count, with ties resolved by all rescue then alpha.
- `contacts/all_summary.csv`: weighted rates divide rescued exit–pair incidences by corresponding baseline incidence totals. The schools are pooled at the incidence level.
- `contacts/optimizer/optimizer.csv`: first and last three recorded settings in each of the fixed school, fixed office and CollegeMsg cohorts (18), two budgets, three alternating repetitions and two implementations. The median selection-loop time is paired per setting and budget, giving 36 speedup ratios.
- `per_case_logs.zip`: all 424 recorded individual state, benchmark and optimizer logs; a member checksum manifest verifies every file. CSV line endings use LF. Timing fields retain the recorded values.

Run the offline evidence check from the repository root:
```bash
python3 experiments/temporal/verify_recorded.py
(cd experiments/temporal && sha256sum --strict --quiet -c MANIFEST.sha256)
```

## Replay
Requires C++20, Python 3 and pandas. From the repository root run:
```bash
bash experiments/temporal/run_all.sh
```
Set `DATA_DIR` to a directory with the four source files to reuse them; otherwise missing originals are retrieved and fingerprinted. Set `OUTPUT_DIR` to a separate writable directory for the replay. The program compiles using the repository's recursive engine headers. All non-timing state, guard, benchmark, optimizer and configuration fields are compared to the recorded values. Wall-clock times are machine-dependent.
