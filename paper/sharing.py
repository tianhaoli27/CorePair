"""Reconstruct the factor reuse, sparse-layout byte model and minimum-deletion counts."""
import csv
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
def rows():
    with (ROOT/'factors/results/build_raw.csv').open() as f:
        builds={r['case']:r for r in csv.DictReader(f) if r['trial']=='0'}
    with (ROOT/'factors/results/layout_summary.csv').open() as f:
        layouts=list(csv.DictReader(f))
    for r in layouts:
        b=builds[r['case']]
        q,k,total=(int(b[key]) for key in ('synergy_pairs','joint_replays','extra'))
        v=int(r['extra_vertices'])+int(r['star_losses'])
        common=sum(int(r[key]) for key in ('map_bytes','node_degree_bytes','profile_bytes'))
        # One terminal u64 offset in the positive-pair posting array.
        sparse=common+8*q+8*(q+1)+4*total
        size=int(r['index_bytes'])
        first,hidden=(int(b[key]) for key in ('a_pos_vertices','a0_bpos_vertices'))
        yield dict(case=r['case'],Q=q,K=k,B=total,V=v,Q_over_K=q/k,B_over_V=total/v,
                   common_bytes=common,sparse_pair_bytes=sparse,index_bytes=size,
                   sparse_over_index=sparse/size,minimum_one=first,minimum_two=hidden,
                   survives_every_pair=int(r['core_n'])-first-hidden)
if __name__=='__main__':
    records=list(rows())
    writer=csv.DictWriter(sys.stdout,list(records[0]),lineterminator='\n')
    writer.writeheader();writer.writerows(records)
