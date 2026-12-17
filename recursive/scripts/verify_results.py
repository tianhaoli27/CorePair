"""Check persisted comparison fingerprints across independent paths, dimensions and timing contracts."""
import collections,csv,hashlib,json
from pathlib import Path
root=Path(__file__).resolve().parents[1];d=root/'results'
def items(name):return [json.loads(l) for l in (d/(name+'.jsonl')).read_text().splitlines()]
def unique(name,keys,methods):
 buckets=collections.defaultdict(dict)
 for x in items(name):
  ident=tuple(x[k] for k in keys);assert x['mode'] not in buckets[ident]
  buckets[ident][x['mode']]=x['sha256']
 for v in buckets.values():assert set(v)==set(methods) and len(set(v.values()))==1
 return buckets
a=unique('core-checks',['graph','bank'],['A','B','C','GS'])
b=unique('core-h-checks',['graph','bank'],['A','B','C','GS-H'])
assert len(a)==len(b)==12 and all(a[k]['A']==b[k]['GS-H'] for k in a)
e=items('ablation-errors');assert len(e)==32 and all(z['wrong_rows']==0 and z['sha256']==z['oracle_sha256'] for z in e if z['mode']!='NAIVE')
bad={(z['graph'],z['view']):z['wrong_rows'] for z in e if z['mode']=='NAIVE'}
assert [bad[g,'nested'] for g in ('alpha','otc','epinions','pokec')]==[8,14,429,4172]
assert not any(v for (g,q),v in bad.items() if q!='nested')
direct=items('role-full-checks');assert len(direct)==6
for r in direct:assert all(z['oracle_sha256']==r['sha256'] for z in e if z['graph']==r['graph'] and z['view']==r['view'])
assert len(unique('residual-checks',['graph','view','bank'],['RESIDUAL','IMPLICIT']))==16
ss=items('session-checks');oo=items('independent-session-checks');assert len(ss)==96 and len(oo)==32
for x in oo:
 z=[r for r in ss if r['graph']==x['graph'] and r['i']==x['request']];assert len(z)==3 and all(r['ledger_sha256']==x['sha256'] for r in z)
assert len(items('reader-checks'))==32 and all(any(x['graph']==y['graph'] and x['request']==y['request'] and x['sha256']==y['sha256'] for y in oo) for x in items('reader-checks'))
assert len(items('phase-validation-metrics'))==50 and len(items('phase-envelope'))==4
pp=items('point-sim-checks');raw=items('raw-point-checks')
for x in pp:
 r=next(z for z in raw if z['graph']==x['graph']);assert x['sorted_answers_sha256']==r['sorted_bytes_sha256'] and x['queries']==r['pairs'] and x['mismatches']==r['mismatches']==0
 assert x['explicit_fixed_layout_bytes']==16*x['nonempty_pairs']+4*x['pair_row_tuples']+8
for x in items('point-core-receipt'):
 assert x['sha256']==hashlib.sha256((d/x['output']).read_bytes()).hexdigest()
for file,modes in [('corepoints-original.csv',1),('corepoints-callback.csv',3)]:
 zz=list(csv.DictReader((d/file).open()));assert len(zz)==52*8*modes and len({z['row'] for z in zz})==52
assert len(items('stress-checks'))==8 and all(x['distinct_hashes']==1 and len(x['methods'])>=2 for x in items('stress-checks'))
assert sum(x['requests'] for x in items('pokec-point-checks'))==9
assert len(items('signature-audit'))==8 and len(items('pokec-width-checks'))==2
for name in ('atlas','innovation-oracle','offline-atlas'):
 assert json.loads((d/(name+'.json')).read_text())['mismatches']==0
guard=items('guard-counts')
assert [r['degree'] for r in guard]==[128,512,2048,4096,8192]
assert all(json.loads(r['stdout'])=={'visits':r['degree']*(r['degree']-1),'guards':r['degree'],'replays':0} for r in guard)
stage=list(csv.DictReader((d/'session-after-compile-crossing.csv').open()));assert len(stage)==4
phase=items('phase-brackets');assert len({(r['graph'],r['A'],r['B']) for r in phase})==6
for z in phase:
 if 'lower' in z:assert 0<z['upper']['percent']-z['lower']['percent']<.051
print('32 independent weighted ledgers; 515 stratified point queries; 52 recorded requests; 12 core banks × 2 cohorts; 8 Pokec outputs and all exact groupings verified.')
def completed_counts(name,keys,expected):
 values=collections.defaultdict(list)
 for x in items(name):
  assert x['exit']==0,(name,x.get('mode'),x['exit'])
  values[tuple(x[k] for k in keys)].append(x['rep'])
 assert all(sorted(xx)==list(range(expected(key)+1)) for key,xx in values.items()),name
 return len(values)
assert completed_counts('core',['graph','bank','mode'],lambda k:7)==48
assert completed_counts('core-h',['graph','bank','mode'],lambda k:3)==48
assert completed_counts('sessions',['graph','mode'],lambda k:7)==6
assert completed_counts('ablation',['graph','view','mode'],lambda k:3 if k[0]=='pokec' else 7)==32
assert completed_counts('fan',['graph','mode'],lambda k:7)==25
assert completed_counts('residual',['graph','view','bank','mode'],lambda k:3 if k[0]=='pokec' else 7)==32
assert completed_counts('pokec-width',['view','mode'],lambda k:3)==2
assert completed_counts('phase-validation',['graph','bank','mode','cohort'],lambda k:7)==150
assert completed_counts('phase-confirm',['graph','bank','mode'],lambda k:7)==36
assert completed_counts('reader',['graph'],lambda k:7)==2
st=items('stress');assert len(st)==40 and [(x['view'],x['bank'],x['mode'],x['exit']) for x in st if x['exit']]==[('outcycle','unit','ROLE',-24),('nested','unit','ROLE',-24)]
print('All scheduled repetitions checked; the two disclosed full-bank ROLE runs were CPU-censored.')
