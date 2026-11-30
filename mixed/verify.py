"""Validate session traces, exact row controls, table aggregates and native paths."""
import argparse
import csv
import filecmp
import gzip
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
from run_sessions import CASES,FRACTIONS,POINT_SEEDS,save
from summarize import calculate,read
from project_source import source

ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/'mixed/results'
def require(ok,explanation):
    if not ok:raise ValueError(explanation)
def verify_records():
    ledger_rows=point_requests=unique_keys=measurements=0
    for case,_,_ in CASES:
        manifest=json.loads((ROOT/'factors/results'/f'{case}.manifest.json').read_text())
        n,m=manifest['n'],manifest['m']
        checks=read(RAW/f'{case}_ledgers.csv')
        old={r['id']:r['sha256'] for r in read(ROOT/'weights/results'/f'weighted_rows_{case}.csv') if r['mode']=='resident'}
        expected={'inverse','skew','u100','points',*[f'u50_{s}' for s in POINT_SEEDS]}
        require({r['id'] for r in checks}==expected and len(checks)==3*len(expected),case+' export coverage')
        byid={}
        for key in expected:
            group=[r for r in checks if r['id']==key];r=group[0]
            require({x['plan'] for x in group}==set('ABC'),case+' export plans')
            require(all(len({x[col] for x in group})==1 for col in
                        ('bytes','rows','sha256','single','excess','total','fingerprint')),case+' full rows')
            require(int(r['rows'])==(1024 if key=='points' else n),case+' row count')
            frozen_key='u50' if key=='u50_71' else key
            if frozen_key in old:
                require(r['sha256']==r['frozen_sha256']==old[frozen_key],case+' frozen ledger')
            byid[key]=r
        ledger_rows+=(len(expected)-1)*n
        with gzip.open(ROOT/'factors/results'/f'{case}.points.csv.gz','rt') as source:
            draws=[(int(r['sample']),int(r['edge1']),int(r['edge2'])) for r in csv.DictReader(source)
                   if r['trial']=='0' and r['stratum']=='aa_plus']
        require(sorted(s for s,_,_ in draws)==list(range(int(byid['points']['rows']))),case+' point trace')
        require(all(e!=f for _,e,f in draws),case+' repeated edge in a point key')
        point_requests+=len(draws)
        unique_keys+=len({(min(e,f),max(e,f)) for _,e,f in draws})
        masks=read(RAW/f'{case}_banks.csv')
        require(all(int(r['bytes'])==(m+7)//8 for r in masks),case+' bitmap length')
        require(len({r['sha256'] for r in masks if r['percent']=='50'})==4,case+' distinct half banks')
        for protocol,steps in [('curve',16),('mixed',10),('bank_timing',6)]:
            modes='C' if protocol=='bank_timing' else 'ABC'
            rows=read(RAW/f'{case}_{protocol}.csv')
            require(len(rows)==len(modes)*3*steps,case+' timing coverage')
            measurements+=len(rows)
            for trial in (1,2,3):
                block=[r for r in rows if int(r['trial'])==trial]
                for mode in modes:
                    subset=[r for r in block if r['plan']==mode]
                    require([int(r['step']) for r in subset]==list(range(1,steps+1)),case+' missing prefix')
                    prev_cold=prev_res=0
                    for r in subset:
                        cold,res=int(r['cold_prefix_ns']),int(r['resident_prefix_ns'])
                        require(cold>prev_cold and res>prev_res and int(r['process_ns'])>=cold>=res and
                                res>=int(r['operation_ns'])>0 and int(r['load_ns'])>0,case+' clock bounds')
                        require((int(r['build_ns'])>0)==(mode=='C' and protocol!='bank_timing'),case+' charge build')
                        if mode=='C': require(r['peels']=='0',case+' unexpected factor peel')
                        if r['kind']=='bitmap':require(int(r['eligible'])==m*int(r['id'][1:].split('_')[0])//100,case+' bank cardinality')
                        if r['kind']=='points':require(int(r['points'])==1024 and int(r['peels'])==(0 if mode=='C' else 1024),case+' point answer count')
                        prev_cold,prev_res=cold,res
                if modes=='ABC':
                    sort_order=''.join(r['plan'] for r in sorted([r for r in block if r['step']=='1'],key=lambda r:int(r['position'])))
                    require(sort_order==('ABC','BCA','CAB')[trial-1],case+' plan rotation')
            for step in range(1,steps+1):
                group=[r for r in rows if int(r['step'])==step];r=group[0]
                for col in ('id','kind','eligible','points','single','excess','total','fingerprint'):
                    require(len({x[col] for x in group})==1,case+' timed result '+col)
                key='u100' if r['id']=='unit' else r['id']
                if key in byid:
                    require(all(r[col]==byid[key][col] for col in ('single','excess','total','fingerprint')),case+' timing/export agreement')
            if modes=='ABC':
                writers=read(RAW/f'{case}_{protocol}_writers.csv')
                require(len(writers)==3 and all(r['answer_fingerprint']==manifest['unit_weight_fingerprint'] for r in writers),case+' cold writer output')
                require([int(r['wall_ns']) for r in writers]==[int(r['build_ns']) for r in rows if r['plan']=='C' and r['step']=='1'],case+' builder clocks')
    from check_livejournal import frozen_hash
    lj=json.loads((RAW/'livejournal8.json').read_text())
    require(lj['frozen_unit_sha256']==frozen_hash(),'LiveJournal frozen census')
    receipts=read(RAW/'livejournal8_ledgers.csv')
    require(len(receipts)==15 and lj['n']==1553753 and lj['m']==27800192,'LiveJournal coverage')
    for policy in ('unit','inverse','skew','half','custom_u32_bitmap'):
        group=[r for r in receipts if r['policy']==policy]
        require({r['plan'] for r in group}==set('ABC') and len({r['sha256'] for r in group})==1 and
                all(int(r['rows'])==lj['n'] for r in group) and len({r['bytes'] for r in group})==1,'LiveJournal '+policy)
        if policy=='unit':require(group[0]['sha256']==lj['frozen_unit_sha256'],'LiveJournal unit reference')
    specs={r['dataset']:r for r in json.loads((ROOT/'inputs/datasets.json').read_text())}
    snapshots=read(RAW/'snapshot_checks.csv')
    require({r['dataset'] for r in snapshots}=={'amazon','astro','dblp','youtube','wiki','pokec','livejournal'},'real topology coverage')
    for rec in snapshots:
        spec=specs[rec['dataset']]
        require(all(rec[k]==spec[k] for k in ('edge_file_sha256','id_file_sha256','compressed_sha256')),'input fingerprints')
        require(int(rec['edges_bytes'])==8*spec['undirected_edges'] and int(rec['ids_bytes'])==4*spec['vertices'],'input dimensions')
    return dict(timed_core_configurations=len(CASES),verified_core_configurations=len(CASES)+1,
                unique_real_networks=len(snapshots),distinct_aggregate_rows=ledger_rows+lj['rows_per_plan'],
                point_requests_checked=point_requests,unique_config_pair_keys=unique_keys,operation_records=measurements)
def replay_fixture(session,builder,temp):
    graph=temp/'diamond.u32';edges=[(0,1),(0,2),(0,3),(1,2),(2,3)]
    graph.write_bytes(b''.join(struct.pack('<II',*e) for e in edges))
    idx=temp/'diamond-index'
    subprocess.run([builder,graph,'2','0','71','indexstar','1'],capture_output=True,check=True,
                   env=dict(os.environ,PAIRCORE_FACTORS=str(idx)))
    (temp/'pairs').write_text('0 4\n'*1024)
    (temp/'bank').write_bytes(b'\x17')
    req=temp/'fixture.plan'
    req.write_text('full unit 0 0 -\nwide inverse 4294967295 71 -\nskew skew 0 71 -\nbank bitmap 0 71 bank\npoints points 0 0 pairs\n')
    for mode in 'ABC':
        dest=temp/('fixture_'+mode)
        subprocess.run([session,mode,idx if mode=='C' else graph,'2',req,'0',dest],check=True,capture_output=True)
        if mode!='A':
            for f in dest.iterdir():require(filecmp.cmp(temp/'fixture_A'/f.name,f,shallow=False),'fixture '+mode+' '+f.name)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('builder','weighted','rca','session','scratch'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args()
    a.scratch.mkdir(exist_ok=True,parents=True)
    require(source()==(ROOT/'mixed/factor_projection.hpp').read_text(),'projector diverged from frozen source')
    frozen=(ROOT/'residual/residual_guarded.cpp').read_text()
    require((ROOT/'mixed/guarded_primitives.hpp').read_text().split('\n',1)[1]==frozen[frozen.index('struct SparseDSU {'):frozen.index('struct Class {')],'residual primitives')
    evidence=verify_records()
    for name,rows in zip(('session_summary','prefix_medians','bank_projection'),calculate(RAW)):
        f=a.scratch/(name+'.csv');save(f,rows)
        require(filecmp.cmp(f,RAW/f.name,shallow=False),'computed table '+name)
    subprocess.run([sys.executable,'-B',ROOT/'mixed/atlas_check.py','--builder',a.builder,'--rca',a.rca,
                    '--projection',a.weighted,'--out',a.scratch],capture_output=True,check=True)
    for name in ('atlas.json','atlas_ledgers.csv'):
        require(filecmp.cmp(a.scratch/name,RAW/name,shallow=False),name+' native oracle replay')
    replay_fixture(a.session,a.builder,a.scratch)
    evidence['weighted_atlas']=json.loads((RAW/'atlas.json').read_text())
    print(json.dumps(evidence,sort_keys=True))
if __name__=='__main__':main()
