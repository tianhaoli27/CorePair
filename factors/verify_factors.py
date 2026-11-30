#!/usr/bin/env python3
"""Offline consistency checks, with optional on-disk index and independent frozen census checks."""
import argparse, csv, gzip, hashlib, json, math, shutil, tempfile
from collections import Counter, defaultdict
from pathlib import Path
import sys
sys.dont_write_bytecode=True
import summarize


def sha(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--results',type=Path,default=Path(__file__).parent/'results')
    p.add_argument('--indices',type=Path)
    p.add_argument('--frozen-census',type=Path)
    a=p.parse_args();root=a.results
    def read(n):return list(csv.DictReader((root/n).open()))
    cfg=json.loads((root/'point_environment.json').read_text())
    build=json.loads((root/'build_environment.json').read_text())
    bcase=defaultdict(list);rcase=defaultdict(list)
    for row in read('build_raw.csv'):bcase[row['case']].append(row)
    for row in read('reader_raw.csv'):rcase[row['case']].append(row)
    assert set(bcase)==set(rcase)==set(cfg['seeds'])
    archive={}
    if a.frozen_census:
        for x in csv.DictReader(a.frozen_census.open()):archive[x['graph']+x['k']]=x
    timed=0
    full_strata={'uniform','no_excess','aa_bank','as_bank','aa_plus','as_plus','ss_star'}
    for name,bs in bcase.items():
        m=json.loads((root/(name+'.manifest.json')).read_text());M=m['m'];F=m['files']
        assert len(bs)==build['repetitions'] and sorted(int(x['trial']) for x in bs)==list(range(len(bs)))
        assert m['pairs']==math.comb(M,2) and m['total_disk_bytes']==sum(x['bytes'] for x in F.values())
        assert F['edges']['records']==M and F['nodes']['records']==F['degrees']['records']==m['n']
        assert F['extra_keys']['records']+1==F['extra_off']['records']
        assert F['star_center']['records']+1==F['star_member_off']['records']==F['star_loss_off']['records']
        if a.indices:
            for k,meta in F.items():
                f=a.indices/name/(k+'.bin');assert f.stat().st_size==meta['bytes'] and sha(f)==meta['sha256']
        for r in bs:
            assert int(r['total_pairs'])==m['pairs'] and r['answer_fingerprint']==m['unit_weight_fingerprint']
            assert int(r['total'])==int(m['unit_weight_total'])==int(r['base'])+int(r['extra'])
            assert int(r['disk_bytes'])==m['total_disk_bytes']
            assert int(r['explicit_active_profiles'])+1==F['single_off']['records']
            assert int(r['joint_replays'])==F['extra_keys']['records']+F['star_center']['records']
            assert int(r['silent_star_count'])==F['star_center']['records']
            assert float(r['wall_s'])>0 and int(r['maxrss_kib'])>0
            if archive:
                x=archive[name]
                for ck,fk in [('core_e','core_edges'),('core_v','core_vertices'),('total_pairs','pairs'),
                    ('extra','excess'),('total','total_incidence'),('synergy_pairs','interacting_pairs'),
                    ('a0_bpos_vertices','hidden_vertices'),('a0_bpos_mass','hidden_mass')]:
                    assert int(r[ck])==int(x[fk]),(name,ck)
        for r in rcase[name]:assert int(r['payload_capacity_bytes'])==m['total_disk_bytes'] and int(r['rss_after_kib'])>0
        draws={}; repeat=Counter(); first=Counter(); strata=set()
        with gzip.open(root/(name+'.points.csv.gz'),'rt') as point_file:
            for r in csv.DictReader(point_file):
                t=int(r['trial']);q=int(r['sample']);c=r['stratum'];strata.add(c)
                e,f=int(r['edge1']),int(r['edge2']);assert 0<=e<f<M
                assert 0<=t<cfg['trials'] and 0<=q<cfg['samples_per_stratum']
                assert r['decode_digest']==r['scache_digest']==r['replay_digest'] and r['equal']=='1'
                assert min(int(r[key]) for key in ['decode_ns','scache_ns','replay_ns','decoded_count'])>=0
                if c in {'aa_plus','as_plus','ss_star'}:assert r['corrected']=='1' and int(r['decoded_count'])>0
                if c=='no_excess':assert r['corrected']=='0'
                identity=(e,f,int(r['decoded_count']),r['decode_digest'])
                assert draws.setdefault((c,q),identity)==identity
                assert sorted(r['order'])==list('DRS')
                first[c,q,r['order'][0]]+=1
                repeat[c,q,t]+=1;timed+=1
        if cfg["trials"]==3: assert len(first)==3*len(draws) and set(first.values())=={1}
        assert strata==full_strata and len(draws)==len(strata)*cfg['samples_per_stratum']
        assert len(repeat)==len(draws)*cfg['trials'] and all(count==1 for count in repeat.values())
    small=json.loads((root/'small_points.json').read_text())
    smoke=read('small_points.csv')
    assert small['partial_export_exit']==2
    assert small['generated_graphs']<=len(smoke) and len(smoke)==small['graph_k_cells']
    assert all(int(r['pairs'])==math.comb(int(r['core_m']),2) and int(r['different_sets'])==0 for r in smoke)
    assert sum(int(r['pairs']) for r in smoke)==small['complete_set_comparisons'] and small['mismatches']==0
    assert sum(int(r['count']) for r in read('clock_control.csv'))==100000
    with tempfile.TemporaryDirectory() as temp:
        target=Path(temp)
        for file in root.iterdir():
            if file.is_file() and not file.name.endswith('_summary.csv'):shutil.copyfile(file,target/file.name)
        summarize.main(target)
        for name in ['point_summary.csv','layout_summary.csv']:
            assert (target/name).read_bytes()==(root/name).read_bytes()
    print(f'PASS: {len(bcase)} indices, {timed} measured full sets and {small["complete_set_comparisons"]} independent small-graph sets.')

if __name__=='__main__':main()
