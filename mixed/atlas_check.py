"""Replay the frozen Atlas selection, construct truth by vertex-subset enumeration."""
import argparse
import csv
import filecmp
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "weights"))
from oracle_weighted import MODELS, all_truth, atlas, greatest_subset, skew_weight
from bench_weighted import write_plan

def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('rca','builder','projection','out'):
        p.add_argument('--'+key, required=True, type=Path)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    graphs = atlas(ROOT/'weights/atlas/atlas.dat.gz')
    chosen = [i for i,(n,_) in graphs.items() if 2<=n<=5 or
              (n>=6 and (i%37==0 or i in (198,1252)))]
    rows = []
    n_triples = n_wide = 0
    with tempfile.TemporaryDirectory() as d:
        t = Path(d)
        input_graph, index = t/'graph.u32',t/'index'
        plan = write_plan(t/'plan', MODELS)
        for i in chosen:
            n,edges = graphs[i]
            input_graph.write_bytes(b''.join(struct.pack('<II',*e) for e in sorted(edges)))
            for k in range(1,n):
                _, truth = all_truth(n,edges,k)
                vertices = greatest_subset(range(n),edges,k)
                core = sorted((u,v) for u,v in edges if u in vertices and v in vertices)
                deg = {v: sum(v in e for e in core) for v in vertices}
                subprocess.run([a.builder,input_graph,str(k),'0','71','indexstar','1'],
                               check=True,capture_output=True,env=dict(os.environ,PAIRCORE_FACTORS=str(index)))
                subprocess.run([a.projection,'resident',index,str(k),plan,t/'factors'],
                               check=True,capture_output=True)
                for label,model,scale,seed,_ in MODELS:
                    weights = [1 if model=='unit' else
                               (max(1,scale//(deg[u]+deg[v])) if model=='inverse' else skew_weight(e,seed))
                               for e,(u,v) in enumerate(core)]
                    (t/'weights').write_bytes(b''.join(struct.pack('<I',w) for w in weights))
                    subprocess.run([a.rca,input_graph,str(k),t/'weights',t/'actual'],
                                   check=True,capture_output=True)
                    with (t/'expected').open('w',newline='') as out:
                        writer=csv.writer(out,lineterminator='\n')
                        writer.writerow(('vertex','d_core','a_single','b_union_correction','all_pair_losses'))
                        for v,data in sorted(truth[label].items()):
                            writer.writerow([v,*data])
                            n_wide += data[-1] >= 2**64
                            n_triples += 1
                    factor = t/'factors'/(label+'.csv')
                    if not filecmp.cmp(t/'expected',t/'actual',shallow=False) or not filecmp.cmp(factor,t/'actual',shallow=False):
                        raise ValueError((i,k,label,'Atlas ledger mismatch'))
                    rows.append((i,k,label,len(truth[label]),sha(t/'expected'),sha(t/'actual'),sha(factor)))
        # Weighted bitmap, all-zero bank and full uint32 maximum on the diamond.
        import itertools
        edges=[(0,1),(0,2),(0,3),(1,2),(2,3)]
        input_graph.write_bytes(b''.join(struct.pack('<II',*e) for e in edges))
        verts=set(range(4)); edge_set=set(edges); k=2
        F=[verts-greatest_subset(verts,edge_set-{e},k) for e in edges]
        custom=[]
        for mask in (0,1,0b10111,31):
            ws=[2**32-1,0,2**32-1,19,7]
            effective=[w if mask>>j&1 else 0 for j,w in enumerate(ws)]
            (t/'weights').write_bytes(struct.pack('<5I',*ws))
            (t/'mask').write_bytes(bytes([mask]))
            subprocess.run([a.rca,input_graph,'2',t/'weights',t/'actual',t/'mask'],check=True)
            got=list(csv.DictReader((t/'actual').open()))
            for v,actual in enumerate(got):
                single=sum(effective[j] for j,f in enumerate(F) if v in f)
                total=extra=0
                for e,f in itertools.combinations(range(len(edges)),2):
                    lost=verts-greatest_subset(verts,edge_set-{edges[e],edges[f]},k)
                    if v in lost:
                        mass=effective[e]*effective[f]; total+=mass
                        if v not in F[e]|F[f]: extra+=mass
                assert [int(actual[col]) for col in ('a_single','b_union_correction','all_pair_losses')]==[single,extra,total]
            custom.append(dict(bitmap=mask,sha256=sha(t/'actual')))
    with (a.out/'atlas_ledgers.csv').open('w',newline='') as f:
        writer=csv.writer(f);writer.writerow(('atlas_id','k','policy','rows','oracle_sha256','rca_sha256','factor_sha256'));writer.writerows(rows)
    receipt=dict(graphs=len(chosen),graph_thresholds=len(rows)//len(MODELS),policies=len(MODELS),
                 ledger_files=len(rows),vertex_triples=n_triples,totals_above_uint64=n_wide,
                 source_sha256=sha(ROOT/'weights/atlas/atlas.dat.gz'),bitmap_tests=custom)
    (a.out/'atlas.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(receipt))
if __name__=='__main__': main()
