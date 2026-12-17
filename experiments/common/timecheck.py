"""Join accepted fresh-process trials and check their observable scheduling intervals."""
import json,sys,csv,os,statistics,hashlib
from pathlib import Path as P
from collections import Counter
root=P(__file__).resolve().parents[1];os.chdir(root)
def load(path):return list(map(json.loads,open(path)))
out=[];skipped=[]
def place(file,line,group,a,b,dt,name,scope='clock'):
 assert dt>0 and (a=='' or b>=a)
 out.append(dict(group=group,source=str(file),line=line,route=name,begin_ns=a,end_ns=b,time_basis=scope,elapsed_ns=dt))
for f in [P('truss/logs/'+t+'.jsonl')for t in ['measure','profile','small']]:
 for i,r in enumerate(load(f),1):
  assert r['status']=='ok' and r['end_ns']>=r['epoch_ns']
  place(f,i,'truss-'+f.stem,r['epoch_ns'],r['end_ns'],round(r['wall_ms']*1e6),r['mode'])
for sub in ['','fast','blocks']:
 for f in sorted((P('cut/logs')/sub).glob('*-*.jsonl')):
  rec=load(f);check=rec[0];assert check['status']=='byte-identical'
  for i,r in enumerate(rec[1:],2):
   assert r['epoch_ns']>=check['end_ns']
   assert r['sha']==check['expected']['0']['sha']
   place(f,i,'cuts-'+(sub or 'stream'),r['epoch_ns'],r['epoch_ns']+r['wall_ns'],r['wall_ns'],r['mode'])
for f in sorted(P('gate').glob('*/*.jsonl')):
 if f.parent.name not in ('logs','cost-logs','early-logs','pokec_cost'):continue
 for i,r in enumerate(load(f),1):
  if r.get('stage')!='timing':continue
  if f.name=='records.jsonl' and f.with_name('retry.jsonl').exists() and r['rep']==3:
   skipped.append([str(f),i]);continue
  start=r['start_utc_ns'];place(f,i,'views-'+f.parent.name,start,start+r['wall_ns'],r['wall_ns'],r['mode'])
for f in P('parallel').glob('v*/*.timed.jsonl'):
 ref={(x['graph'],x['k']):x for x in json.load(open('checks/packed-ledgers.json'))}
 for i,r in enumerate(load(f),1):
  assert r['sha256']==ref[(r['graph'],r['k'])]['ordered_binary_sha256']
  place(f,i,'ancillary',r['start_ns'],r['start_ns']+r['wall_ns'],r['wall_ns'],r['mode']+str(r['threads']))
for f in P('support/logs').glob('*.jsonl'):
 for i,r in enumerate(load(f),1):
  if 'wall_ns' not in r:continue
  place(f,i,'index',r['epoch_ns'],r['end_ns'],r['wall_ns'],r['mode'])
d=P('gs/results')
tracker={(x['file'],x['line']):x for x in load(d/'timing-boundaries.jsonl')}
for f in sorted(d.glob('*.*.jsonl')):
 if '.points.' not in f.name and '.bank.' not in f.name: continue
 for i,r in enumerate(load(f),1):
  if 'wall_ns' not in r:continue
  q=tracker.get((f.name,i));dt=r['wall_ns']
  if q:assert q['wall_ns']==dt
  place(f,i,'gs-points' if 'points' in f.name else 'gs-bank',q['open_notice_ns'] if q else '',q['write_notice_ns'] if q else '',dt,r.get('operation',r.get('route')),'notice' if q else 'elapsed only')
f=d/'passive/invocations.jsonl'
for i,r in enumerate(load(f),1):
 if not r['check']:place(f,i,'gs-passive',r['begin_ns'],r['end_ns'],r['wall_ns'],r['args'][0].split('/')[-1])
out.sort(key=lambda r:(r['begin_ns'] or 0,r['source'],r['line']))
with open('checks/windows.csv','w',newline='') as f:
 t=csv.DictWriter(f,fieldnames=out[0],lineterminator='\n');t.writeheader();t.writerows(out)
overlaps=[]
for use in [('clock',),('clock','notice')]:
 records=[x for x in out if x['time_basis'] in use]
 overlaps.append([(str(a['source']),a['line'],str(b['source']),b['line'],a['end_ns']-b['begin_ns']) for a,b in zip(records,records[1:]) if a['end_ns']>b['begin_ns']])
g=[r for p in sorted(P('checks/guard').glob('*.jsonl')) for r in load(p)]
h=[r for r in g if r.get('method')=='session']
allrows=Counter(x['group'] for x in out)
s=dict(records=len(out),by_group=dict(sorted(allrows.items())),clock_types=dict(Counter(x['time_basis'] for x in out)),incomplete=skipped,intersection_clock=overlaps[0],intersection_with_notices=overlaps[1],guards=len(g),session_guards=len(h),guard_nonzero=[[r['label'],r['exit'],r['stop']]for r in g if r['exit']],host_kib=g[0]['total_kib'],min_available_kib=min(r['min_available_kib'] for r in g),max_session_sample_kib=max(r['max_sampled_tree_kib'] for r in h),max_child_kib=max(r['max_child_rss_kib']for r in g),max_session_over_initial=max(r['max_sampled_tree_kib']/r['start_free_kib'] for r in h),min_available_complete_kib=min(r['min_available_kib'] for r in g if not r['exit']))
print(s)
P('checks/observations.json').write_text(json.dumps(s,indent=2)+'\n')
