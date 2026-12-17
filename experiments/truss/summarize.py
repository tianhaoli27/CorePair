#!/usr/bin/env python3
"""Derive truss flow and paired costs. Never extrapolate missing results."""
from pathlib import Path as P
import json,csv,hashlib,sys,statistics as st,os,itertools
from collections import defaultdict
os.chdir(P(__file__).resolve().parent)
partial='--partial' in sys.argv
h=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest()
o=[]
def t(s=''):o.append(s)
def close(f):P(f).write_text('\n'.join(o)+'\n')
def table(h,rows):
 t('| '+' | '.join(h)+' |')
 t('|'+'|'.join('---' for _ in h)+'|')
 for r in rows:t('| '+' | '.join(map(str,r))+' |')
 t('')
def readrows(name):return [json.loads(line) for line in P(name).read_text().splitlines() if line.strip()]
gmap={'grqc':'GrQc','astro':'AstroPh','dblp':'DBLP','amazon':'Amazon'}
kmap={'grqc':4,'astro':7,'dblp':5,'amazon':5}
graph=lambda x:f'{gmap[x]} {kmap[x]}'
mmap={'compact':'Boundary','factor':'Original','rollback':'Pair','tight':'Tight'}
med=lambda rows,f:st.median([z[f]for z in rows])
def rng(rows,f,p=2,div=1):
 ar=[r[f]/div for r in rows]
 return f'{st.median(ar):,.{p}f} [{min(ar):,.{p}f}, {max(ar):,.{p}f}]'
rat=lambda x,y:'—' if not y else f'{x/y:,.3f}×'
mn=lambda x:f'{x:,}'
profile=readrows('logs/profile.jsonl')
raw=readrows('logs/measure.jsonl')
groups=defaultdict(list)
details=defaultdict(list)
obs=[('profile',profile),('paired',raw)]
for name,rs in obs:
 for r in rs:
  assert r['status']=='ok' and r['k']==kmap[r['graph']]
  details[name,r['graph'],r['want'],r['mode']].append(r)
  if name=='paired':groups[r['graph'],r['want']].append(r)
  if r['mode'] in ('compact','factor'):assert r['K']==r['second'] and r['K']<=r['events']<=r['candidates']
  if r['mode']=='rollback':assert r['K']==r['Q']
fields=['read_ms','triangles_ms','core_ms','bank_ms','profile_ms','join_ms','replay_ms','finalize_ms','kernel_ms','digest_ms','wall_ms','rss_kib']
def summaries():
 result=[]
 for (batch,graph,want,mode),rs in details.items():
  if not partial:assert len(rs)==(4 if batch=='paired' else 3)
  first=rs[0]
  row={k:first[k] for k in 'graph k m core want bank groups mode labels candidates events K second Q B bank_sha ledger_sha'.split()}
  row.update(batch=batch,n=len(rs),P=first['bank']*(first['bank']-1)//2,Q_over_K=first['Q']/first['K'] if first['K'] else 'NA')
  for f in fields:
   data=[v[f]for v in rs]
   for x,y in [('min',min),('median',st.median),('max',max)]:row[f+'_'+x]=y(data)
  result.append(row)
 return result
def group(g,want,mode='compact'):
 return details.get(('paired',g,want,mode),[])
def csvout(path,rows):
 with open(path,'w') as f:
  writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
if not partial:
 a='logs/atlas-v1.json'
 assert h(a)==h('logs/atlas-v2.json')
 assert json.loads(P(a).read_text())==dict(graphs=1253,settings=6265,banks=18795,policies=75180,points=98621,absent=47627,errors=0)
 for k in ('query.cpp','compact.hpp'):
  assert h(k)+'  '+k in P('logs/build.txt').read_text().splitlines()
 receipts={}
 for line in P('logs/checks.txt').read_text().splitlines():
  src,k,b,m,bankhash,ledger,q,ex,key,state=line.split()
  assert state=='exact' and kmap[P(src).stem]==int(k)
  rid=(P(src).stem,int(b),m)
  assert rid not in receipts
  receipts[rid]=(bankhash,ledger,int(q),int(ex),int(key))
 assert len(receipts)==18
 for r in raw:
  ident=(r['bank_sha'],r['ledger_sha'],r['Q'],r['B'],r['K'])
  assert ident==receipts[r['graph'],r['want'],'compact' if r['mode']=='factor' else r['mode']]
 assert len(profile)==12 and len(raw)==104 and len(groups)==8
 for (g,w),rs in groups.items():
  assert len(set((r['bank_sha'],r['ledger_sha'],r['Q'],r['B'])for r in rs))==1
  assert len(set((r['groups'],r['K'])for r in rs if r['mode']!='rollback'))==1
  assert len(set((r['labels'],r['candidates'],r['events'])for r in rs if r['mode'] in ('factor','compact')))==1
  assert len(set((r['trial'],r['pos'])for r in rs))==len(rs)
  if not w:
   assert len(set(r['ledger_sha']for r in rs+details['profile',g,w,'factor']))==1
 for a,b in itertools.pairwise(raw):assert a['end_ns']<=b['epoch_ns']
 csvout('costs.csv',summaries())
 pairs=[]
 for g,w in groups:
  cur={r['trial']:r for r in group(g,w)}
  for method in ('factor','tight','rollback'):
   rr=group(g,w,method)
   if not rr:continue
   assert len(set(r['trial']for r in rr))==4
   ratios=[r['wall_ms']/cur[r['trial']]['wall_ms']for r in rr]
   kc=[r['kernel_ms']/cur[r['trial']]['kernel_ms']for r in rr]
   pairs.append(dict(graph=g,k=kmap[g],bank=cur[0]['bank'],comparison=method+'/compact',n=len(rr),
    ratio_of_wall_medians=med(rr,'wall_ms')/med(list(cur.values()),'wall_ms'),
    min_paired_wall_ratio=min(ratios),median_paired_wall_ratio=st.median(ratios),max_paired_wall_ratio=max(ratios),
    wall_wins=sum(v>1 for v in ratios),min_paired_kernel_ratio=min(kc),median_paired_kernel_ratio=st.median(kc),
    max_paired_kernel_ratio=max(kc),kernel_wins=sum(v>1 for v in kc)))
 csvout('contrasts.csv',pairs)
t('# 双递归前件 truss 查询的同机实验')
t()
t('输入为简单无向图，行是边。存活边须有原始输入且至少有 k−2 个不同三角形，每个三角形依赖另两行。主结果为单位权重，输出按原始边 ID 顺序拼接两块 uint64 向量，分别统计被单删覆盖及只能由双删引起的退出次数。图核之外的槽均为零。')
t()
t('## 正确性闸门')
t()
t('两套构建均在 1,253 张 Graph Atlas 图、k = 3 至 7 的 6,265 个图核上检查了全库、偶数 ID 和前五条边。对照独立邻接矩阵同步重算与按有序邻接表做交集的同步重算。18,795 个边库、75,180 份加权聚合和 98,621 个无序输入对的解释均一致。解释校验分别比较有序单删退出集和额外退出集，覆盖每行的退出类别。单位、奇偶、正非均匀及含零非均匀权重沿用基线 wt。')
t()
oracles=[]
for g in gmap:
 q=P(f'logs/oracle-v2-{g}.json')
 assert h(q)==h(f'logs/oracle-v1-{g}.json')
 d=json.loads(q.read_text());assert d['pairs']==130816 and d['errors']==0
 oracles.append([graph(g)]+[mn(d[k])for k in ['rows','core','bank','pairs','Q','B']]+[d['ledger_sha'][0][:16]])
table(['图 k','全部边','存活边','银行','输入对','Q','B','单位账本 SHA 前 16 位'],oracles)
t('四图每图 512 边，共 523,264 对。邻域交集参考器不读取引擎三角表或减量计数器。每轮同时删除亏损行，重新计算与当轮删除边同三角的候选行的全部活三角数。其他行在当轮没有可能变化的见证。逐个比较基准行、单删列表、每个双删的额外退出列表和四个完整账本。512 边以外的定时单元另行在启动计时前对照原型的完整单位账本与 Q、B，所有计时进程重新校验银行和结果 SHA-256。')
t()
t('## 结构与完整成本')
t()
t('P 是输入对总数。Q 是有额外退出行的输入对数，B 是这些对与其全部额外退出行的关联数。K 是不同紧支持组对中的非空额外键，计入组重数前统计。每组存一次单删闭包。同三角的两条紧支持边互相触发，连通闭包允许路径跨出银行，在银行内只计被选边重数。K 不含零键和单删列表。Boundary 每键执行一次第二删除。')
t()
full=[];restricted=[];comp=[];sumdata=[];parts=[]
for g in gmap:
 for w in (0,2048):
  v=group(g,w);old=group(g,w,'factor');pair=group(g,w,'rollback');tight=group(g,w,'tight')
  if not v or not old:continue
  if w or g=='grqc':
   if not pair or not tight:continue
  z=v[0];p=z['bank']*(z['bank']-1)//2
  row=[graph(g),mn(z['bank']),mn(p),mn(z['groups']),mn(z['Q']),mn(z['B']),mn(z['K']),rat(z['Q'],z['K']),rng(v,'rss_kib',1,1024),rng(v,'kernel_ms'),rng(v,'wall_ms')]
  (restricted if w else full).append(row)
  lab=graph(g)+(' / 2,048' if w else ' / 全')
  comp.append([lab,rng(old,'wall_ms'),rng(v,'wall_ms'),rat(med(old,'wall_ms'),med(v,'wall_ms')),rat(med(old,'kernel_ms'),med(v,'kernel_ms')),rat(med(old,'rss_kib'),med(v,'rss_kib'))])
  if pair:
   q=med(v,'wall_ms')
   best=min(med(pair,'wall_ms'),med(tight,'wall_ms'))
   sumdata.append([lab,rng(pair,'wall_ms'),rng(tight,'wall_ms'),rng(v,'wall_ms'),rat(med(pair,'wall_ms'),q),rat(med(tight,'wall_ms'),q),rat(best,q),mn(pair[0]['second']),mn(tight[0]['second'])])
  for name,s in [('Boundary',v),('Original',old),('Pair',pair),('Tight',tight)]:
   if not s:continue
   parts.append([lab,name]+[f'{med(s,j):.2f}'for j in fields[:-1]]+[f"{med(s,'rss_kib')/1024:.1f}"])
for name,rows in [('全银行',full),('2,048 边',restricted)]:
 t('### '+name);t()
 table(['图 k','银行','P','组数','Q','B','K','Q/K','峰值 RSS MiB','内核 ms','整程 ms'],rows)
t('## 公平基线')
t()
t('三条路线共享相同三角枚举、基准图核、权重、单删闭包、回滚器、两个输出数组和 SHA-256。Pair 对原始银行逐对处理。Tight 额外共享同三角的紧支持等价类。两者复用第一次删除，如果任一单删已包含另一输入则直接跳过第二次删除。Boundary 对每个幸存边按三角 ID 取并集，只有去重后超出松弛的组对才入选。表末两列的实际二次删除次数已经扣掉跳过的分支。')
t()
table(['图与银行','Pair ms','Tight ms','Boundary ms','Pair/Boundary','Tight/Boundary','较快基线/Boundary','Pair 二删','Tight 二删'],sumdata)
t('只有 GrQc 的全库实测了两条逐对对照。其余全库仅测原型和紧凑执行器。未跑的全库逐对成本不外推。2,048 边和全库均使用完整原图起算。')
t()
t('## 首轮剖析与优化代价')
t()
t('首轮只记录原型分阶段剖析，每图全库三个新进程，未并入正式比较。原型逐组排序、每行分配多层小向量，使用散列表去重，按散列顺序重放并物化每键退出列表。剖析中的剩余项按每轮内核减四项计时后再取中位，包含创建、释放和未计入分段的调用开销。')
t()
table(['图 k','剖面 ms','连接 ms','重放 ms','归并 ms','内核余项 ms','内核 ms','整程 ms','RSS MiB'],[[graph(g)]+[f'{med(rr,f):.2f}'for f in fields[4:8]]+[f"{st.median(r['kernel_ms']-sum(r[f]for f in fields[4:8])for r in rr):.2f}",rng(rr,'kernel_ms'),rng(rr,'wall_ms'),rng(rr,'rss_kib',1,1024)]for g in gmap for rr in [details['profile',g,0,'factor']]])
t('优化版只从银行触及的紧边拓展分组，按行稳定散射三角标签。长度之和不超松弛时剪枝，候选通过三角 ID 时间戳求精确交集。全局键排序去重后，首键相同的连续分支共享首删状态，退出权重直接累入结果。定时模式不持久化额外列表。Original 使用论文原型的 factor 模式，仍保留物化能力。二者共享账本输出，耗时差包含省去物化，不归因于单独一种改动。')
t()
table(['图与银行','Original ms','Boundary ms','整程比','内核比','RSS 比'],comp)
t('## 各阶段中位数')
t()
table(['图与银行','执行','读取','枚举','基准核','选库','剖面','连接','重放','归并','内核','摘要','整程','RSS MiB'],parts)
t('表内耗时以毫秒计。区间为中位数 [最小值, 最大值]，倍数一律为同一银行两组中位数相除。计时使用种子 7117，原始 ID 升序，输入同一规范化小端 u32 文件，非全库用 mt19937 和 libstdc++ shuffle 后截取并排序。每对照组四次独立进程，循环轮换顺序，绑逻辑 CPU 0，进程从头启动，输入文件已读过，未清空页缓存。整程从父进程启动前至接收摘要并回收子进程，含 I/O、图构造、输出哈希、释放、进程与调度开销，不含外部 CSV 导出。内核自构造查询执行器至返回两块向量，含临时对象销毁。Boundary、Pair、Tight 的归并工作分别计入剖面和重放。枚举、图核等分段计时未覆盖全部分配释放，不要求分段中位数之和等于整程。峰值为进程上报的 ru_maxrss，包含启动高水位，小图有公共底噪。')
t()
t('完整每阶段最小/中位/最大值、Q/K 与 SHA 指纹见 costs.csv。同一轮内配对耗时比和胜场见 contrasts.csv。原始记录见 logs/。')
if partial:
 print('\n'.join(o));sys.exit()
close('MEASUREMENTS.md')

