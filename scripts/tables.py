"""Reconstruct all value columns of Tables 2–7, 9 and S1 from recorded measurements."""
from zipfile import ZipFile
from pathlib import Path
from tempfile import TemporaryDirectory
import csv,io,hashlib,sys,json,subprocess,unicodedata
B=Path(__file__).resolve().parents[1]
Q=B/'checks'; R=B/'recursive'
z=ZipFile(B/'history/CorePair_PVLDB_Artifact.zip')
def hist(name):return list(csv.DictReader(io.StringIO(z.read('CorePair_PVLDB_Artifact/'+name).decode())))
def rows(p):return list(csv.DictReader(p.open()))
def match(rr,**where):
    a=[v for v in rr if all(str(v[k])==str(w) for k,w in where.items())]
    assert len(a)==1,(where,len(a))
    return a[0]
def integer(v):return f'{int(v):,}'
def clean(s):return unicodedata.normalize('NFKC',s).strip().replace(' ','').replace(r'\%','%').replace('$','').replace(r'\times','×')
proof={}
def emit(t,i,values,source):
    for j,v in enumerate(values,1):proof[t,i,j]=[str(v),source]
cores=[('amazon',5),('astro',10),('dblp',10),('youtube',8),('wiki',10),('pokec',8),('pokec',24)]
for i,(g,k) in enumerate(cores,1):
    f='legacy/results/full_census.csv'
    r=match(hist(f),graph=g,k=k)
    m=int(r['core_edges'])
    assert int(r['pairs'])==m*(m-1)//2
    vals=[integer(r[key]) for key in ['core_vertices','core_edges','pairs','interacting_pairs','excess','hidden_vertices']]
    vals+=[f"{100*int(r[x])/int(r[y]):.2f}" for x,y in [('hidden_mass','excess'),('propagated_hidden','hidden_mass')]]
    emit(2,i,vals,f+' / '+g+' '+str(k))
    f='residual/comparisons.csv'
    s=match(rows(B/f),variant='guarded',graph=g,k=k,requested_bank=0)
    assert s['trials']=='6' and int(s['actual_bank'])==m
    def ms(v):
        v=float(v)*1000
        return f'{v:.1f}' if v>=10 else f'{v:.2f}'
    emit(3,i,[ms(s[p+'_kernel_s']) for p in ['rca','cp']]+[f"{float(s['rca_over_cp_'+v]):.2f}" for v in ['wall_s','rss_mib']],f+' / guarded / bank 0 / '+g+' '+str(k))
f='scale/raw/capacity_claims.csv'
cs=[]
for g in ['livejournal','orkut']:
    r=match(hist(f),dataset=g,k=8)
    trials=[hist('scale/raw/'+g+f'.k8.timing{i}.csv')[0] for i in (1,2,3)]
    assert len(set(t['synergy_pairs'] for t in trials))==1
    vals=[integer(r[k]) for k in ['input_vertices','input_edges','core_vertices','core_edges']]
    vals+=[f"{int(r['core_pair_space'])/1e12:,.2f}",integer(trials[0]['synergy_pairs'])]
    vals+=[integer(r[k]) for k in ['additional_loss','hidden_vertices','direct_hidden','propagated_hidden','logical_posts','stored_posts','csr_probe_arcs']]
    vals+=[f"{float(r[k]):.3f}" for k in ['median_all_in_s','median_profile_query_s']]+[f"{int(r['median_peak_rss_bytes'])/2**30:.3f}"]
    cs.append(vals)
for i,x in enumerate(zip(*cs),1):emit(4,i,x,f if i!=6 else 'scale/raw/*.k8.timing{1,2,3}.csv / synergy_pairs')
with TemporaryDirectory() as td:
    for tab,n in enumerate(['point_table','mixed_table','bank_table','protection_table'],5):
        dest=Path(td)/(n+'.tex')
        f=B/('paper/'+n+'.py')
        subprocess.run([sys.executable,'-B',str(f),'--out',str(dest)],check=True)
        s=dest.read_text().split(r'\midrule',1)[1]
        for i,line in enumerate([l for l in s.splitlines() if '&' in l and r'\\' in l],1):
            pieces=line.strip().rstrip(chr(92)).split('&')
            emit(tab,i,[clean(v) for v in pieces[1:]],str(f.relative_to(B))+' / '+pieces[0].strip())
a=rows(R/'results/ablation-summary.csv')
source=json.loads((R/'scripts/sources.json').read_text())
for i,g in enumerate(['alpha','otc','epinions','pokec'],1):
    if g in ['alpha','otc']:
        m={'alpha':24186,'otc':35592}[g]
        assert hashlib.sha256(b'\x01\x00\x00\x00'*m).hexdigest()==source[g]['derived']['unit.w']
        src='scripts/sources.json / unit.w digest'
    elif g=='pokec':
        m=json.loads((R/'results/pokec-graph.json').read_text())['directed_arcs']
        src='results/pokec-graph.json'
    else:
        m=int(match(rows(R/'results/density-summary.csv'),graph=g,bank=840799,mode='IMPLICIT')['total'])
        src='results/density-summary.csv'
    safe=match(a,graph=g,view='nested',mode='SAFE')
    emit(9,i,[integer(m)]+[integer(match(a,graph=g,mode='NAIVE',view=v)['wrong_rows']) for v in ['nested','outcycle' if g=='pokec' else 'alt']]+[integer(safe['active_classes']),f"{float(safe['active_compression_pct']):.2f}%"],'results/ablation-summary.csv / '+g)
    proof[9,i,1][1]=src+' / '+g
checks=list(csv.DictReader((Q/'table-cells.tsv').open(),delimiter='\t'))
assert len(checks)==len(proof)==284,(len(proof),len(checks))
with io.StringIO() as f:
    w=csv.writer(f,delimiter='\t');w.writerow(['table','row','column','key','printed','reconstructed','data_source'])
    for r in checks:
        k=({'S1':7,'7':8,'9':9}.get(r['table'],r['table']),int(r['row']),int(r['value_column']))
        k=tuple(map(int,k))
        u,source=proof.pop(k)
        assert u==r['value'],(k,u,r['value'],source)
        w.writerow([r["table"],*k[1:],r['row_id'],r['value'],u,source])
    assert f.getvalue().replace('\r\n','\n')==(Q/'table-source-checks.tsv').read_text()
assert not proof
print('Tables 2–7, 9 and S1 verified against recorded data. Matched value cells:',len(checks))
