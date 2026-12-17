"""Print Markdown tables for the original bank, with no pooling across timing batches."""
import pathlib,csv,json
D=pathlib.Path(__file__).resolve().parent
def read(label):
    with (D/(label+'.csv')).open()as f:return list(csv.DictReader(f))
def row(*cells):print('|'+'|'.join(str(x)for x in cells)+'|')
def header(*cells):row(*cells);row(*['---']*len(cells))
def value(r,k,places=3):return f"{float(r[k]):,.{places}f}"
def interval(r,k):return f"{value(r,k+'_med')} [{value(r,k+'_min')}, {value(r,k+'_max')}]"
times={r['policy']:r for r in read('times')}
cmp={(r['metric'],r['policy']):r for r in read('comparison')}
raw=list(map(json.loads,(D/'records.jsonl').read_text().splitlines()))
gate,=[r for r in raw if r['stage']=='validated' and r['mode']=='COST']
print('查询从规范图的递归视图已编译起算，进程从监测器 fork 前计至 wait4 返回。单位均为 ms。Oracle 按相应口径取固定路径中位时间较低者，仅列中位。方括号内为最小至最大。')
print()
header('策略','查询','查询倍率','进程','进程倍率','最大 RSS MiB')
for label in ['Always','Never','Gate','Oracle']:
    seq=[label]
    for stage in ['query','wall']:
        ref=cmp[stage,label]
        seq.extend([interval(times[label],stage+'_ms') if label!='Oracle'else value(ref,'median_ms'),value(ref,'ratio_to_Oracle')])
    seq.append(value(times[label],'rss_MiB_max',2)if label!='Oracle'else '—')
    row(*seq)
print('\n下表为独立阶段中位，探针已计入剖面。余项是进程墙钟扣除读取、编译、查询后的差值，含启动及退出等未细分成本。\n')
header('策略','读图','编译','读权重及初始化','剖面','其中探针','连接','重放','投影','余项')
for label in ['Always','Never','Gate']:
    row(label,*(value(times[label],k+'_ms_med')for k in ['load','compile','setup','profile','gate_probe','join','replay','project','remainder']))
print('\n另列每轮门控相对两固定策略的时间倍率。NONE 对应 Never，BIT 对应 Always，COST 为 Gate。\n')
header('轮次','执行顺序','查询 Gate/Never','查询 Gate/Always','进程 Gate/Never','进程 Gate/Always')
pairs=read('paired')
for rep in range(1,4):
    x,y=[r for r in pairs if int(r['rep'])==rep]
    row(rep,x['order'],*(value(r,k)for r in [y,x] for k in ['gate_over_never','gate_over_always']))
print()
print(f"探针读取 {gate['sampled']:,} 个分层样本，在 {gate['active']:,} 个活跃输入中占 {gate['sampled']/gate['active']:.3%}。命中 {gate['duplicates']:,} 个可证重复项，估计节省 {gate['saved2']/2:,.1f}，分组估值 {gate['group']:,}，探针计数 {gate['gate']:,}，预算 {gate['budget']:,}。门控选择 {'分组' if gate['compact'] else '跳过字典'}。探针中位占查询中位的 {float(times['Gate']['gate_probe_ms_med'])/float(times['Gate']['query_ms_med']):.4%}。")

