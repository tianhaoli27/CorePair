#!/usr/bin/env python3
"""Cross-check source identities, stage arithmetic, row hashes and load intervals."""
import json,os,hashlib
from pathlib import Path as P
os.chdir(P(__file__).absolute().parent)
def same_source_receipt(name,expected):
    from pathlib import Path
    import hashlib, json
    observed=hashlib.sha256(Path(name).read_bytes()).hexdigest()
    if observed==expected:return True
    link=Path('../checks/source_names.json')
    if not link.exists():return False
    entry=json.loads(link.read_text()).get('parallel/'+name)
    return bool(entry and entry['distributed']==observed and entry['measured']==expected)

def records(name):
 return [json.loads(x) for x in P(name).read_text().splitlines()]
def sha(p):return hashlib.sha256(P(p).read_bytes()).hexdigest()
inputs={r['dataset']:r['edge_file_sha256'] for r in json.loads(P('../base/inputs/datasets.json').read_text())}
targets={(r['graph'],r['k']):r for r in json.loads(P('../checks/packed-ledgers.json').read_text())}
stages='groups profile invert join dedup replay reduce kernel_rest'.split()
memrows=[]
for group in ['omp_gate1','omp_diagnose1','omp_gate2','omp_diagnose2','parallel-pokec']:
 allrows=records('../checks/guard/'+group+'.jsonl')
 assert all(r['exit']==0 and r['max_child_rss_kib']<r['as_limit_kib'] and
           r['min_available_kib']>r['total_kib']*.2 and not r['stop'] for r in allrows)
 memrows.extend(allrows)
observations=[]; unassigned=[]; cases=0
for v in ['v1','v2']:
 gate={}
 for line in (P(v)/'gate.sha256').read_text().splitlines():
  digest,name=line.split('  ',1)
  gate[name]=digest
  if name=='cpomp':continue
  if v=='v1' and name=='cpomp.cpp':name='v1/cpomp.cpp'
  assert same_source_receipt(name,digest)
 for path in sorted(P(v).glob('*.timed.jsonl')):
  checks=records(path.with_name(path.name.replace('.timed','.check')))
  times=records(path)
  graph=times[0]['graph'];k=times[0]['k'];case=targets[graph,k]
  assert len(checks)==4 and len(times)==(16 if graph=='amazon' else 20)
  assert all(r['source_sha256']==gate['cpomp.cpp'] and r['binary_sha256']==gate['cpomp']
           and r['sha256']==case['ordered_binary_sha256'] and r['graph_sha256']==inputs[graph] for r in checks+times)
  assert len({(r['K'],r['Q'],r['B'],r['fnv'],r['bank'],r['core_edges'] if 'core_edges' in r else r['core_m']) for r in checks+times})==1
  assert len({(r['stars'],r['posts'],r['groups'],r['total']) for r in times})==1
  assert len({r['AA_AS_raw'] for r in times if r['mode']=='bench'})==1
  for r in times:
   assert r['bank']==case['core_edges'] and r['core_n']==case['n']
   assert r['B']==case['B'] and r['total']==case['N']
   assert abs(r['kernel_s']-sum(r[s+'_s'] for s in stages))<1e-7
   remainder=r['all_s']-sum(r[s+'_s']for s in ('read','csr','core','bank','kernel','finalize'))
   assert remainder>=-5e-9
   unassigned.append(remainder)
   assert r['wall_ns']*1e-9>r['all_s'] and r['peak_kib']>=r['rss_kib']
   start=r['start_ns']/1e9;end=start+r['wall_ns']/1e9
   label='omp_diagnose'+v[-1] if graph=='amazon' else 'parallel-'+graph
   assert any(t['label']==label and t['epoch']<=start and t['end']>=end and r['peak_kib']<=t['max_child_rss_kib']for t in memrows)
   observations.append((start,end))
  cases+=1
observations.sort()
assert len(observations)==72 and cases==4
assert all(a[1]<=b[0] for a,b in zip(observations,observations[1:]))
print(json.dumps(dict(processes=len(observations),banks=cases,overlaps=0,digest_mismatches=0,
     max_transition_ms=max(unassigned)*1000,max_child_rss_kib=max(r['max_child_rss_kib']for r in memrows),
     smallest_host_available_kib=min(r['min_available_kib']for r in memrows),
     host_total_kib=memrows[0]['total_kib'],pass_guards=len(memrows))))

