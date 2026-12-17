#!/usr/bin/env python3
"""Stream all 25 ledgers and recompute the structure, timings and propagation table."""
import argparse
from contextlib import ExitStack, contextmanager
import csv
import gzip
import io
import json
import math
from pathlib import Path
import statistics
import zipfile

from run_spectrum import SPECS, integer_signature, node_audit, read

HERE=Path(__file__).resolve().parent
REPEATS={('amazon',5),('dblp',10),('pokec',8),('pokec',24),('livejournal',8),('orkut',8)}
PINNED='CorePair_Pokec_CrossPlatform_Data.zip'
PREVIOUS='CorePair_PVLDB_Artifact.zip'

def doc(path):return json.loads(path.read_text())

def member(z,suffix):
    matches=[n for n in z.namelist() if n.endswith(suffix)]
    if len(matches)!=1: raise ValueError((suffix,matches))
    return matches[0]

@contextmanager
def old_ledger(name,k,history):
    with ExitStack() as stack:
        if name in ('orkut','livejournal'):
            z=stack.enter_context(zipfile.ZipFile(history/PREVIOUS))
            stream=stack.enter_context(z.open(member(z,f'/scale/raw/{name}.k{k}.nodes.csv.gz')))
            yield stack.enter_context(gzip.GzipFile(fileobj=stream))
            return
        outer=stack.enter_context(zipfile.ZipFile(history/PINNED))
        tier=stack.enter_context(zipfile.ZipFile(io.BytesIO(outer.read(member(outer,'/baseline/CorePair_Pokec_Tier2_Data.zip')))))
        if name=='pokec':
            stream=stack.enter_context(tier.open(member(tier,f'/capacity_raw/implicit_k{k}_shared.nodes.csv.gz')))
            yield stack.enter_context(gzip.GzipFile(fileobj=stream))
            return
        explicit=stack.enter_context(zipfile.ZipFile(io.BytesIO(tier.read(member(tier,'/baseline/CorePair_SecondOrder_Resilience_Data.zip')))))
        yield stack.enter_context(explicit.open(member(explicit,f'/raw/serial/formal/nodes/{name}_k{k}.csv')))

def run(raw,history,allow_partial=False):
    design=doc(raw/'design.json')
    total_rows=total_replicates=0
    results=[]
    for name,(n,expected_hash,levels) in SPECS.items():
        cfg=design['graphs'][name];hist=read(raw/(name+'.cores.csv'))
        assert cfg['thresholds']==levels and cfg['normalized_sha256']==expected_hash
        assert cfg['maximum_coreness']==len(hist)-1 and n==int(hist[0]['core_vertices'])
        assert all(int(r['k'])==i for i,r in enumerate(hist))
        assert all(int(a['core_vertices'])>=int(b['core_vertices']) and
                   int(a['core_edges'])>=int(b['core_edges']) for a,b in zip(hist,hist[1:]))
        assert all(int(x['core_edges'])*2>=int(x['k'])*int(x['core_vertices']) for x in hist)
        assert doc(raw/(name+'.cores.json'))['exit_code']==0
        deepcheck=doc(raw/(name+'.deepcheck.json'))
        assert deepcheck['exit_code']==0 and deepcheck['guard'] is None
        assert deepcheck['checked_thresholds']==[k+2 for k in levels]
        checked=read(raw/(name+'.deepcheck.csv'))
        assert [int(r['k']) for r in checked]==deepcheck['checked_thresholds']
        for drow in checked:
            threshold=int(drow['k'])
            expected=(0,0) if threshold>=len(hist) else (int(hist[threshold]['core_vertices']),int(hist[threshold]['core_edges']))
            assert (int(drow['core_vertices']),int(drow['core_edges']))==expected
        for k in levels:
            stem=f'{name}_k{k}'
            node=doc(raw/(stem+'_nodes.json'))
            assert node['process']['exit_code']==0 and node['process']['guard'] is None
            value,=read(raw/node['stdout'])
            for key in ('core_e','core_v','bank','groups','silent_scenarios','witness_hits','corrected_group_pairs',
                        'both_silent_synergy_pairs','joint_replays','silent_star_count','profile_items','explicit_active_posts',
                        'virtual_silent_posts','explicit_active_profiles','csr_probe_arcs','csr_probe_rows','join_scans'):
                value[key]=int(value[key])
            m=value['core_e'];v=value['core_v'];quiet=value['silent_scenarios']
            assert (m,v)==(int(hist[k]['core_edges']),int(hist[k]['core_vertices']))
            assert value['bank']==m and value['virtual_silent_posts']==2*quiet
            assert value['profile_items']==value['explicit_active_posts']+2*quiet
            assert value['groups']==value['explicit_active_profiles']+quiet
            assert value['explicit_active_profiles']<=m-quiet and 0<=value['csr_probe_arcs']<=2*m
            duplicates=value['witness_hits']-value['corrected_group_pairs']
            assert duplicates>=0 and duplicates==(value['witness_hits']-value['both_silent_synergy_pairs']
                              -(value['joint_replays']-value['silent_star_count']))
            local=raw/node['ledger']
            if (name,k) in REPEATS and (history/(PREVIOUS if name in ('livejournal','orkut') else PINNED)).exists():
                with old_ledger(name,k,history) as stream:audit=node_audit(stream,value)
                if local.exists():assert audit==node_audit(local,value)
            else:
                audit=node_audit(local,value)
            assert audit==node['audit']
            total_rows+=v
            timing=[];rss=[]
            original,=read(raw/node['stdout'])
            for rep in range(1,design['timed_rounds']+1):
                marker=raw/f'{stem}_t{rep}.json'
                if allow_partial and not marker.exists():continue
                p=doc(marker)
                assert p['process']['exit_code']==0 and p['process']['guard'] is None
                meas,=read(raw/p['stdout'])
                assert integer_signature(meas)==integer_signature(original)
                timing.append(meas);rss.append(p['process']['peak_rss_bytes'])
            total_replicates+=len(timing)
            if not timing:timing=[original];rss=[node['process']['peak_rss_bytes']]
            def med(metric):return statistics.median(float(r[metric]) for r in timing)
            deep=int(hist[k+2]['core_edges']) if k+2<len(hist) else 0
            hidden=audit['hidden_mass']
            kernels=[float(r['profile_s'])+float(r['query_s']) for r in timing]
            results.append(dict(graph=name,k=k,maximum_k=len(hist)-1,input_n=n,input_m=cfg['raw_edges'],
               core_vertices=v,core_edges=m,pair_space=int(value['total_pairs']),active_edges=m-quiet,
               active_fraction=(m-quiet)/m,deep_edges=deep,deep_fraction=deep/m,
               logical_posts=value['profile_items'],materialized_posts=value['explicit_active_posts'],
               singleton_profiles=value['explicit_active_profiles'],witness_hits=value['witness_hits'],
               distinct_corrected_group_pairs=value['corrected_group_pairs'],duplicate_witness_hits=duplicates,
               scans=value['join_scans'],joint_replays=value['joint_replays'],silent_star_closures=value['silent_star_count'],
               total_profile_and_joint_peels=value['explicit_active_profiles']+value['joint_replays'],
               csr_probe_rows=value['csr_probe_rows'],csr_probe_arcs=value['csr_probe_arcs'],
               csr_fraction=value['csr_probe_arcs']/(2*m),probes_per_logical_post=(
                 value['csr_probe_arcs']/value['profile_items'] if value['profile_items'] else ''),
               hidden_vertices=audit['hidden_vertices'],hidden_mass=hidden,direct_hidden=audit['direct_hidden'],
               propagated_hidden=audit['propagated_hidden'],propagated_fraction=(audit['propagated_hidden']/hidden if hidden else ''),
               load_s=med('load_s'),core_s=med('core_s'),profile_s=med('profile_s'),query_s=med('query_s'),
               profile_query_s=statistics.median(kernels),min_profile_query_s=min(kernels),max_profile_query_s=max(kernels),
               all_in_s=med('all_in_s'),peak_rss_bytes=int(statistics.median(rss)),timed_launches=len(timing),
               answer_fingerprint=value['answer_fingerprint'],node_csv_sha256=audit['node_csv_sha256']))
    return results,{'graph_thresholds':len(results),'distinct_graphs':len(SPECS),'all_ledger_rows':total_rows,
                    'timed_pinned_processes':total_replicates,'independent_deep_core_checks':len(results),'core_histogram_rows':sum(x['maximum_coreness']+1 for x in design['graphs'].values())}

def shell_rows(raw):
    from max_shell import CAPS,MAX,COMPARE
    dest=raw/'max_shell';control=doc(dest/'protocol.json');counts=[]
    assert control['completed']==12
    for name,k in MAX.items():
        ref,=read(raw/f'{name}_k{k}_nodes.csv')
        by={}
        for rep in (1,2,3):
            for mode in ('implicit','shell'):
                receipt=doc(dest/f'{name}_k{k}_{mode}_{rep}.json')
                assert receipt['exit_code']==0 and receipt['guard'] is None
                assert receipt['rlimit_as_bytes']==CAPS[name] and receipt['cpu']==control['cpu']
                row,=read(dest/receipt['stdout'])
                assert all(row[x]==ref[x] for x in COMPARE)
                if mode=='shell': assert int(row['inert_edges'])==0
                by[rep,mode]={'kernel':float(row['profile_s'])+float(row['query_s']),
                             'wall':float(row['all_in_s']),'rss':receipt['peak_rss_bytes']}
        check=doc(dest/f'{name}_k{k}_shell_nodes.json')
        assert check['exit_code']==0 and check['audit']==doc(raw/f'{name}_k{k}_nodes.json')['audit']
        rec={'graph':name,'k':k,'fixed_cap_bytes':CAPS[name],'rounds':3,'verified_rows':check['audit']['node_rows']}
        for metric in ('kernel','wall','rss'):
            for mode in ('implicit','shell'):
                rec[mode+'_'+metric+'_median']=statistics.median(by[i,mode][metric] for i in (1,2,3))
            ratios=[by[i,'shell'][metric]/by[i,'implicit'][metric] for i in (1,2,3)]
            rec['median_paired_'+metric+'_ratio']=statistics.median(ratios)
            rec['min_paired_'+metric+'_ratio']=min(ratios)
            rec['max_paired_'+metric+'_ratio']=max(ratios)
        counts.append(rec)
    return counts

def csv_text(rows):
    out=io.StringIO()
    writer=csv.DictWriter(out,fieldnames=rows[0],lineterminator='\n')
    writer.writeheader();writer.writerows(rows)
    return out.getvalue()

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--raw',type=Path,default=HERE/'raw')
    ap.add_argument('--history',type=Path,default=HERE.parent/'history')
    ap.add_argument('--write',type=Path)
    ap.add_argument('--write-shell',type=Path)
    args=ap.parse_args()
    rows,counts=run(args.raw,args.history)
    out=io.StringIO();writer=csv.DictWriter(out,fieldnames=rows[0],lineterminator='\n')
    writer.writeheader();writer.writerows(rows);content=out.getvalue()
    for p in ([args.raw/'spectrum.csv'] if (args.raw/'spectrum.csv').exists() else []):
        assert p.read_text()==content, 'derived intensity/timing table differs'
    if args.write: args.write.write_text(content)
    if (args.raw/'max_shell'/'protocol.json').exists():
        shell=shell_rows(args.raw);data=csv_text(shell)
        existing=args.raw/'max_shell'/'summary.csv'
        if existing.exists():assert existing.read_text()==data
        if args.write_shell:args.write_shell.write_text(data)
        counts['paired_deep_shell_launches']=12
        counts['deep_shell_exported_rows']=sum(r['verified_rows'] for r in shell)
    print(json.dumps(dict(status='ok',**counts),indent=2))
if __name__=='__main__':main()
