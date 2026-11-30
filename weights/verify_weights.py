#!/usr/bin/env python3
"""Check raw weighted/restricted evidence, and regenerate paper statistics."""
import argparse
import collections
import csv
import gzip
import hashlib
import json
import math
import statistics
from pathlib import Path

from bench_banks import CASES, FRACTIONS
from bench_crossover import GRID
from bench_weighted import WORK

HERE = Path(__file__).parent
FULL_SHA256 = {
    "amazon5":"3d7979e21510b2477e9ec97c870ce8802b7543a179d9a376a1fb5966417607e5",
    "astro10":"34ce3939b2e6a711af9a7e83e71abd488564b98a7992f5215ec4ef3f9b630077",
    "dblp10":"8dbdd4cc8d5f1341a6d7a990fec6892c1455656befc7488991e2b6e747ad8455",
    "youtube8":"b93bcf9901dfd5ee31800518f2deb5a16f8f634cacd1b9402126a77e73e9bf6e",
    "wiki10":"69ed5339266cb1c25d58eecfaa20bc037ba02030b58df5dd9b83ff530fb368eb",
    "pokec8":"07b91b31114dd57c09b1b15c10c0512b7172296d660e2ad93d7ee9edc9c52f01",
    "pokec24":"db19bcf683533dfd1d1aaa76441fa7bfdbc7b86111ec477c855685d35612294b",
}


def read(path):
    with (gzip.open(path, "rt") if str(path).endswith(".gz") else path.open()) as f:
        return list(csv.DictReader(f))


def med(rows, key):
    return statistics.median(float(r[key]) for r in rows)


def equal_members(rows, columns):
    for key in columns:
        assert len({r[key] for r in rows}) == 1, key


def save_table(path, table, write):
    if write:
        with path.open("w", newline="") as f:
            w=csv.DictWriter(f, list(table[0]))
            w.writeheader()
            w.writerows(table)
    else:
        assert read(path)==[{k:str(v) for k,v in r.items()} for r in table], path


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results",type=Path,default=HERE/"results")
    parser.add_argument("--write",action="store_true",help="Regenerate derived tables from the raw records")
    parser.add_argument("--phase-only",action="store_true",help="Compute the build/kernel model before end-to-end runs")
    args=parser.parse_args()
    p=args.results
    builds=read(p/"weighted_build_raw.csv")
    all_summary, banks, crossover=[],[],[]
    nrows_weighted=nrows_banks=nrows_explicit=0
    for name,k,m in CASES:
        wr=read(p/f"weighted_runs_{name}.csv")
        timed=[r for r in wr if r["phase"]=="timed"]
        assert len(timed)==2*3*len(WORK)
        for query,model,scale,seed,pct in WORK:
            pair=[r for r in timed if r["id"]==query]
            assert {r["mode"] for r in pair}=={"direct","resident"} and len(pair)==6
            assert {int(r["seed"]) for r in pair}=={seed}
            assert all(int(r["pair_mass"])==(int(r["weight_sum"])**2-int(r["weight_square_sum"]))//2
                       for r in pair)
            equal_members(pair,["n","m","eligible","model","scale","percent","weight_sum","weight_square_sum",
                                "weighted_single","weighted_excess","weighted_total","full_ledger_fingerprint"])
            assert all(int(r["peel_calls"])==0 for r in pair if r["mode"]=="resident")
            assert all(int(r["peel_calls"])>0 for r in pair if r["mode"]=="direct")
        wrows=read(p/f"weighted_rows_{name}.csv")
        n=int(wrows[0]["rows"])
        for model in ["inverse","skew"]:
            part=[r for r in wrows if r["model"]==model]
            assert len(part)==2 and {r["mode"] for r in part}=={"direct","resident"}
            equal_members(part,["rows","bytes","sha256","weighted_single","weighted_excess","weighted_total"])
            if name=="astro10":
                payload=gzip.decompress((p/f"example_astro10_{model}.csv.gz").read_bytes())
                assert hashlib.sha256(payload).hexdigest()==part[0]["sha256"]
            nrows_weighted+=n
        bank_rows=read(p/f"bank_rows_{name}.csv")
        bank_runs=read(p/f"bank_runs_{name}.csv")
        for pct in FRACTIONS:
            sample=[r for r in bank_rows if int(r["percent"])==pct]
            weighted=[r for r in wrows if r["model"]=="unit" and int(r["percent"])==pct]
            assert len(weighted)==1
            assert {r["sha256"] for r in sample}=={weighted[0]["sha256"]}
            if pct==100:
                assert weighted[0]["sha256"]==FULL_SHA256[name]
            assert all(r["total"]==weighted[0]["weighted_total"] and r["excess"]==weighted[0]["weighted_excess"]
                       and r["single"]==weighted[0]["weighted_single"] for r in sample)
            assert {r["engine"] for r in sample}==({"implicit","explicit"} if m<2000000 else {"implicit"})
            nrows_banks+=n
            if len(sample)==2:
                nrows_explicit+=n
            runs=[r for r in bank_runs if r["phase"]=="timed" and int(r["percent"])==pct]
            assert len(runs)==3
            probes=m if pct==100 else m*pct//100
            bitmap=0 if pct==100 else (m+63)//64*8
            assert {int(r["bank"]) for r in runs}=={probes}
            assert {int(r["bank_bit_bytes"]) for r in runs}=={bitmap}
            equal_members(runs,["total","extra","answer_fingerprint","csr_probe_arcs","total_pairs"])
            banks.append(dict(case=name,percent=pct,n=n,core_edges=m,bank_edges=probes,bitmap_bytes=bitmap,
                full_s=med(runs,"all_in_s"),process_wall_s=med(runs,"process_wall_s"),
                select_s=med(runs,"selection_s"),core_s=med(runs,"core_s"),profile_s=med(runs,"profile_s"),
                query_s=med(runs,"query_s"),maxrss_kib=med(runs,"maxrss_kib"),csr_probes=runs[0]["csr_probe_arcs"],
                total=weighted[0]["weighted_total"],ledger_sha256=weighted[0]["sha256"]))
        build=[r for r in builds if r["case"]==name]
        assert len(build)==3 and {int(r["cpu"]) for r in build}=={int(timed[0]["cpu"])}
        B=med(build,"wall_s")
        per={}; R={}
        for mode in ("direct","resident"):
            group=[r for r in timed if r["mode"]==mode]
            per[mode]=[med([r for r in group if int(r["sequence"])==j],"query_s") for j in range(1,9)]
            R[mode]=dict(setup=med(group,"setup_s"),mean=sum(per[mode])/8,
                inverse=med([r for r in group if r["model"]=="inverse"],"query_s"),
                skew=med([r for r in group if r["model"]=="skew"],"query_s"))
        G,L=R["direct"]["setup"],R["resident"]["setup"]
        F,T=R["direct"]["mean"],R["resident"]["mean"]
        strict=lambda numerator,step: max(1,math.floor(numerator/step)+1) if step>0 else None
        q_star=strict(B+L-G,F-T)
        q_cold=strict(B+L,G+F-T)
        prefix=next((j for j in range(1,9) if B+L+sum(per["resident"][:j])<G+sum(per["direct"][:j])),None)
        item=dict(case=name,build_wall_s=B,load_index_s=L,load_graph_core_s=G,profiled_direct_mean_s=F,
            factored_mean_s=T,graph_resident_speedup=F/T,cold_solve_over_resident=(G+F)/T,
            predicted_crossing_graph_loaded_once=q_star,predicted_crossing_fresh_graph_each_time=q_cold,
            first_strict_eight_policy_prefix=prefix if prefix else "beyond_8",
            inverse_direct_ms=1000*R["direct"]["inverse"],inverse_factor_ms=1000*R["resident"]["inverse"],
            skew_direct_ms=1000*R["direct"]["skew"],skew_factor_ms=1000*R["resident"]["skew"])
        all_summary.append(item)
        if not args.phase_only:
            full=read(p/f"weighted_crossover_{name}.csv")
            assert len(full)==2*3*len(GRID[name])
            for q in GRID[name]:
                sub=[r for r in full if int(r["policies"])==q]
                assert len(sub)==6
                equal_members(sub,["last_ledger_fingerprint"])
                d=[r for r in sub if r["mode"]=="direct"]; f=[r for r in sub if r["mode"]=="factor"]
                assert {r["trial"] for r in d}=={r["trial"] for r in f}=={"1","2","3"}
                D,E=med(d,"end_to_end_wall_s"),med(f,"end_to_end_wall_s")
                paired=sum(float(x["end_to_end_wall_s"])<float(y["end_to_end_wall_s"]) for
                    x,y in zip(sorted(f,key=lambda r:r["trial"]),sorted(d,key=lambda r:r["trial"])))
                crossover.append(dict(case=name,policies=q,direct_wall_s=D,factor_wall_s=E,end_to_end_speedup=D/E,
                    factor_faster_pairs=paired,paired_trials=3,strict_median_factor_win=E<D))
    save_table(p/"weight_summary.csv",all_summary,args.write)
    save_table(p/"bank_summary.csv",banks,args.write)
    if not args.phase_only:
        save_table(p/"crossover_summary.csv",crossover,args.write)
    case_truth=read(p/"oracle_cases.csv.gz")
    target_truth=read(p/"oracle_truth.csv.gz")
    oracle=json.loads((p/"oracle_receipt.json").read_text())
    grouped=collections.defaultdict(list)
    for r in target_truth:
        grouped[(r["atlas_id"],r["k"],r["model"])].append(r)
    for r in case_truth:
        t=grouped[(r["atlas_id"],r["k"],r["model"])]
        assert len(t)==int(r["n"]) and r["ledger_equal"]=="True"
        assert all(sum(int(x[c]) for x in t)==int(r[d]) for c,d in
                   [("weighted_single","singleton_total"),("weighted_excess","excess_total"),("weighted_total","loss_total")])
    assert len(case_truth)==oracle["graph_thresholds"]*oracle["weight_profiles"]*2
    assert len(target_truth)==oracle["per_vertex_weighted_triples"]
    assert oracle["per_target_totals_above_uint64"]==sum(int(x["weighted_total"])>2**64-1 for x in target_truth)
    custom=json.loads((p/"custom_weight_receipt.json").read_text())
    assert custom["bad_length_rejected"] and set(custom["cases"])=={"empty","one","custom","max_uint32"}
    for example in custom["cases"].values():
        outputs=example["reader_outputs"]
        equal_members(outputs,["pair_mass","weighted_single","weighted_excess","weighted_total"])
        assert outputs[0]["peel_calls"]=="0"
        weights=example["weights"]
        assert int(outputs[0]["pair_mass"])==(sum(weights)**2-sum(w*w for w in weights))//2
        assert sum(x[3] for x in example["truth"].values())==int(outputs[0]["weighted_total"])
    receipt=dict(real_configurations=len(CASES),real_nonuniform_rows_compared=nrows_weighted,
                 restricted_bank_cells=len(banks),restricted_rows_compared=nrows_banks,
                 further_explicit_rows_compared=nrows_explicit,small_graph_weighted_rows=len(target_truth),
                 timed_weighted_query_evaluations=len(CASES)*8*3*2,
                 caller_weight_file_rows=custom["complete_rows_checked"],
                 resident_peeling_calls=0,reported_end_to_end_scenarios=len(crossover))
    if not args.phase_only:
        dest=p/"weight_verification.json"
        if args.write: dest.write_text(json.dumps(receipt,indent=2)+"\n")
        else: assert receipt==json.loads(dest.read_text())
    print(json.dumps(receipt,indent=2))


if __name__=="__main__":
    main()
