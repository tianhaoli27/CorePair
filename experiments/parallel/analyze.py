#!/usr/bin/env python3
"""Recalculate timing distributions, reference checks and conditional Amdahl ceilings."""
import csv,hashlib,sys,json,os,statistics
from collections import defaultdict
from pathlib import Path as P
from statistics import median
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

def rows(f):
 return [json.loads(s) for s in f.read_text().splitlines()]
def sha(f):
 return hashlib.sha256(P(f).read_bytes()).hexdigest()
def writecsv(name,table):
 with open(name,'w') as output:
  w=csv.DictWriter(output,table[0].keys(),lineterminator='\n')
  w.writeheader();w.writerows(table)
truth={(r['graph'],r['k']):r for r in json.loads(P('../checks/packed-ledgers.json').read_text())}
labels={'amazon':'Amazon','dblp':'DBLP','pokec':'Pokec','orkut':'Orkut'}
def lab(dataset,k):return f"{labels[dataset]} {k}"
def compact(v):return f"{v:.2f}"
def mrange(a):
 return f'{compact(median(a))} [{compact(min(a))}, {compact(max(a))}]'
def named(r):return 'serial' if r['mode']=='pinned' else str(r['threads'])
def phased(r):
 z={k[:-2]:v*1e3 for k,v in r.items() if k.endswith('_s')}
 z.update(transition=z['all']-sum(z[x] for x in ('read','csr','core','bank','kernel','finalize')),read_csr=z['read']+z['csr'],wall=r['wall_ns']*1e-6,peak=r['peak_kib']/1024,
          teardown=r['wall_ns']*1e-6-z['all'],cpu_ratio=(r['utime']+r['stime'])*1e9/r['wall_ns'])
 if r['mode']=='pinned':
  for name in ['groups','profile','invert','join','dedup','replay','reduce','kernel_rest']:z.pop(name)
 return z
summary=[]; tables=[]; sub=[]; limits=[];checktable=[];ref=[]; observations=[]; outcomes=[]; contrasts=[]; blocks=[]
for version in ('v1','v2'):
 d=P(version)
 atlas=rows(d/'atlas.jsonl')
 assert len(atlas)==4 and [x['threads']for x in atlas]==[1,2,4,8]
 for x in atlas:
  assert (x['graphs'],x['bank_cases'],x['pairs'],x['vertex_counters'],x['mismatches'])==(1253,14450,190239,76576,0)
 for name in sorted(d.glob('check-*.jsonl')):
  c=rows(name)
  assert [x['threads']for x in c]==[1,2,4,8] and all(x['mismatches']==0 for x in c)
  assert len({x['sha256'] for x in c})==1
  if version=='v2':assert c==rows(P('v1')/name.name)
 for source in ['amazon-5','pokec-8','pokec-24']:
  path=d/(source+'.timed.jsonl')
  if not path.exists():
   assert version=='v1' and source!='amazon'
   continue
  c=rows(d/(source+'.check.jsonl'));rr=rows(path)
  assert len(c)==4 and [x['threads']for x in c]==[1,2,4,8] and all(r['mismatches']==0 for r in c)
  graph,k=rr[0]['graph'],rr[0]['k'];label=lab(graph,k);expected=truth[graph,k]
  assert all(r['sha256']==expected['ordered_binary_sha256'] for r in c+rr)
  assert all(r['total']==expected['N'] and r['B']==expected['B'] and r['core_n']==expected['n'] and r['core_m']==expected['core_edges'] for r in rr)
  assert all(r['K']==c[0]['K'] and r['Q']==c[0]['Q'] and r['fnv']==c[0]['fnv'] for r in rr)
  assert len({r['binary_sha256']for r in c+rr})==1
  assert all(r['seed']==7117 and r['bank']==r['core_m'] and r['cpu']==list(range(r['threads'])) for r in rr)
  for j in range(4):
   cohort=[r for r in rr if r['trial']==j+1]
   assert cohort[0]['order']==[int(named(r))if named(r)!='serial' else 'pinned' for r in cohort]
  assert len({r['graph_sha256']for r in rr})==1
  assert same_source_receipt('v1/cpomp.cpp' if version=='v1' else 'cpomp.cpp',rr[0]['source_sha256'])
  checktable.append([version,label,str(expected['n']),str(expected['core_edges']),str(c[0]['Q']),str(c[0]['B']),str(c[0]['K']),expected['ordered_binary_sha256']])
  by=defaultdict(list)
  for r in rr:
   by[named(r)].append(r);observations.append((r['start_ns'],r['start_ns']+r['wall_ns']))
  for t,group in by.items():assert sorted(r['trial'] for r in group)==[1,2,3,4]
  if graph!='amazon':assert set(by)=={'serial','1','2','4','8'}
  else:assert set(by)=={'1','2','4','8'}
  values={t:{x:[phased(r)[x]for r in by[t]]for x in phased(by[t][0])} for t in by}
  for labelt in ['serial','1','2','4','8']:
   if labelt not in by:continue
   va=values[labelt]
   s=[version,label,labelt]
   for phase,v in va.items():
    summary.append(dict(revision=version,core=label,method=labelt,metric=phase,unit='MiB'if phase=='peak' else ('ratio'if phase=='cpu_ratio'else 'ms'),n=len(v),median=median(v),low=min(v),high=max(v)))
   ks=median(values['1']['kernel'])/median(va['kernel'])
   wall=median(values['1']['wall'])/median(va['wall'])
   tables.append(s+[mrange(va[f])for f in ('read_csr','core','kernel','wall','peak')]+[f'{ks:.3f}×',f'{wall:.3f}×'])
   if labelt!='serial':
    sub.append(s+[f'{median(va[f]):.3f}'for f in ('groups','profile','invert','join','dedup','replay','reduce','kernel_rest','finalize','teardown')])
  f=median([r['kernel_s']*1e9/r['wall_ns'] for r in by['1']])
  marks={'revision':version,'core':label,'kernel_fraction':f,'ideal_8':1/(1-f+f/8),'ideal_unbounded':1/(1-f),'fixed_share':1-f}
  for n in ('profile','join','replay','kernel','wall'):
   marks[n+'_1to8']=median(values['1'][n])/median(values['8'][n])
  fast=min(('1','2','4','8'),key=lambda t:median(values[t]['wall']))
  marks['fastest_threads']=fast
  marks['fastest_wall_ms']=median(values[fast]['wall'])
  marks['best_speedup']=median(values['1']['wall'])/marks['fastest_wall_ms']
  if 'serial'in values:
   ref.append([label,compact(median(values['serial']['kernel'])),compact(median(values['1']['kernel'])),compact(median(values['8']['kernel'])),f"{median(values['serial']['kernel'])/median(values['8']['kernel']):.3f}×",f"{median(values['serial']['wall'])/median(values['8']['wall']):.3f}×"])
  useful=median([(r['profile_s']+r['join_s']+r['replay_s'])*1e9/r['wall_ns'] for r in by['1']])
  marks.update(parallel_stage_fraction=useful,stage_only_ideal_8=1/(1-useful+useful/8))
  outcomes.append(marks)
  for t in ['2','4','8']:
   pairs={z:[a/b for a,b in zip(values['1'][z],values[t][z])] for z in ['kernel','wall']}
   for metric,ratio in pairs.items():
    contrasts.append(dict(revision=version,core=label,threads=t,metric=metric,
          trial1=ratio[0],trial2=ratio[1],trial3=ratio[2],trial4=ratio[3],
          median=median(ratio),min=min(ratio),max=max(ratio),wins=sum(r>1 for r in ratio)))
   if t=='8':blocks.append([version,label,f"{100*useful:.2f}%",f"{marks['stage_only_ideal_8']:.3f}×",
            mrange(pairs['kernel']),mrange(pairs['wall']),str(sum(r>1 for r in pairs['wall']))+'/4'])
  limits.append([version,label,f'{100*f:.2f}%']+[f"{marks[z]:.3f}×" for z in ('ideal_8','ideal_unbounded','profile_1to8','join_1to8','replay_1to8','kernel_1to8','wall_1to8')]+[fast])
observations.sort()
assert all(a[1]<=b[0] for a,b in zip(observations,observations[1:]))
writecsv('summary.csv',summary);writecsv('speedup.csv',outcomes);writecsv('contrasts.csv',contrasts)
def table(headers,t):
 if not t:return ''
 return '| '+' | '.join(headers)+' |\n|'+'|'.join('---'for _ in headers)+'|\n'+''.join('| '+' | '.join(row)+' |\n'for row in t)
docs=['# Plan B 的并行阶段与扩展边界','',f'共核验 {len(observations)} 次独立计时进程。每个线程数组合均有 4 次观测。时间单位为 ms，内存单位为 MiB，方括号为最小值和最大值。','',
'## 完整账本','',
'每个核按原顶点 ID 递增序列化小端记录 `<IIQQQ>`，即顶点、核心度、单删计数、额外计数、退出总计数。三份独立证据为原逐行 CSV 转码摘要、未修改的串行核与各线程输出。串行与并行还逐元素比较全部单删和额外计数。Q 是交互边对数，B 是额外退出发生数，K 是去重 AA/AS 键和静默星中心的合计。','',
table(['实现','图核','行','边','Q','B','K','SHA-256'],checktable),
'## 从输入读取到进程退出','',
'每组以本版 OpenMP 1 线程为基准，表末两列给出基准耗时除以对应耗时。serial 为原串行查询内核，另列，不纳入 OpenMP 强扩展基准。RSS 为 wait4 得到的完整子进程峰值。','',
table(['版本','图核','线程','读取＋CSR','抽核','内核','整程','RSS','内核加速','整程加速'],tables),
'## 内核剖析','',
'以下为阶段耗时各自的中位数。内核分项逐次相加成立，取中位后不要求相加相等。进程内时间另含阶段之间的函数进出耗时，见 transition。线程局部内存释放在清理项，账本形成与计算指纹在输出项，进程启动与剩余退出成本在外层项。所有阶段范围列在 summary.csv。','',
table(['版本','图核','线程','分组','单删','倒排','边界连接','去重','重放','归并','清理','输出','外层'],sub),
'## Amdahl 条件估计','',
'以各单线程全流程的内核时间占比中位数 f，估计固定串行成本、内核理想线性减时条件下的 S(t)=1/(1−f+f/t)。预测项假设整个内核可扩展，包括仍串行的去重与倒排，因此偏乐观。进程间 I/O、调度和内存状态会使实测比值波动。','',
table(['版本','图核','f','理想8线程','理想极限','单删1→8','边界1→8','重放1→8','内核1→8','整程1→8','整程最快线程'],limits),
'## 区分原串行内核与新版单线程','',
'原串行调用未改动的 build_profiles 和 query，使用与并行引擎相同的输入、原位抽核、输出和进程边界。该列与 8 线程的差异含实现变化，单纯的并行扩展仅由上表反映。','',
table(['图核','原串行内核','新版1线程内核','新版8线程内核','原串行/8内核','原串行/8整程'],ref)]
docs.extend(['','## 同轮比值与三个并行阶段','',
'每轮在同一锁内轮换 1、2、4、8 线程，逐轮计算 1 线程耗时除以 8 线程耗时，再列中位数与范围。前表采用中位耗时之比。单删、连接、重放三段时间占比 g 取 1 线程逐轮中位数，条件估计假设仅这三段实现理想线性减时。','',
table(['实现','图核','g','按 g 估算整程8线程','内核同轮比','整程同轮比','整程缩短轮数'],blocks)])
P('results.md').write_text('\n'.join(docs)+'\n')
for r in outcomes:print(r)

