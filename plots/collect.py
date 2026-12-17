"""Refresh the small figure payload using the public snapshot and directed-view run files.
Usage as described in README. No network, raw graphs or TeX installation required.
"""
from pathlib import Path
from statistics import median
from itertools import groupby
import math, io, zipfile, csv, json, hashlib, sys
base, lab = map(Path,sys.argv[1:3])
archive=zipfile.ZipFile(base/'history/CorePair_PVLDB_Artifact.zip')
sources={}
def read(path):
    if path.startswith('history/'):
        b=archive.read('CorePair_PVLDB_Artifact/'+path[8:])
    elif path.startswith('results/'):
        b=(lab/path).read_bytes()
    else:
        b=(base/path).read_bytes()
    sources[path]=hashlib.sha256(b).hexdigest()
    if path.endswith('jsonl'): return list(map(json.loads,b.decode().splitlines()))
    return list(csv.DictReader(io.StringIO(b.decode('utf-8-sig'))))
d={}
s=read('history/stress/results/summary.csv')
t={(r['case'],r['layout']):r for r in read('history/stress/results/csr_visits.csv')}
d['stress']=[{} for _ in range(6)]
for lay in ['Explicit','Pruned','Implicit']:
    def select(fam): return [r for r in s if r['family']==fam and r['layout']==lay]
    for j,key in enumerate(('wall_s','kernel_s','rss_mib')):
        a=[]
        def frac(r):return round(float(r['deep_pct']))
        for x,g in groupby(sorted(select('wheels'),key=frac),frac):
            v=[float(r[key+'_median'])*(1 if j==2 else 1000) for r in g]
            assert len(v)==4
            a.append([x,median(v),min(v),max(v)])
        d['stress'][j][lay]=a
    for j,fam in ((3,'fixed_hubs'),(5,'biclique')):
        rr=sorted([r for r in select(fam) if j==5 or not float(r['deep_pct'])],key=lambda r:int(r['row_length']))
        d['stress'][j][lay]=[[int(r['row_length'])]+[1000*float(r['kernel_s_'+q]) for q in ['median','q25','q75']] for r in rr]
        if j==3:
            def series(col):return [[int(r['row_length']),int(t[r['case'],lay][col])/1000] for r in rr]
            d['stress'][4][lay]=series('query_arcs')
            if lay=='Implicit': d['stress'][4]['Rebuild']=series('silent_reconstruction_arcs')
assert d['stress'][4].pop('Pruned')==d['stress'][4]['Explicit']
d['capacity']=[[r['graph'],int(r['trial'])]+[float(r[k]) for k in ('read_and_csr','extract_core_and_bank','profile_plus_query','finalize')] for r in read('history/scale/raw/capacity_phases.csv')]
sp=read('spectrum/raw/spectrum.csv')
d['spectrum']={}
for name in ('amazon','dblp','pokec','livejournal','orkut'):
    pts=[]
    for r in sorted([r for r in sp if r['graph']==name],key=lambda x:int(x['k'])):
        pts.append([int(r['k']),int(r['maximum_k'])]+[float(r[k])*sz if r[k] else None for k,sz in zip(['deep_fraction','active_fraction','csr_fraction','profile_query_s','peak_rss_bytes','propagated_fraction'],[100,100,100,1000,2**-30,100])])
    assert len(pts)==5
    d['spectrum'][name]=pts
ps=read('mixed/results/prefix_medians.csv')
ss={r['case']:r for r in read('mixed/results/session_summary.csv')}
d['weights']={}
for case in ['amazon5','pokec8','pokec24']:
    u={'q':[int(ss[case]['curve_sustained_vs_'+i]) for i in 'AB']}
    for name,z in [('A','cold'),('B','cold'),('C','cold'),('C-open','resident')]:
        vals=[[int(r['step'])]+[float(r[k+z+'_s']) for k in ('','min_','max_')] for r in ps if r['case']==case and r['plan']==name[0] and r['protocol']=='curve']
        assert len(vals)==16
        u[name]=sorted(vals)
    d['weights'][case]=u
rank={(r['graph'],int(r['k']),r['target']):float(r['jaccard']) for r in read('history/utility/results/rankings.csv') if r['baseline']=='a' and r['cutoff_type']=='fixed100'}
cov={(r['graph'],int(r['k']),r['policy']):100*float(r['coverage_fraction']) for r in read('history/utility/results/hardening.csv') if r['budget_pct']=='1' and r['objective']=='hidden_b'}
d['pins']=[[label]+[rank[g,k,t] for t in ['N','b']]+[cov[g,k,t] for t in ['screen','b','hidden_b']] for g,k,label in [('amazon',5,'Amazon 5'),('astro',10,'AstroPh 10'),('dblp',10,'DBLP 10'),('youtube',8,'YouTube 8'),('wiki',10,'Wiki-Talk 10'),('pokec',8,'Pokec 8'),('pokec',24,'Pokec 24')]]
ds=read('results/density-summary.csv')
d['cross']={}
for g in ['otc','epinions']:
    part=[r for r in ds if r['graph']==g]
    n=int(part[0]['total'])
    times={(int(r['bank']),r['mode']):float(r['wall_ms']) for r in part}
    d['cross'][g]=[[100*k/n,times[k,'ROLE']/times[k,'IMPLICIT']] for k in [int(n*x) for x in (.005,.01,.02,.05,.1,.25,.50,1)]]
d['bracket']={z['graph']:[z['lower']['percent'],z['upper']['percent']] for z in read('results/phase-brackets.jsonl') if z['A']=='ROLE' and z['B']=='IMPLICIT' and 'lower' in z}
fan=read('results/fan-summary.csv')
d['fan']={mode:sorted([[int(r['graph'][3:]),float(r['wall_ms'])] for r in fan if r['mode']==mode]) for mode in ('PATH-ROW','WIDTH','SPLIT-IMPLICIT')}
sr=read('results/session-summary.csv')
d['session']={m:sorted([[int(r['request']),.001*float(r['client_ms'])] for r in sr if r['graph']=='epinions' and r['mode']==m]) for m in ('ROLE','IMPLICIT','SAVE-IMPLICIT')}
d['sources']=sources
Path(__file__).with_name('values.json').write_text(json.dumps(d,ensure_ascii=False,allow_nan=False,indent=1)+'\n')
