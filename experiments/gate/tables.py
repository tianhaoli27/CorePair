"""Render the numerical tables for the gate comparison from validated summaries."""
import csv
def rows(name):
    with open(name+'.csv') as handle:return list(csv.DictReader(handle))
def table(head):
    print('|'+head+'|')
    print('|'+'---|'*(head.count('|')+1))
def ix(r,key):return f"{int(r[key]):,}"
def dec(r,key,digits=3):return f"{float(r[key]):,.{digits}f}"
titles=dict(alpha='Alpha',otc='OTC',epinions='Epinions',pokec='Pokec',rings='重复环')
def nm(r):return titles[r['graph']]
def span(r,f):
    return dec(r,f+'_ms_med')+' ['+dec(r,f+'_ms_lo')+', '+dec(r,f+'_ms_hi')+']'
def show(*fields):print('|'+'|'.join(map(str,fields))+'|')
print('## 4. 实测\n')
print('下表给出全库规模。C 为在线 BIT 的活跃类数，K 依次为 NONE、BIT、GATE 进入重放的互异键数。\n')
table('图|弧|基准行|A|C|实际缩减|U|U/A|GATE|K')
for r in rows('structure'):
    show(nm(r),*(ix(r,k)for k in ['m','base_rows','A','bit_classes']),f"{float(r['compression']):.3%}",ix(r,'U'),f"{float(r['ceiling']):.3%}",'开' if int(r['gate_compacted'])else '关',' / '.join(ix(r,k+'_K')for k in ('plain','bit','gate')))
print('\n进程墙钟和查询列列出中位 [最小, 最大]，其他耗时列为阶段中位，单位均为 ms。内存列为各轮最大子进程 RSS。原始记录以 ns 和 KiB 保存。\n')
table('图|方法|轮数|进程墙钟|查询|编译|剖面|其中探针|重放|RSS MiB')
for r in rows('summary'):
    show(nm(r),r['mode'],r['runs'],span(r,'wall'),span(r,'query'),*(dec(r,k+'_ms_med',4 if k=='gate_probe' else 3)for k in ('compile','profile','gate_probe','replay')),f"{float(r['peak_kib_hi'])/1024:,.2f}")
print('\n前两列倍率由各方法中位数相除。后一列在每轮取 GATE 与两固定路径中更快者之比，再列中位和范围。倍率小于 1 表示门控耗时较低。\n')
table('图|口径|GATE/NONE|GATE/BIT|逐轮 GATE/min(NONE,BIT)|快于 NONE 轮数|快于 BIT 轮数')
for r in rows('ratios'):
    if r['stage']=='profile':continue
    show(nm(r),'查询' if r['stage']=='query' else '整程',dec(r,'gate_over_none'),dec(r,'gate_over_bit'),dec(r,'best_paired_median')+' ['+dec(r,'best_paired_lo')+', '+dec(r,'best_paired_hi')+']',r['none_wins']+'/'+r['n'],r['bit_wins']+'/'+r['n'])

