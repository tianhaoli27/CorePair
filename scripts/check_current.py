#!/usr/bin/env python3
"""Recalculate the article's additional comparisons from the recorded tables."""
import csv
import io
import json
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
out = io.StringIO()
writer = csv.writer(out, lineterminator='\n')
writer.writerow(['display','workload','measure','value','source'])
count = 0

def rows(file):
    with (root/file).open(encoding='utf-8-sig') as stream:
        return list(csv.DictReader(stream))

def emit(view, case, file, **data):
    global count
    for name, value in data.items():
        writer.writerow([view, case, name, value, file])
        count += 1

def check(file, prefix, tokens):
    match = [s for s in (root/file).read_text().splitlines() if s.startswith(prefix)]
    assert len(match) == 1, (file, prefix)
    pieces = match[0]
    for token in tokens:
        assert token in pieces, (file, token, pieces)
        pieces = pieces.partition(token)[2]

summary = 'experiments/cut/summary.csv'
r = rows(summary)
assert len(r) == 48*3
for campaign, method in [('bounded','G'),('symbolic','S')]:
    cohort = sorted([k for k in r if k['sequence']==campaign and k['case']=='core-astro-0'], key=lambda x:x['arm'])
    assert len({k['sha'] for k in cohort})==1 and len(cohort)==3
    fields = []
    for i in [1,2,0]:
        row = cohort[i]
        emit('F3d', 'AstroPh 50 '+campaign+' '+['P','L',method][i], summary,
             keys=row['K'], wall_ms=row['wall_ms_med'])
        fields.extend([format(int(row['K']),','),format(float(row['wall_ms_med']),'.2f')])
    prefix = 'G,' if method == 'G' else r'\textcolor{CPblue}{\textbf{S,'
    check('figures/04_transfer.tex',prefix,fields)
for a in r:
    if a['sequence']=='bounded' and a['case']=='truss-amazon-2048' and a['arm'] in ('0','2'):
        emit('4.1','Amazon truss '+('P' if a['arm']=='0' else 'G'),summary,keys=a['K'],
             work_ms=a['work_ms_med'],wall_ms=a['wall_ms_med'])

cost = 'experiments/truss/costs.csv'
iv = 'experiments/truss/inventory.csv'
rates = {(r['graph'],int(r['want']),r['mode']):r for r in rows(cost) if r['batch']=='paired'}
for r in rows(iv):
    if r['bank_regime'] != 'full':
        continue
    g = r['graph']
    label = {'grqc':'GrQc','astro':'AstroPh','amazon':'Amazon','dblp':'DBLP'}[g]+' '+r['k']
    f = rates[g,0,'compact']
    assert f['ledger_sha']==r['ledger_sha']
    rss = float(f['rss_kib_median'])/1024
    t = float(f['wall_ms_median'])
    emit('T8',label+' full',iv,input_edges=r['m'],bank=r['bank'],triangles=r['live_triangles'],
         length_false_positives=r['rejected'],true_with_overlap=r['surviving_overlap'])
    emit('T8',label+' full',cost,wall_ms=t,rss_MiB=rss)
    fields = [format(int(r[k]),',') for k in ('m','bank','live_triangles')]+[f'{rss:.1f}',f'{t:,.2f}']
    for m in ([0,2048] if g=='grqc' else [2048]):
        group = [rates[g,m,v] for v in ['rollback','tight','compact']]
        assert len({(k['bank_sha'], k['ledger_sha']) for k in group})==1
        times = [float(k['wall_ms_median']) for k in group]
        pair,tight,join = group
        gain = min(times[:2])/times[2]
        n = int(join['bank'])
        emit('T8',label+' '+str(n),cost,pairs=n*(n-1)//2,Q=join['Q'],K=join['K'],
             second=pair['second'],pair_ms=times[0],tight_ms=times[1],join_ms=times[2],gain=gain)
        if m:
            fields += [join['Q']+' / '+join['K']]+[f'{z:,.2f}' for z in times]+[f'{gain:.2f}']
    check('tables/table8.tex',label+' &',fields)

cap = 'directory/results/capacity.csv'
service = 'directory/results/summary.csv'
c = {(r['case'],r['mode'],r['field']):float(r['median']) for r in rows(service)}
for row in rows(cap):
    g = row['case']
    label = {'amazon5':'Amazon 5', 'dblp10':'DBLP 10', 'pokec8':'Pokec 8', 'pokec24':'Pokec 24'}[g]
    sizes = [int(row[k])/2**20 for k in ('old','compact')]
    ratio = sizes[0]/sizes[1]
    percent = 100*int(row['live'])/int(row['m'])
    emit('T5b',label,cap,live=row['live'],bank=row['m'],effective_pct=percent,
         standard_MiB=sizes[0],direct_MiB=sizes[1],ratio=ratio,saving_pct=100*(1-1/ratio))
    for i,m in enumerate(['standard','direct']):
        vals = {k:c[g,m,k] for k in ('open_ms','service_mib','build_ms','wall1','wall2','wall3','wall4')}
        emit('T5b',label+' '+m,service,**vals)
        prefix = label+' &' if not i else next(s.split(' &')[0] for s in (root/'tables/table5.tex').read_text().splitlines() if f'{ratio:.2f}' in s and ' & &' in s)
        text = (root/'tables/table5.tex').read_text().partition('(b) Standard')[2].partition('(c) C vs.')[0]
        line, = [s for s in text.splitlines() if s.startswith(prefix)]
        for tok in [f'{percent:.2f}' if not i else f'{ratio:.2f}',f'{sizes[i]:.2f}',format(vals['wall1'],',.1f'),format(vals['wall4']/1000,'.3f')]:
            assert tok in line,(label, tok, line)
    emit('7.1',label,service,**{name+'_reduction_pct':100*(1-c[g,'direct',name]/c[g,'standard',name])
         for name in ('wall1','wall4','open_ms','service_mib')})

gs = 'experiments/gs/results/summary.json'
points = json.loads((root/gs).read_text())['points']
requests = 0
for g, info in points.items():
    label = {'amazon':'Amazon 5','dblp':'DBLP 10','pokec':'Pokec 24'}[g]
    a,b = info['planC'],info['callback']
    q = sum(int(info['gate'][field]) for field in ['aa','as','ss'])
    assert q==2048
    requests += q
    startup = [info['build']['wall_ms'][0],a['init_ms'][0],b['precore_ms'][0],b['init_ms'][0]]
    latency = [x['total'+k+'_us'][0] for x in [a,b] for k in ['50','99']]
    gain = [latency[j+2]/latency[j] for j in (0,1)]
    emit('T5c',label,gs,requests=q,C_build_ms=startup[0],C_open_ms=startup[1],GS_core_ms=startup[2],GS_init_ms=startup[3],
         C50_us=latency[0],C99_us=latency[1],GS50_us=latency[2],GS99_us=latency[3],gain50=gain[0],gain99=gain[1],
         premium_ms=sum(startup[:2])-sum(startup[2:]),batch_saving_ms=b['total_ms'][0]-a['total_ms'][0])
    check('tables/table5.tex',label+' & '+format(startup[0],',.2f')+' &',
          [f'{v:,.2f}' for v in startup]+[f'{v:.3f}' for v in latency]+[f'{v:.2f}' for v in gain])
assert requests==6144
equiv = 'experiments/equiv/nested.csv'
for r in rows(equiv):
    n = int(r['equal_exit_distinct_signatures'])
    left = n-int(r['one_more_arc'])
    assert int(r['all_contexts_equivalent'])==0 and left==int(r['requires_at_least_two_more'])
    emit('S4',r['suite'],equiv,class_pairs=n,higher_order=left)
clocks = 'experiments/gate/pokec_cost/comparison.csv'
for row in rows(clocks):
    if row['policy'] in ('Never','Always') and row['metric'] in ('wall','query'):
        emit('S21','Pokec '+row['policy'],clocks,**{row['metric']+'_seconds':float(row['median_ms'])/1000})

ep = 'recursive/results/point-sim-checks.jsonl'
record, = (json.loads(v) for v in (root/ep).read_text().splitlines() if json.loads(v)['graph'] == 'epinions')
size = record['index_bytes']
assert size == 5347687
with (root/'checks/measurements.tsv').open() as stream:
    item, = (r for r in csv.DictReader(stream, delimiter='\t') if r['row_or_operation']=='epinions / index_bytes')
assert int(item['raw'])==size and float(item['scale'])==1/(1<<20)
assert format(size/(1<<20), '.2f')==item['printed']=='5.10'
emit('9.2','Epinions',ep,index_bytes=size,index_MiB=size/(1<<20))

file = root/'checks/current.csv' 
if sys.argv[1:] == ['--write']:
    file.write_bytes(out.getvalue().encode())
else:
    assert file.read_bytes()==out.getvalue().encode()
print('Checked',count,'measurements and derived quantities, including',requests,'requests.')
