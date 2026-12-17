"""Regenerate the controlled comparisons from the process records."""
from pathlib import Path as P
import os,json,csv,statistics,sys
from collections import defaultdict
os.chdir(P(__file__).resolve().parent)
median=statistics.median
rounds=[('stream','logs',18),('bounded','logs/fast',22),('symbolic','logs/blocks',8)]
rows=[];cases={};body=[]
def metric(a,k='wall_ns'):
 return [i[k] for i in a]
def fmt(a,k='wall_ns'):
 xs=metric(a,k)
 return f'{median(xs)/1e6:.3f} [{min(xs)/1e6:.3f}, {max(xs)/1e6:.3f}]'
def emit(*s):body.append(' | '.join(map(str,['',*s,''])).strip())
def header(names):
 emit(*names);emit(':---',*['---:']*(len(names)-1))
def tab(csvfile,items):
 with open(csvfile,'w') as f:
  cols=list(dict.fromkeys(k for row in items for k in row))
  w=csv.DictWriter(f,cols,lineterminator='\n');w.writeheader();w.writerows(items)
for step,folder,nt in rounds:
 root=P(folder)
 recs=list(map(json.loads,open(root/'recount.jsonl')))
 assert recs[-1]['status']=='PASS' and sum(x['B'] for x in recs[:-1])==85304
 files=sorted(root.glob('*-*.jsonl'))
 assert len(files)==nt,(step,len(files))
 for file in files:
  a=list(map(json.loads,open(file)))
  gate=a.pop(0)
  assert gate['status']=='byte-identical'
  vals=defaultdict(list)
  bank=gate['key']
  for r in a:
   assert r['epoch_ns']>gate['end_ns'] and r['entry']=='timed'
   j=r['mode']
   assert all(r[k]==v for k,v in gate['expected'][str(j)].items())
   assert r['Q']<=r['B'] and r['Q']>=r['K']
   if j:
    assert r['compute_ns']==sum(r[k+'_ns'] for k in ('adjacency','singleton','products','deltas'))
    assert r['local_minima']<=r['label_rows']<=r['B']
   r['work_ns']=r['compute_ns']+r['prepare_ns']
   r['prep_plus_adj_ns']=r['prepare_ns']+r.get('adjacency_ns',0)
   r['solve_ns']=r['compute_ns']-r.get('adjacency_ns',0)
   r['outer_ns']=r['wall_ns']-r['common_ns']-r['work_ns']-r['check_ns']-r['release_ns']
   assert r['outer_ns']>=0
   vals[j].append(r)
  assert len(vals)==3
  assert all([r['rep'] for r in a]==list(range(len(vals[0]))) for a in vals.values())
  assert len(vals[0]) in (3,6)
  for k in ('bank','bank_sha','sha','M','Q','B','hidden','n'):
   assert len({r[k] for r in a})==1
  for j in range(3):
   group=vals[j];ex=group[0]
   v=dict(sequence=step,case=bank,arm=j,nproc=len(group))
   for key in ('bank','bank_sha','sha','M','Q','B','K','classes','stored_units','witnesses','clauses','dominated_incidence','peak_clause_terms','singleton_incidence','pair_candidates','raw_seeds','local_minima','label_rows','peak_label_front','residual_probes','blocks','block_mass'):
    if key in ex:v[key]=ex[key]
   v['pair_row_repetition']=ex['B']-ex['Q']
   v['rss_max_MiB']=max(metric(group,'rss_kib'))/1024
   for k in ('common','prepare','adjacency','prep_plus_adj','singleton','products','deltas','compute','solve','work','check','release','outer','wall'):
    if k+'_ns' not in ex:continue
    a=[x/1e6 for x in metric(group,k+'_ns')]
    v.update({k+'_ms_'+q:m for q,m in zip(('min','med','max'),(min(a),median(a),max(a)))})
   a=[r['wall_ns']/b['wall_ns'] for r,b in zip(group,vals[0])]
   v['ratio_to_cp']=median(metric(group))/median(metric(vals[0]))
   v['median_paired_ratio']=median(a);v['paired_min']=min(a);v['paired_max']=max(a)
   v['cp_faster_count']=sum(x>1 for x in a)
   rows.append(v)
  if step!='stream' and ('stream',bank) in cases:
   first=cases['stream',bank][0][0]
   assert ex['sha']==first['sha'] and ex['bank_sha']==first['bank_sha']
  cases[step,bank]=vals
tab('summary.csv',rows)
body+=['# 二阶割集传播的同机对照','',
'P 为领域专用执行器。L 在原始事实上计算最小割。G 为活动输入共享相同存活签名后的割集传播。S 进一步共享满足吸收条件的静默二阶块。各组使用相同的行顺序、输入次序和单位权。表中 0 库后缀表示全库，显式构造的 path 与 clique 族则采用给定候选集。','',
'## 主配对 · 延迟计算残余阈值','',
'整程 ms 从父进程启动至子进程返回，含同一图预处理、结果摘要和进程退出。报告中位数与最小至最大值。L、G 各自除以 P 均取同组整程中位数之比。','']
header(['视图 / 库','轮','P','L','G','L/P','G/P'])
for (step,b),v in cases.items():
 if step!='bounded':continue
 emit(b,len(v[0]),*(fmt(v[j]) for j in range(3)),*(f'{median(metric(v[j]))/median(metric(v[0])):.3f}' for j in [1,2]))
body+=['','## 建模、计算与空间','',
'共同前缀由读入、建核或角色编译及选库构成。额外准备含领域数据到通用义务的映射、失效输入与递归依赖的反向表构造。求值含传播与归并，不再含反向表。每列按进程单独取中位，单位 ms。RSS 取单进程最大 MiB。各三元组顺序均为 P / L / G。','']
header(['视图 / 库','共同前缀','额外准备','求值','RSS'])
for (step,b),v in cases.items():
 if step!='bounded':continue
 emit(b,*[' / '.join(f'{median(metric(v[j],k))/1e6:.3f}' for j in range(3)) for k in ('common_ns','prep_plus_adj_ns','solve_ns')],' / '.join(f'{max(metric(v[j],"rss_kib"))/1024:.1f}'for j in range(3)))
body+=['','## 逻辑事件与实际标签','',
'每个最小二阶割在每个输出行只计一次。M 为单删事实与退出行关联数，Q 为发生额外退出的一对输入只计一次，B 为行与对的关联总数。B−Q 是跨行重复数。R 为局部去重后的标签与初始退出行关联数。K 是需要处理的不同标签或专用因子数。G 行数是按类实际传播的标签与行关联数，逻辑 B 另行恢复。','']
header(['视图 / 库','M','Q','B','B−Q','R L/G','K P/L/G','G 行数'])
for (step,b),v in cases.items():
 if step!='bounded':continue
 p,l,g=[v[j][0]for j in range(3)]
 emit(b,*[f"{a:,}"for a in (p['M'],p['Q'],p['B'],p['B']-p['Q'])],f"{l['local_minima']:,} / {g['local_minima']:,}",' / '.join(f"{a['K']:,}"for a in (p,l,g)),f"{g['label_rows']:,}")
body+=['','## 热点复核 · 整条义务重复扫描的代价','',
'首轮与主配对是两次独立运行。下表给出 L 的背景 ID 检查数与各自计算时长 ms，计算含反向表。各自的 P 和 G 以及每个阶段全距见 summary.csv。','']
header(['视图 / 库','首轮检查数','延迟后检查数','首轮计算','延迟后计算'])
for (step,b),v in cases.items():
 if step!='stream':continue
 x=cases['bounded',b]
 emit(b,f'{v[1][0]["residual_probes"]:,}',f'{x[1][0]["residual_probes"]:,}',fmt(v[1],'compute_ns'),fmt(x[1],'compute_ns'))
body+=['','## 共享吸收规则的对照','',
'此组将 S 和 L 同轮运行。S 继承 G 的活跃分组，并将完全受失败行吸收的静默输入组合成二阶块。每个块的多个原始输入对只传播一个标签。整程 ms 与核内 ms 分开给出。','']
header(['视图 / 库','块数','覆盖原始对','K P/L/S','P 整程','L 整程','S 整程','P/L/S 核内'])
for (step,b),v in cases.items():
 if step!='symbolic':continue
 x=v[2][0]
 emit(b,x['blocks'],x['block_mass'],' / '.join(f"{v[j][0]['K']:,}" for j in range(3)),*(fmt(v[j]) for j in range(3)),' / '.join(f'{median(metric(v[j],"work_ns"))/1e6:.3f}'for j in range(3)))
P('TABLES.md').write_text('\n'.join(body)+'\n')
print(len(cases), len(rows),sum(i['nproc']for i in rows))
