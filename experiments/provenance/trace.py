#!/usr/bin/env python3
"""Reconstruct the three clock comparisons from read-only process receipts."""
import argparse,csv,hashlib,io,gzip,json,statistics,zipfile
from decimal import Decimal as D
from pathlib import Path
from itertools import product
from collections import Counter

if not __debug__:raise SystemExit('Verification requires Python assertions. Disable -O.')
SOURCE_DIGEST='766cec879bfbdf2c7e5391f82b6d9a038e20cc40bf4d56647face66c2dd26d1f'
ROOT=Path(__file__).resolve().parent
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--base',type=Path,default=ROOT.parent/'base',help='Project root or artifact ZIP')
p.add_argument('--out',type=Path,default=ROOT/'results')
opts=p.parse_args()
base=opts.base.resolve()
out=opts.out.resolve()
assert not (base==out or base in out.parents)
out.mkdir(parents=True,exist_ok=True)
z=zipfile.ZipFile(base) if base.is_file() else None
files={}
def digest(raw):return hashlib.sha256(raw).hexdigest()
def get(name):
    data=z.read(name) if z else (base/name).read_bytes()
    h=digest(data)
    assert h==manifest[name],name
    files[name]=h
    return data
source=(ROOT/'inputs.sha256').read_bytes()
assert digest(source)==SOURCE_DIGEST
manifest={p.strip():h for h,p in (line.split(maxsplit=1)for line in source.decode().splitlines())}
def parse(s):return json.loads(s,parse_float=D)
def rows(name):
    raw=get(name)
    if name.endswith('.gz'):raw=gzip.decompress(raw)
    for n,l in enumerate(raw.splitlines(),1):
        if l:yield n,parse(l)
def table(name,delimiter=','):
    return list(csv.DictReader(io.StringIO(get(name).decode('utf-8-sig')),delimiter=delimiter))
def val(r):return next(csv.DictReader(io.StringIO(r['stdout'])))
def save(name,data):
    with (out/(name+'.csv')).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in data for k in r)),lineterminator='\n')
        w.writeheader();w.writerows(data)
def asjson(obj):return json.dumps(obj,ensure_ascii=False,separators=(',',':'),default=str)
def close(a,b,tol='0.00000001'):assert abs(D(a)-D(b))<D(tol),(a,b)
def med(records,metric):return statistics.median(r[metric]for r in records)
def central(records,metric):
    a=sorted(records,key=lambda r:r[metric])
    return a[(len(a)-1)//2:1+len(a)//2]
def cmean(R,k):return statistics.mean(r[k]for r in R)
def rounded(x):return round(x,6)
def singleton(iterable):
    vals=list(iterable);assert len(vals)==1,vals
    return vals[0]
def scan_driver(name,signatures):
    source=get(name).decode()
    for s in signatures:assert s in source,(name,s)
clocks=[]; breakdown=[]; delta=[]; pair_rows=[]; jackknife=[]
def reduce_group(test,name,R,parts,more=()):
    assert len({r['run']for r in R})==len(R)
    for r in R:close(sum(r[k] for k in parts),r['wall'])
    center=central(R,'wall')
    assert cmean(center,'wall')==med(R,'wall')
    for k in [*parts,*more,'wall']:
        v=[r[k] for r in R]
        clocks.append(dict(test=test,method=name,metric=k,n=len(R),median_ms=med(R,k),
            min_ms=min(v),max_ms=max(v),mean_ms=cmean(R,k),median_lines='|'.join(str(i['line'])for i in central(R,k))))
    detail={k:cmean(center,k) for k in parts}
    detail.update(wall=cmean(center,'wall'))
    for k,v in detail.items():breakdown.append(dict(test=test,method=name,lines='|'.join(str(i['line'])for i in center),
        metric=k,ms=v,share_pct=rounded(v/detail['wall']*100)))
    return detail
def contrast(test,n1,n2,d1,d2):
    for k in d1:
        delta.append(dict(test=test,from_method=n1,to_method=n2,clock=k,before=d1[k],after=d2[k],after_minus_before_ms=d2[k]-d1[k]))
def paired(test,n1,X,n2,Y,metrics):
    x={r['run']:r for r in X};y={r['run']:r for r in Y}
    assert x.keys()==y.keys()
    for k in metrics:
        for i in x:
            a,b=x[i],y[i]
            pair_rows.append(dict(test=test,clock=k,run=i,from_method=n1,to_method=n2,from_line=a['line'],to_line=b['line'],
                before_ms=a[k],after_ms=b[k],after_minus_before_ms=b[k]-a[k],after_over_before=rounded(b[k]/a[k])))
        for i in [None,*x]:
            nx=[v for j,v in x.items() if j!=i];ny=[v for j,v in y.items() if j!=i]
            bs=[y[j][k]-x[j][k]for j in x if i!=j]
            jackknife.append(dict(test=test,clock=k,from_method=n1,to_method=n2,omit_run='none' if i is None else i,
                 retained=len(nx),after_over_before_medians=rounded(med(ny,k)/med(nx,k)),
                 paired_median_ratio=rounded(statistics.median(y[j][k]/x[j][k]for j in x if i!=j)),
                 paired_median_change_ms=statistics.median(bs),after_wins=sum(v<0 for v in bs)))
# Receipt and driver identities, checked against the shipped manifest.
origin={i['location']:i for i in table('provenance/record-identities.tsv','\t')}
record_files=['recursive/results/ablation.jsonl','recursive/results/residual.jsonl','residual/guarded_results/jobs.jsonl.gz','validation/results/raw/D2.jsonl']
for f in record_files:assert origin[f]['input_sha256']==origin[f]['distributed_sha256']==digest(get(f))
R='recursive/'
for file,sig in [('scripts/ablation.py',['7117','unit.w','signature-instrument']),('scripts/residual_bench.py',['180','7200']),('scripts/common.py',['os.wait4','perf_counter_ns()']),('scripts/build.py',['-std=c++20','-DNDEBUG']),('src/ablate.cpp',['mode!="NONE"','mode=="BIT"','end-compiled']),('src/engine.cpp',['auto f=b.build(w,mode)','now()-start']),('src/pairs.hpp',['only_empty_scar=false','classes.try_emplace','quiet_group','stats.groups=index.single.size()','implicit=(mode=="IMPLICIT"']),('src/view.hpp',['compile_sim']),('scripts/analyze.py',["r.get('rep',1)==0",'signature-instrument'])]:
    scan_driver(R+file,sig)
env=parse(get(R+'results/environment.json'))
assert '8573C' in env['cpu']
graph=parse(get(R+'results/pokec-graph.json'));inp=parse(get(R+'results/pokec-input-sha256.json'))
assert graph['directed_arcs']==30622564 and graph['n']==1632803 and graph['outdegree_cut']==8
assert inp['graph.db']=='f0cee7b1de150c9e39514af260d105896fd424ebd51fbd2f2089d902e57be165'
assert inp['unit.w']=='01a3e3283992c2261875fce008acec05b44154d676dc96f62c09d52212920c49'
T='directed_pokec'
A={}
def pok(r):return r['graph']=='pokec' and r['view']=='nested' and r.get('bank','')in ('','unit')
for ix,f in enumerate(record_files[:2]):
    for line,r in rows(f):
        if not pok(r) or r['mode'] not in ['SAFE','BIT','NONE','IMPLICIT'] or r['rep']==0:continue
        v=val(r)
        assert r['exit']==0 and r['stderr']=='' and r['as_limit_mib']==7200 and r['cpu']==4
        assert r['cpu_limit_s']==180*ix
        assert (r['cmd'][0],r['cmd'][1],r['cmd'][2])==('work/bin/'+('engine' if ix else 'ablate'),r['mode'],'work/data/pokec/graph.db')
        assert 'work/data/pokec/unit.w' in r['cmd']
        if ix==0:assert r['cmd'][-3:]==['-','0','-']
        else:assert r['cmd'][5:7]==['-','-']
        assert [int(v[k])for k in 'base_rows witnesses keys replays rows fingerprint'.split()]==[2214247,46943988,411819,411819,823054,9510403464298814077]
        if not ix:assert v['active_inputs']==v['active_classes']=='510665'
        if r['mode'] in ('SAFE','BIT'):assert int(v['scar_nonempty'])==4788
        if ix:assert v['groups']=='1130573' and v['active_scar_profiles']=='4788' and v['grouped_members']=='0'
        x=dict(source=f,line=line,method=r['mode'],run=r['rep'],order=r['order'],cpu=r['cpu'],cap_s=r['cpu_limit_s'],cmd=asjson(r['cmd']),
            user=D(r['utime'])*1000,system=D(r['stime'])*1000,rss_kib=r['rss_kib'],wall=D(r['wall_ns'])/10**6)
        for k in ['load','compile','query','profile','join','replay']:
            key='group'if ix and k=='profile'else k
            x[k]=D(v[key+'_ns'])/10**6
        x['profile_join_replay']=x['profile']+x['join']+x['replay']
        x['pre_query']=x['load']+x['compile']
        x['other_query']=x['query']-x['profile_join_replay']
        x['outside']=x['wall']-x['query']-x['pre_query']
        x['cpu_gap']=x['wall']-x['user']-x['system']
        x['fingerprint']=v['fingerprint']
        for k in ['active_inputs','active_classes','scar_nonempty','groups','active_scar_profiles','grouped_members','base_rows','witnesses','keys','replays','rows']:
            x[k]=v.get(k,'')
        A.setdefault(r['mode'],[]).append(x)
save('directed',sorted([x for rr in A.values() for x in rr],key=lambda x:(x['source'],x['line'])))
AC={}
for name,runs in A.items():
    assert len(runs)==3 and {x['run']for x in runs}=={1,2,3}
    AC[name]=reduce_group(T,name,runs,['load','compile','query','outside'],['profile','join','replay','other_query','profile_join_replay','pre_query','user','system','cpu_gap'])
    key='innovation' if name=='IMPLICIT'else 'ablation'
    target=singleton(v for v in table(R+'results/'+key+'-summary.csv')if pok(v) and v['mode']==name)
    for k in ['load','compile','query','wall']:close(med(runs,k),target[k+'_ms'])
    close(max(v['rss_kib']for v in runs)/1024,target['peak_mib'])
for m in ['BIT','SAFE','NONE']:contrast(T,'IMPLICIT',m,AC['IMPLICIT'],AC[m])
for n1,n2 in [('SAFE','BIT'),('SAFE','NONE'),('BIT','NONE')]:
    contrast(T,n1,n2,AC[n1],AC[n2]);paired(T,n1,A[n1],n2,A[n2],['wall','query','profile_join_replay','pre_query'])
checks=[(i,r)for f in ['ablation-errors','residual-checks']for i,r in rows(R+'results/'+f+'.jsonl')if pok(r)and r['mode']in A]
assert len(checks)==4 and len({r['sha256']for i,r in checks})==1
inst=[]
for i,r in rows(R+'results/signature-instrument.jsonl'):
    if pok(r)and r['mode']in ('BIT','SAFE'):
        assert r['cmd'][-2]=='1'
        v=val(r)
        inst.append(dict(line=i,method=r['mode'],run=r['rep'],scar_ms=D(v['scar_ns'])/10**6,map_ms=D(v['map_ns'])/10**6,bytes=int(v['scar_bytes'])))
save('instrument',inst)
assert len(inst)==6
assert all(z.get('wrong_rows',0)==0 and z.get('oracle_sha256',z['sha256'])==z['sha256'] for i,z in checks)
save('directed_export',[dict(source='residual-checks'if r['mode']=='IMPLICIT'else 'ablation-errors',line=i,method=r['mode'],sha256=r['sha256'])for i,r in checks])

for mode in ('SAFE','BIT'):
    subset=[t for t in inst if t['method']==mode]
    target=singleton(v for v in table(R+'results/ablation-summary.csv')if pok(v) and v['mode']==mode)
    for k in ('scar_ms','map_ms'):close(med(subset,k),target[k])
    close(med(subset,'bytes'),target['scar_bytes'])
    assert med(subset,'bytes')==(12275112 if mode=='SAFE' else 0)
for label,mode,source in [('IMPLICIT','IMPLICIT','residual'),('IMPLICIT0','NONE','ablation')]:
    r=singleton(i for i in table(R+'results/main-summary.csv') if pok(i)and i['mode']==label)
    assert r['source']==source
    close(med(A[mode],'wall'),r['wall_ms'])


# A/B. Keep timed jobs separate from independent materialization checks.
T='pokec8_65536'
P='residual/'
src=parse(get('provenance/distributed-drivers.json'))
env2=parse(get(P+'guarded_results/environment.json'))
assert '9V74' in env2['model'] and env2['cpu']==3 and env2['warm_cache'] and env2['seed']==71
for file,h in env2['source_sha256'].items():
    assert h==src[P+file]['measured'] and digest(get(P+file))==src[P+file]['distributed']
scan_driver(P+'run_pairs.py',['idx+j','timing','paired timings'])
scan_driver(P+'measure.cpp',['fork()','wait4(','- before'])
scan_driver(P+'residual_guarded.cpp',['std::shuffle','const double selected','queried-profiled','end-queried'])
scan_driver(P+'pinned/paircore_implicit.cpp',['std::shuffle','const double selected','finalized-st+selected-load'])
node=parse(get(P+'guarded_results/nodes.json'))['pokec_k8_b65536']
assert node['corepair']==node['residual'] and node['residual']['rows']==980916
AB={'A':[],'B':[]}
stages='load core selection profile query result_finalize'.split()
for line,r in rows(record_files[2]):
    if r['cell']!='pokec_k8_b65536' or r['stage']!='timing':continue
    v=val(r);m=r['monitor']
    assert r['returncode']==m['raw_wait_status']==0 and r['stderr']==''
    assert [int(v[k])for k in ['seed','core_v','core_e','bank','extra','synergy_pairs','answer_fingerprint']]==[71,980916,20181409,65536,14,11,4957506122075418405]
    plan={'corepair':'B','residual':'A'}[r['method']]
    if plan=='A':
        assert [int(v[k])for k in 'active_first active_candidates new_tight_rows new_tight_csr_union_arcs residual_classes residual_peel_arcs silent_star_replays'.split()]==[1028,1,220,1984,4,61,7]
    else:assert [int(v[k])for k in 'joint_replays silent_star_count'.split()]==[11,7]
    x=dict(source=record_files[2],line=line,run=r['trial'],order=r['position'],method=plan,started_unix_ns=r['started_unix_ns'],
         user=m['user_cpu_s']*1000,system=m['system_cpu_s']*1000,wall=m['wall_s']*1000,rss_kib=m['peak_rss_kib'])
    x.update({k:D(v[k+'_s'])*1000 for k in stages+['all_in']})
    x['setup']=x['load']+x['core']+x['selection']
    x['kernel']=x['profile']+x['query']
    x['tail']=x['wall']-x['all_in']
    x['precision_gap']=x['all_in']-sum(x[k]for k in stages)
    assert abs(x['precision_gap'])<D('0.012')
    x['outside']=x['tail']+x['precision_gap']
    x['cpu_gap']=x['wall']-x['user']-x['system']
    x['fingerprint']=v['answer_fingerprint']
    for k in 'active_first active_candidates new_tight_rows new_tight_csr_union_arcs residual_classes residual_peel_arcs silent_star_replays joint_replays silent_star_count synergy_pairs extra'.split():
        x[k]=v.get(k,'')
    AB[plan].append(x)
save('core',sorted(AB['A']+AB['B'],key=lambda x:x['line']))
BC={}
for name,runs in AB.items():
    assert {x['run']for x in runs}==set(range(1,7))
    assert all(r['order']==1+int((r['run']%2==0)==(name=='A'))for r in runs)
    BC[name]=reduce_group(T,name,runs,stages+['outside'],['kernel','setup','all_in','tail','precision_gap','user','system','cpu_gap'])
    target=singleton(v for v in table(P+'summary.csv') if (v['variant'],v['graph'],v['k'],v['requested_bank'],v['method'])==
                     ('guarded','pokec','8','65536','residual' if name=='A' else 'corepair'))
    for k in ['profile','query','kernel','wall','all_in']:close(med(runs,k),D(target[k+'_s_median'])*1000)
    assert target['full_csv_sha256']==node['corepair']['sha256']
cp=singleton(v for v in table(P+'comparisons.csv') if (v['variant'],v['graph'],v['k'],v['requested_bank'])==('guarded','pokec','8','65536'))
for k in ['wall','query','kernel','all_in']:
    close(med(AB['A'],k)/med(AB['B'],k),cp['rca_over_cp_'+k+'_s'])
    assert int(cp['cp_faster_pairs_'+k+'_s'])==sum(a[k]>b[k]for a,b in zip(AB['A'],AB['B']))
contrast(T,'B','A',BC['B'],BC['A'])
paired(T,'B',AB['B'],'A',AB['A'],['wall','kernel','setup','query','load','core','selection','profile','result_finalize','outside'])
# Independent reconstruction of the four matched F/S contexts on the same 1,024-edge bank.
T='dblp10_focus'
V='validation/'
scan_driver('EXHIBITS.md',['§4.3 · Intel Xeon Platinum 8573C'])
scan_driver(V+'scripts/build.sh',['-DFOCAL','-std=c++20 -O3'])
scan_driver(V+'scripts/decouple.py',['62819','-1,5','taskset','time.perf_counter()'])
scan_driver(V+'src/focal.inc',['z.size()<1024','g.degree(v)==k+1','g.degree(x.v)>k'])
scan_driver(V+'src/decouple.cpp',['cert=rule=="X"','star=wedge&&rule!="F"','if(cert){','out.query=end-ready','out.prep=ready-prof','ss(stars[v],star)'])
fields='n m size active groups profiles aa as ss scheduled acted AA AS SS Q rows arcs represented total digest bank_hash prefix compile profile prep joint finish internal rss_kib'.split()
scan_driver(V+'scripts/dec_stats.py',[' '.join(fields)])
DB={}; pos=Counter()
for line,r in rows(record_files[3]):
    if (r['g'],r['k'],r['bank'])!=('dblp',10,'focus'):continue
    assert r['status']==0 and r['cmd'].startswith('taskset -c 2')
    if r['rep']=='ref':
        ref=list(map(int,r['stdout'].split(',')))
        assert ref==[17097666133739610501,5219,132,17227042751110833169]
        continue
    pos[r['block']]+=1
    if r['rule'] not in ('F','S'):continue
    vals=r['stdout'].split(',');assert len(vals)==len(fields)
    x=dict(source=record_files[3],line=line,run=r['block'],order=pos[r['block']],method=r['rule'],rep=r['rep'],exe=r['exe'],cmd=r['cmd'],
           cpu=r['cpu_ms'],wall=r['wall_ms'])
    x.update(zip(fields,[int(s)if i<21 or i==28 else D(s)for i,s in enumerate(vals)]))
    assert [x['digest'],x['Q'],x['bank_hash']]==[ref[0],ref[1],ref[3]]
    assert [x[k]for k in 'n m size active AA AS SS represented total'.split()]==[17849,180276,1024,0,0,0,5219,5219,15162]
    assert x['scheduled']==x['ss']==(5219 if r['rule']=='F' else 132)
    x['service']=sum(x[k]for k in ['profile','prep','joint','finish'])
    x['internal_other']=x['internal']-x['prefix']-x['compile']-x['service']
    x['outer']=x['wall']-x['internal']
    x['cpu_gap']=x['wall']-x['cpu']
    DB.setdefault((r['rep'],r['exe'],r['rule']),[]).append(x)
assert len(pos)==5 and all(k==24 for k in pos.values())
save('focus',sorted([x for rr in DB.values()for x in rr],key=lambda x:x['line']))
DC={};parts=['prefix','compile','profile','prep','joint','finish','internal_other','outer']
for (rep,exe,name),runs in DB.items():
    assert {x['run']for x in runs}==set(range(5))
    target=singleton(v for v in table(V+'results/processed/D_cells.csv') if (v['case'],v['rep'],v['exe'],v['rule'])==(T,rep,exe,name))
    for k in ['wall','prefix','profile','prep','joint','finish','service','internal','cpu']:close(med(runs,k),target[k])
    if rep+exe=='CJ':
        DC[name]=reduce_group(T,name,runs,parts,['service','internal','cpu','cpu_gap'])
        assert { (x['rows'],x['arcs'])for x in runs }==({(15162,164279)} if name=='F' else {(532,5710)})
contrast(T,'F','S',DC['F'],DC['S'])
paired(T,'F',DB['C','J','F'],'S',DB['C','J','S'],['wall','prefix','profile','prep','joint','finish','service','outer'])
ctx=[]
for rep,exe in product('CW','JE'):
    x,y=DB[rep,exe,'F'],DB[rep,exe,'S']
    target=singleton(v for v in table(V+'results/processed/D_contrasts.csv') if (v['case'],v['rep'],v['exe'],v['from_rule'],v['to_rule'])==(T,rep,exe,'F','S'))
    for k in ['wall','joint','service']:
        ratio=med(x,k)/med(y,k)
        wins=sum(i[k]>j[k] for i,j in zip(x,y))
        close(ratio,target[k+'_median_ratio'])
        assert int(target[k+'_wins'])==wins
        ctx.append(dict(rep=rep,exe=exe,metric=k,F_median_ms=med(x,k),S_median_ms=med(y,k),F_over_S=rounded(ratio),S_wins=wins))
save('focus_contexts',ctx)
for name,data in [('clocks',clocks),('wall_components',breakdown),('changes',delta),('pairs',pair_rows),('leave_one_out',jackknife)]:
    save(name,data)
# Connect the measured numbers to printed rounding and evidence IDs.
claims={r['id']:r for r in table('checks/claim-evidence.csv')}
mapping={r['id']:r['local_files'] for r in table('checks/ledger-links.csv')}
id_rows=[]
def capture(i,quantity,value):
    id_rows.append(dict(id=i,quantity=quantity,recorded=claims[i]['value'],recomputed=value,lookup=mapping[i]))
for i,m in [('CP0368','SAFE'),('CP0369','BIT'),('CP0370','NONE'),('CP0378','IMPLICIT'),('CP1024','IMPLICIT')]:
    val_ms=med(A[m],'wall')
    if m in ['SAFE','BIT']:assert claims[i]['value']==format(val_ms,',.0f')
    else:assert claims[i]['value'].split()[0]==format(val_ms/1000,'.2f')
    capture(i,'wall_ms',val_ms)
for i,m in [('CP0906','F'),('CP0907','S')]:
    vals=parse(claims[i]['value'])
    for k,v in zip(['scheduled','wall','acted'],vals):close(med(DB['C','J',m],k),v)
    capture(i,'wall_ms',med(DB['C','J',m],'wall'))
assert format(D(cp['rca_over_cp_kernel_s']),'.2f')+'×' in claims['CP0454']['value']
capture('CP0454','Pokec8_65536_A_over_B_kernel',D(cp['rca_over_cp_kernel_s']))
save('claim_links',id_rows)
save('input_sha256',[dict(path=k,sha256=v)for k,v in sorted(files.items())])
if z:z.close()
print(f'{len(files)} manifest-verified inputs. 12 directed + 12 core + 40 focus timings, 6 instrumented timings.')
print('Directed output digest:',checks[0][1]['sha256'])
print('Core output digest:',node['corepair']['sha256'])
print('DBLP reference keys:',ref)
print('Aggregate, pairing, clock closure and receipt checks passed.')

