"""Reduce raw process receipts and per-request observations. Durations are never pooled across machines."""
import argparse,collections,csv,io,json,math,statistics as stat
from pathlib import Path
root=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,default=root/'results');a=p.parse_args()
out=a.out;out.mkdir(exist_ok=True,parents=True);src=root/'results'
def logs(name):
 f=src/(name+'.jsonl')
 return [json.loads(s) for s in f.read_text().splitlines() if s] if f.exists() else []
def write(name,rows):
 if not rows:return
 fields=list(dict.fromkeys(k for r in rows for k in r))
 with (out/(name+'.csv')).open('w',newline='') as f:
  w=csv.DictWriter(f,fields,lineterminator='\n');w.writeheader();w.writerows(rows)
def q(xs,v=.5):
 if not xs:return ''
 return stat.median(xs) if v==.5 else sorted(xs)[math.ceil(len(xs)*v)-1]
def lookup(r):
 if r['exit'] or not r['stdout'].strip():return {}
 return next(csv.DictReader(io.StringIO(r['stdout'])))
def aggregate(name,keys,extra=(),alias=False):
 group=collections.defaultdict(list)
 for r in logs(name):
  if r.get('rep',1)==0:continue
  group[tuple(r[k] for k in keys)].append(r)
 rows=[]
 for t,grouped in sorted(group.items()):
  ok=[r for r in grouped if not r['exit']];res=[lookup(r) for r in ok]
  d=dict(zip(keys,t));d.update(completed=len(ok),attempts=len(grouped),cpu=grouped[0]['cpu'])
  wall=[r['process_wall_ns' if alias else 'wall_ns']/1e6 for r in ok]
  d.update(wall_ms=q(wall),p95_ms=q(wall,.95),min_ms=min(wall,default=''),max_ms=max(wall,default=''),peak_mib=max((r['peak_kib' if alias else 'rss_kib']/1024 for r in grouped),default=''))
  if len(ok)<len(grouped):
   fails=[r for r in grouped if r['exit']]
   d.update(exit_codes='|'.join(str(r['exit']) for r in fails),censor_wall_ms=q([r['wall_ns']/1e6 for r in fails]),cpu_limit_s=fails[0]['cpu_limit_s'])
  for k in extra:
   data=[int(r[k]) for r in res if r.get(k,'')!='']
   d[k[:-3]+'_ms' if k.endswith('_ns') else k]=q([x/1e6 for x in data] if k.endswith('_ns') else data)
  rows.append(d)
 return rows
base='load_ns compile_ns query_ns replays rows'.split()
ab=aggregate('ablation',['graph','view','mode'],base+'profile_ns join_ns replay_ns active_inputs active_classes scar_nonempty keys base_rows witnesses'.split())
inst={(r['graph'],r['view'],r['mode']):r for r in aggregate('signature-instrument',['graph','view','mode'],['scar_ns','map_ns','scar_bytes','scar_ids','temp_bytes'])}
errors={(r['graph'],r['view'],r['mode']):r for r in logs('ablation-errors')}
for r in ab:
 k=(r['graph'],r['view'],r['mode']);i=inst.get(k,{});err=errors.get(k,{})
 for col in ['scar_ms','map_ms','scar_bytes','scar_ids','temp_bytes']:r[col]=i.get(col,'')
 for col in ['wrong_rows','missing','spurious','abs_max','rel_max_nonzero','zero_denominator']:r[col]=err.get(col,'')
 ref=next((v for v in ab if v['graph']==k[0] and v['view']==k[1] and v['mode']=='NONE'),None)
 if ref and r['active_inputs']:
  r['active_compression_pct']=100*(1-r['active_classes']/r['active_inputs'])
  r['replay_reduction_pct']=100*(1-r['replays']/ref['replays']) if ref['replays'] else 0
write('ablation-summary',ab)
density=aggregate('density',['graph','total','bank','mode'],base+['groups','keys','active_inputs','witnesses'])
for r in density:r['density_pct']=100*r['bank']/r['total']
write('density-summary',density)
extra=aggregate('density-extra',['graph','total','bank','mode'],base+['groups','keys','active_inputs','witnesses'])
for r in extra:r['density_pct']=100*r['bank']/r['total']
write('density-extra-summary',extra)
write('innovation-summary',aggregate('residual',['graph','view','bank','mode'],base+['guards','probes','witness_checks','stored_exit_ids']))
write('stress-summary',aggregate('stress',['view','bank','mode'],base+['base_rows','witnesses','groups','relevant','keys']))
write('core-summary',aggregate('core',['graph','k','bank','mode'],base+['build_ns','open_ns','setup_ns','kernel_ns','spectrum_ns','peels','disk_bytes','base_rows']))
write('fan-summary',aggregate('fan',['graph','mode'],base+['witnesses','keys','quiet_pair_tests'],True))
write('path-summary',aggregate('path',['graph','mode'],base+['witnesses','keys']))
groups=collections.defaultdict(list)
for r in logs('sessions'):
 if r['rep'] and not r['exit']:groups[r['graph'],r['mode']].append(r)
rows=[]
for (g,mode),rr in sorted(groups.items()):
 for i in range(16):
  z=[r['responses'][i] for r in rr]
  time=[int(x['at_ns'])/1e6 for x in z]
  rows.append(dict(graph=g,mode=mode,request=i+1,n=len(rr),client_ms=q(time),p95_ms=q(time,.95),query_ms=q([int(x['query_ns'])/1e6 for x in z]),build_ms=q([int(x.get('build_ns',0))/1e6 for x in z]),open_ms=q([int(x.get('open_ns',0))/1e6 for x in z]),compile_ms=q([int(x['compile_ns'])/1e6 for x in z]),wall16_ms=q([r['wall_ns']/1e6 for r in rr]),peak_mib=max(r['rss_kib']/1024 for r in rr)))
write('session-summary',rows)
br=[]
for g in sorted({r['graph'] for r in rows}):
 def series(m):return [r['client_ms'] for r in rows if r['graph']==g and r['mode']==m]
 for mode in ('IMPLICIT','ROLE'):
  aa,bb=series('SAVE-IMPLICIT'),series(mode)
  if not aa or not bb:continue
  wins=[a<b for a,b in zip(aa,bb)]
  br.append(dict(graph=g,baseline=mode,first=next((i+1 for i,x in enumerate(wins) if x),''),stable_q=next((i+1 for i in range(16) if all(wins[i:])),''),prefix16_ratio=bb[-1]/aa[-1]))
write('session-break-even',br)
pr=[]
for protocol,parts,iteration,tag in [('sim',['otc','epinions'],'rep','points-'),('core',['callback','original'],'pass','corepoints-')]:
 for part in parts:
  f=src/(tag+part+'.csv')
  if not f.exists():continue
  bins=collections.defaultdict(list)
  for z in csv.DictReader(f.open()):
   if int(z[iteration])==0:continue
   bins[z['mode'],'all'].append(z)
   if 'stratum' in z:bins[z['mode'],z['stratum']].append(z)
  for (mode,stratum),zz in sorted(bins.items()):
   record=dict(protocol=protocol,graph=part if protocol=='sim' else 'astro',mode=mode,stratum=stratum,n=len(zz))
   for col in ('query_ns','reset_ns','delete_ns','project_ns','init_ns','index_open_ns','inclusive_ns'):
    vals=[(int(z['query_ns'])+int(z['reset_ns']))/1000 if col=='inclusive_ns' else int(z[col])/1000 for z in zz if col=='inclusive_ns' or col in z]
    for name,prob in [('p50',.5),('p99',.99)]:record[col[:-3]+'_'+name+'_us']=q(vals,prob)
   pr.append(record)
write('point-summary',pr)
write('core-h-summary',aggregate('core-h',['graph','k','bank','mode'],base+['build_ns','open_ns','setup_ns','kernel_ns','peels','disk_bytes','base_rows']))
controls=aggregate('main-controls',['graph','view','mode'],base)
width=aggregate('pokec-width',['graph','view','mode'],base+['keys','witness_checks'])
write('pokec-width-summary',width)
main=[dict(r,source='main-controls') for r in controls]
for r in density:
 if r['bank']==r['total']:main.append(dict(r,view='nested',source='density'))
for r in ab:
 if r['graph']=='pokec' and r['mode']=='NONE':
  main.append(dict(r,mode='IMPLICIT0',source='ablation'))
for r in width:main.append(dict(r,source='pokec-width'))
for r in aggregate('residual',['graph','view','bank','mode'],base):
 if r['graph']=='pokec' and r['mode']=='IMPLICIT' and r['bank']=='unit':main.append(dict(r,source='residual'))
for r in aggregate('stress',['graph','view','bank','mode'],base):
 if r['mode']=='ROLE' and r['bank']=='unit':main.append(dict(r,source='stress'))
write('main-summary',main)
stage=[]
for (g,mode),rr in sorted(groups.items()):
 for i in range(16):
  value=[]
  for r in rr:
   x=r['responses'];value.append((int(x[0].get('build_ns',0))+int(x[0].get('open_ns',0))+sum(int(v['query_ns']) for v in x[:i+1]))/1e6)
  stage.append(dict(graph=g,mode=mode,request=i+1,after_compile_ms=q(value),p95_ms=q(value,.95)))
write('session-after-compile',stage)
stageq=[]
for g in ('otc','epinions'):
 for mode in ('IMPLICIT','ROLE'):
  def seq(m):return [r['after_compile_ms'] for r in stage if r['graph']==g and r['mode']==m]
  z=list(zip(seq('SAVE-IMPLICIT'),seq(mode)))
  if len(z)==16:stageq.append(dict(graph=g,baseline=mode,stable_q=next((i+1 for i in range(16) if all(a<b for a,b in z[i:])),'')))
write('session-after-compile-crossing',stageq)
write('guard-summary',aggregate('guard-family',['degree','mode'],base+['guards','probes','keys']))
reader=[]
by_graph=collections.defaultdict(list)
for x in logs('reader'):
 if x['rep'] and not x['exit']:by_graph[x['graph']].append(x)
for g,xx in sorted(by_graph.items()):
 yy=[list(csv.DictReader(io.StringIO(r['stdout']))) for r in xx]
 reader.append(dict(graph=g,completed=len(xx),index_open_ms=q([int(z[0]['open_ns'])/1e6 for z in yy]),query16_ms=q([sum(int(v['query_ns']) for v in z)/1e6 for z in yy]),wall16_ms=q([r['wall_ns']/1e6 for r in xx]),peak_mib=max(r['rss_kib']/1024 for r in xx)))
write('reader-summary',reader)
