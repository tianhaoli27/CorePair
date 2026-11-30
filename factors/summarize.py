#!/usr/bin/env python3
"""Summarize index builds, fully resident bytes and paired complete-set point queries."""
import csv, gzip, json, math, statistics
from collections import defaultdict
from pathlib import Path


def read(path, compressed=False):
    with (gzip.open(path,'rt') if compressed else path.open()) as f:
        return list(csv.DictReader(f))


def write(path,rows):
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)


def quantile(a,q):
    return sorted(a)[math.ceil(q*len(a))-1]


def main(root):
    builds=read(root/'build_raw.csv'); loaders=read(root/'reader_raw.csv')
    fixed=json.loads((root/'point_environment.json').read_text())
    layouts=[];point=[];n_comp=0
    for name in sorted(fixed['seeds']):
        m=json.loads((root/(name+'.manifest.json')).read_text());F=m['files'];e=m['m'];b=m['total_disk_bytes']
        trials=[r for r in builds if r['case']==name];opens=[r for r in loaders if r['case']==name]
        def med(rows,key): return statistics.median(float(t[key]) for t in rows)
        layouts.append(dict(case=name,core_n=m['n'],core_edges=e,pairs=m['pairs'],active_groups=F['single_off']['records']-1,
            single_vertices=F['single_v']['records'],extra_keys=F['extra_keys']['records'],extra_vertices=F['extra_v']['records'],
            centers=F['star_center']['records'],star_members=F['star_member']['records'],star_losses=F['star_loss']['records'],
            map_bytes=F['edges']['bytes'],node_degree_bytes=F['nodes']['bytes']+F['degrees']['bytes'],profile_bytes=F['single_off']['bytes']+F['single_v']['bytes'],
            extra_bytes=F['extra_keys']['bytes']+F['extra_off']['bytes']+F['extra_v']['bytes'],
            star_bytes=sum(x['bytes'] for k,x in F.items() if k.startswith('star_')),index_bytes=b,
            eight_bytes_per_pair_ratio=(8*m['pairs'])/b,twelve_bytes_per_positive_tuple_ratio=(12*int(m['unit_weight_total']))/b,
            build_wall_s=med(trials,'wall_s'),build_kernel_s=med(trials,'all_in_s'),build_peak_kib=med(trials,'maxrss_kib'),
            resident_capacity_bytes=int(med(opens,'payload_capacity_bytes')),reader_rss_kib=med(opens,'rss_after_kib'),
            reader_increment_kib=statistics.median(int(r['rss_after_kib'])-int(r['rss_before_kib']) for r in opens),
            fresh_reader_load_ms=med(opens,'load_ns')/1e6))
        rows=read(root/(name+'.points.csv.gz'),True);cls=defaultdict(list)
        for r in rows:
            if r['equal']!='1' or not (r['decode_digest']==r['replay_digest']==r['scache_digest']):raise ValueError('Point mismatch')
            cls[r['stratum']].append(r)
        for kind,grp in sorted(cls.items()):
            n_comp+=len(grp)
            d=[int(x['decode_ns']) for x in grp];direct=[int(x['replay_ns']) for x in grp];n=[int(x['decoded_count']) for x in grp]
            dp50,dp99=quantile(d,.5),quantile(d,.99);rp50,rp99=quantile(direct,.5),quantile(direct,.99)
            sc=[int(x['scache_ns']) for x in grp]
            sp50,sp99=quantile(sc,.5),quantile(sc,.99)
            point.append(dict(case=name,stratum=kind,measured=len(grp),trials=fixed['trials'],
                distinct_edge_pairs=len({(x['edge1'],x['edge2']) for x in grp}),positive_fraction=sum(int(x['corrected']) for x in grp)/len(grp),
                empty_fraction=n.count(0)/len(grp),output_p50=quantile(n,.5),output_p99=quantile(n,.99),
                decode_p50_ns=dp50,decode_p99_ns=dp99,replay_p50_ns=rp50,replay_p99_ns=rp99,
                scache_p50_ns=sp50,scache_p99_ns=sp99,speedup_vs_scache_p50=sp50/dp50,
                speedup_vs_scache_p99=sp99/dp99,speedup_p50=rp50/dp50,speedup_p99=rp99/dp99,equal=len(grp)))
    write(root/'layout_summary.csv',layouts);write(root/'point_summary.csv',point)
    print('indices',len(layouts),'strata',len(point),'complete_set_comparisons',n_comp)

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('results',type=Path);main(p.parse_args().results)
