#!/usr/bin/env python3
"""Reconstruct paired medians, verify every row receipt and optionally replay the Atlas."""
import argparse
import csv
import gzip
import hashlib
import io
import json
import statistics
import tempfile
from collections import Counter,defaultdict
from pathlib import Path
from run_pairs import COMMON,HERE,SPECS,rows,sha
from compact_nodes import verify as verify_compact
from make_guarded import guarded
from oracle import check as atlas


def write_csv(path,data,regenerate):
    s=io.StringIO(newline="")
    w=csv.DictWriter(s,fieldnames=list(data[0]),lineterminator="\n");w.writeheader();w.writerows(data)
    if regenerate:path.write_text(s.getvalue())
    else:assert path.read_text()==s.getvalue(),path


def verify(write=False,replay=False):
    assert (HERE/"residual_guarded.cpp").read_text()==guarded()
    with (HERE/"pinned/pinned_fullbank.csv").open() as f:
        ref={(r["graph"],int(r["k"])):r for r in csv.DictReader(f)}
    summaries=[]; comparisons=[]; all_nodes={}; invocations=0; timed=0
    common_environment=None
    for variant,directory in (("coarse","results"),("guarded","guarded_results"),("complete","complete_results")):
        folder=HERE/directory
        env=json.loads((folder/"environment.json").read_text())
        fixed_environment=(env["graph_sha256"],env["binary_sha256"]["corepair"],env["compiler"],env["model"])
        if common_environment is None:common_environment=fixed_environment
        assert fixed_environment==common_environment
        assert env.get("residual_variant","coarse")==variant
        assert env["cpu"]==3 and env["as_limit_bytes"]==8589934592 and env["flags"]==["-O3","-DNDEBUG","-std=c++17"]
        lock=json.loads((HERE.parent/"provenance/distributed-drivers.json").read_text())
        for name,want in env["source_sha256"].items():
            row=lock["residual/"+name]
            assert want==row["measured"] and sha(HERE/name)==row["distributed"],name
        signed=json.loads((folder/"nodes.json").read_text())
        specs=SPECS if variant!="complete" else [("amazon",5,2048),("dblp",10,8192),("pokec",8,8192)]
        jobs=defaultdict(list)
        with gzip.open(folder/"jobs.jsonl.gz","rt") as f:
            for line in f:
                j=json.loads(line);r=rows(j);invocations+=1
                jobs[j["cell"],j["method"]].append((j,r))
        assert len(jobs)==len(specs)*2
        for name,k,B in specs:
            cell=f"{name}_k{k}_b{B}"
            assert signed[cell]["residual"]==signed[cell]["corepair"]
            if cell in all_nodes:assert signed[cell]["residual"]==all_nodes[cell]
            all_nodes[cell]=signed[cell]["residual"]
            invariants=None; metrics={}; pertrial={}
            for method in ("corepair","residual"):
                alljobs=jobs[cell,method];trial_order={}
                ntrials=env["trials"]
                assert Counter(j["stage"] for j,r in alljobs)=={"warmup":1,"timing":ntrials,"nodes":1}
                ms=[];first=alljobs[0][1]
                for j,r in alljobs:
                    integers=tuple(r[x] for x in COMMON)
                    if invariants is None:invariants=integers
                    assert invariants==integers,(cell,variant,method)
                    assert int(r["core_v"])==signed[cell][method]["rows"]
                    if B==0:
                        old=ref[name,k]
                        assert signed[cell][method]["sha256"]==old["lf_nodes_sha256"]
                        assert all(r[x]==old[y] for x,y in (("core_e","core_edges"),("total_pairs","pairs"),("extra","excess"),
                                   ("total","total_incidence"),("synergy_pairs","interacting_pairs")))
                    if j["stage"]=="timing":
                        timed+=1
                        assert j["trial"] not in trial_order
                        trial_order[j["trial"]]=j["position"]
                        ms.append({"trial":j["trial"],"wall_s":float(j["monitor"]["wall_s"]),
                                   "kernel_s":float(r["profile_s"])+float(r["query_s"]),
                                   "query_s":float(r["query_s"]),"profile_s":float(r["profile_s"]),
                                   "rss_mib":int(j["monitor"]["peak_rss_kib"])/1024,
                                   "all_in_s":float(r["all_in_s"])})
                assert sorted(trial_order)==list(range(1,ntrials+1))
                assert abs(sum(p==1 for p in trial_order.values())-ntrials/2)<.51
                summary={"variant":variant,"graph":name,"k":k,"requested_bank":B,"method":method,
                         "core_v":first["core_v"],"core_e":first["core_e"],"actual_bank":first["bank"],
                         "a_b_fingerprint":first["answer_fingerprint"],"full_csv_sha256":signed[cell][method]["sha256"]}
                for key in ("wall_s","kernel_s","query_s","profile_s","rss_mib","all_in_s"):
                    vals=[d[key] for d in ms]
                    for fun in (min,statistics.median,max):
                        summary[key+"_"+fun.__name__]=fun(vals)
                for key in ("active_first","active_candidates","new_tight_rows","new_tight_csr_union_arcs",
                            "residual_classes","reused_labels_classes","mixed_classes","positive_classes","residual_peel_arcs",
                            "silent_star_replays","joint_replays","silent_star_count","join_scans","witness_hits"):
                    summary[key]=first.get(key,"")
                summaries.append(summary);metrics[method]=summary
                pertrial[method]={x["trial"]:(x,trial_order[x["trial"]]) for x in ms}
            R=metrics["residual"];C=metrics["corepair"]
            cmp={"variant":variant,"graph":name,"k":k,"requested_bank":B,"actual_bank":R["actual_bank"],"trials":env["trials"]}
            for key in ("kernel_s","query_s","wall_s","rss_mib","all_in_s"):
                cmp["rca_"+key]=R[key+"_median"];cmp["cp_"+key]=C[key+"_median"]
                cmp["rca_over_cp_"+key]=R[key+"_median"]/C[key+"_median"]
                diffs=[]
                for idx,(r,po) in pertrial["residual"].items():
                    c,po2=pertrial["corepair"][idx];assert po+po2==3;diffs.append(r[key]-c[key])
                cmp["cp_faster_pairs_"+key]=sum(d>0 for d in diffs)
                cmp["min_paired_delta_"+key]=min(diffs);cmp["max_paired_delta_"+key]=max(diffs)
            comparisons.append(cmp)
    write_csv(HERE/"summary.csv",summaries,write);write_csv(HERE/"comparisons.csv",comparisons,write)
    ncomp=verify_compact(HERE/"results")
    oracles=[]
    for variant,directory in (("coarse","results"),("guarded","guarded_results")):
        case_file=HERE/directory/"atlas_cases.csv.gz"
        proof=atlas(case_file,False)
        if replay:
            with tempfile.TemporaryDirectory() as t:
                p=Path(t)/"rerun.csv.gz"
                assert atlas(p,True,variant)==proof
                with gzip.open(p,"rb") as x,gzip.open(case_file,"rb") as y:
                    assert hashlib.file_digest(x,"sha256").digest()==hashlib.file_digest(y,"sha256").digest()
        oracles.append(proof)
    for key in ("atlas_graphs","banks","vertex_rows","pairs","positive_AA","positive_AS","positive_SS"):
        assert oracles[0][key]==oracles[1][key]
    return {"different_graph_threshold_banks":len(all_nodes),"paired_comparisons":len(comparisons),
            "all_stages_processes":invocations,"timed_processes":timed,
            "different_real_graph_vertex_rows":sum(r["rows"] for r in all_nodes.values()),
            "compact_finite_pokec_banks":ncomp,"full_pinned_hashes":len(ref),
            "atlas_cases":oracles[0]["banks"],"atlas_vertices":oracles[0]["vertex_rows"],
            "atlas_pair_observations":oracles[0]["pairs"],"recompiled_Atlas":replay}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--write-derived",action="store_true")
    p.add_argument("--replay-oracle",action="store_true",help="also compile both kernels and independently re-enumerate every Atlas pair")
    a=p.parse_args();print(json.dumps(verify(a.write_derived,a.replay_oracle),sort_keys=True))
