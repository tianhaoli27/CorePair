#!/usr/bin/env python3
"""Recompute the point percentiles, space identity and matched costs from local evidence."""
import math,statistics as st
from driver import P,L,G,labels,modes,samples,sha,gzip,hashlib,json,sys
def nearest(x,p):return sorted(x)[math.ceil(p*len(x))-1]
def trio(xs):
    assert len(xs)==4
    return (st.median(xs),min(xs),max(xs))
def check(name):
    header,*data=map(json.loads,(L/(name+'.jsonl')).read_text().splitlines())
    gate=header['gate'];files=header['bytes']
    ref=json.loads((G/(name+'.points.jsonl')).read_text().splitlines()[0])
    assert header['arrays']==ref['arrays'] and header['pinned_graph']==ref['graph_sha']
    assert hashlib.sha256(samples(name,ref).encode()).hexdigest()==header['pinned_trace_sha']
    assert not gate['errors'] and gate['ledger_checks']==5 and gate['point_checks']>=4096
    assert len(files)==14 and sum(size for f,size in files.items() if f.endswith('.bin'))==ref['gate']['disk_arrays']
    old=sum(files.values())
    size=old-files['index.meta']-files['edges.bin']-files['star_center.bin']+200
    size+=12*((gate['m']+63)//64+gate['eligible'])+8*gate['bins']
    assert header['packed_bytes']==size
    out=dict(old=old,metadata=files['index.meta'],packed=size,ratio=old/size,**gate)
    assert len(data)==16
    assert all(a['epoch_ns']<a['end_ns']<=b['epoch_ns'] for a,b in zip(data,data[1:]))
    elapsed={}
    for i in range(4):
        group=data[4*i:4*i+4]
        assert [r['mode'] for r in group]==modes[i:]+modes[:i]
        for j,r in enumerate(group):
            assert (r['rep'],r['pos'])==(i,j)
            assert r['packed_sha']==header['packed_sha']
            values=dict(wall_ms=r['wall_ns']/1e6,open_ms=r['open_ns']/1e6,rss_mib=r['peak_kib']/1024)
            if r['mode']=='pack':
                values.update(convert_ms=r['convert_ns']/1e6,write_ms=r['write_ns']/1e6,extra_ms=(r['convert_ns']+r['write_ns'])/1e6)
            else:
                assert [r['answers']]+[r[a+'_sha'] for a in labels]==header['expected']
                stream=L/r['points_file']
                assert sha(stream)==r['points_sha']
                points=json.loads(gzip.decompress(stream.read_bytes()))
                assert len(points)==4096
                for tag,t in [('cert',points[:2048]),('random',points[2048:])]:
                    for p in [50,99]:values[f'{tag}_{p}_ns']=nearest(t,p/100)
                    values[f'{tag}_ms']=sum(t)/1e6
                for a in labels:values[a+'_ms']=r[a+'_ns']/1e6
                values['four_ms']=sum(r[a+'_ns'] for a in labels)/1e6
            elapsed.setdefault(r['mode'],[]).append(values)
    for route,values in elapsed.items():
        out[route]={k:trio([r[k] for r in values]) for k in values[0]}
    costs=[a['wall_ms']+b['wall_ms'] for a,b in zip(elapsed['pack'],elapsed['support'])]
    out['two_process_ms']=trio(costs)
    out['fused_over_support']={k:out['fused'][k][0]/out['support'][k][0] for k in out['fused']}
    out['wins']={k:sum(a[k]<b[k] for a,b in zip(elapsed['support'],elapsed['fused'])) for k in out['fused']}
    return out
def md(d):
    def val(x,n=3):return f'{x:,.{n}f}'
    def rng(x,n=3):return val(x[0],n)+' ['+val(x[1],n)+', '+val(x[2],n)+']'
    def row(*vals):return '| '+' | '.join(map(str,vals))+' |\n'
    def table(*cols):return row(*cols)+row('---',*['---:' for x in cols[1:]])
    title={'amazon':'Amazon 5','dblp':'DBLP 10','pokec':'Pokec 24'}
    s="""# 有效边目录与稠密因子索引对照

**方法。** dense 为原始权重投影与完整因子索引；fused 保留该索引，以同一行代数融合权重计算，省去生成整列权重；support 从有效边目录取权重，按秩访问有效记录。pack 从原始索引转换到新布局。三个查询方法都输出按顶点排列的单删、额外退出及成对总数。每个图核以原始索引为公共输入，仅构建一次，全部 13 个数组及元数据逐文件与点查实验基准一致。每次投影均写出全部核顶点，不能把读取的记录减少量直接换算为速度提升。

**计时。** 同一 Xeon Platinum 8573C、CPU 0，GCC 与参数见 build.sh。每个图核四轮循环移位轮换四种方法，16 个独立进程。中位数后的方括号给出进程间最小与最大值。冷打开指新进程从匿名内存文件读取目录，不含实际磁盘访问或 OS 缓存清退。原目录打开包含有序性与元数据检查，新目录打开检查文件头及数组长度。全部文件内容的 SHA-256 核验在计时外完成。

## 1. 容量与验证

"""
    s+=table('图核','核边','有效边','占比','度和桶','原索引 B','紧目录 B','原 / 紧','核查对数')
    for name,x in d.items():
        s+=row(title[name],f"{x['m']:,}",f"{x['eligible']:,}",f"{100*x['eligible']/x['m']:.2f}%",f"{x['bins']:,}",f"{x['old']:,}",f"{x['packed']:,}",f"{x['ratio']:.3f}×",f"{x['point_checks']:,}")
    s+="""
容量取全部实际文件长度。原索引为 13 个数组加 index.meta；紧目录为一个文件，含 200 字节文件头及长度字段。原数组去掉边表及星中心数组后，加上每 64 边 12 字节位图和秩表、每个有效记录 12 字节、每个补集度和桶 8 字节，恰好得到实测紧目录长度。

Graph Atlas 的 1,253 个图、3,126 个非空核对应 157,886 次点查和 15,630 份账本，均无差异。每个真实图核另用同步邻接重算核验 4,096 个请求及小库全部 8,128 个边对。128 边小库来自 64 条随机边和前 32 个认证对涉及的两条边，去重后赋权，包含零权与无符号 32 位最大权。逐字节核对小库真值及全图四种策略，分别为 1 与 4 份账本。四种模式各在正式采样前再执行一次，确定点查和四组全表指纹。计时进程的所有结果均匹配，四次转码与验证生成的紧文件 SHA-256 一致。

## 2. 单次打开、额外转码与写出

"""
    s+=table('图核','pack 打开 ms','转码 ms','写出 ms','转码+写出 ms','pack 整程 ms')
    for name,x in d.items():s+=row(title[name],*[rng(x['pack'][k]) for k in ['open_ms','convert_ms','write_ms','extra_ms','wall_ms']])
    s+='\n'+table('图核','dense 打开 ms','fused 打开 ms','support 打开 ms','pack 峰值 MiB')
    for name,x in d.items():s+=row(title[name],*[rng(x[m]['open_ms']) for m in modes[1:]],rng(x['pack']['rss_mib'],1))
    s+="""
## 3. 四个按顶点全量聚合，毫秒

unit 为单位权重；inverse 为两端核内度和的整数倒数权，尺度 65,536、下限 1；supplied 为外部给定权重向量，生成输入在计时外，读取与求总量在计时内；skew 为按边 ID 计算的 256 / 16 / 1 权重。每个新进程先执行点查，再依次执行这四个投影。单次投影计时包括行结果构建，后续结果哈希另计。四投影之和先在各进程内部相加再取中位数。

"""
    s+=table('图核','方法','unit','inverse','supplied','skew','四投影之和')
    for name,x in d.items():
        for mode in modes[1:]:s+=row(title[name],mode,*[rng(x[mode][k+'_ms']) for k in labels+['four']])
    s+='\n'+table('图核','fused / support，unit','inverse','supplied','skew','四投影之和')
    for name,x in d.items():s+=row(title[name],*[f"{x['fused_over_support'][k+'_ms']:.3f}× ({x['wins'][k+'_ms']}/4)" for k in labels+['four']])
    s+="""
比值为各方法中位数之比，括号内为同轮 support 耗时较低的次数。小于 1 的项表示 fused 较快。supplied 和 skew 均需对全边权求和，不能推导成只访问有效边。

## 4. 同一组有序返回点查，纳秒

前 2,048 个为 GS 对照中的无放回认证交互对，后 2,048 个由 Python Random(7117) 从全核均匀生成，每对两条边不同，不限制交互类型。按此顺序热身一遍、计时一遍。先在各进程、各组独立取最近秩 P50 和 P99，再取四轮中位数。dense 与 fused 调用同一解码器，二者之间的波动可作参照。

"""
    s+=table('图核','方法','认证 P50','认证 P99','均匀 P50','均匀 P99')
    for name,x in d.items():
        for mode in modes[1:]:s+=row(title[name],mode,*[rng(x[mode][k+'_ns'],1) for k in ['cert_50','cert_99','random_50','random_99']])
    s+="""
## 5. 整程与常驻区分

进程墙钟自启动 taskset 至退出，包含命令行、查询流读取、打开索引、点查热身、点查、四种投影、摘要及回收。pack+support 为同轮两个独立进程实测时长之和，不是单次流水线实测。原始索引的初始构建没有重复计费。峰值 RSS 为进程 getrusage，单位 MiB，可能继承启动器高水位。

"""
    s+=table('图核','dense ms','fused ms','support ms','pack + support ms','RSS dense / fused / support')
    for name,x in d.items():
        s+=row(title[name],*[rng(x[m]['wall_ms'],2) for m in modes[1:]],rng(x['two_process_ms'],2),' / '.join(val(x[m]['rss_mib'][0],1) for m in modes[1:]))
    p=d['pokec']
    s+=f"""
在 Pokec 24 上，support 对 fused 的四投影耗时比（fused / support）为 {p['fused_over_support']['four_ms']:.3f}×，其中 inverse 为 {p['fused_over_support']['inverse_ms']:.3f}×、skew 为 {p['fused_over_support']['skew_ms']:.3f}×。目录压缩、打开与投影收益应分开判断。含转码两进程之和的中位数为 {p['two_process_ms'][0]:.2f} ms，已有原始索引直接执行 fused 的中位数为 {p['fused']['wall_ms'][0]:.2f} ms。这里未执行多会话回本扫描。
"""
    s+="""
## 6. 复核入口

在 support 目录执行 {t}python3 -B tables.py{t}。脚本核对图与原始索引指纹、按种子重建请求、逐进程对照点查及四种聚合结果摘要、重新计算容量和全部统计量。logs/*.jsonl 为每个图核的一行验证记录与 16 行新进程记录；logs/*.json.gz 是按查询顺序排列的逐请求纳秒数组；logs/summary.json 每组三元统计依次为中位数、最小值、最大值。

完整重跑需在同级新副本中运行，保留 ../gs/results/、../base/、../common/ 与规范化小图。复制 build.sh、main.cpp、project.hpp、driver.py、tables.py；执行下列命令，现有同名实验日志会阻止覆盖。

{t}{t}{t}bash
bash build.sh
python3 ../common/guard.py support-repeat-atlas -- flock ../common/bench.lock gen/support atlas > logs/atlas.json
python3 ../common/guard.py support-repeat-small -- python3 -B driver.py amazon dblp
python3 ../common/data_run.py pokec -- python3 -B driver.py pokec
python3 -B tables.py
{t}{t}{t}
"""
    return s.replace('{t}',chr(96))
if __name__=='__main__':
    if len(sys.argv)>1:
        for n in sys.argv[1:]:
            x=check(n);print(n,x['ratio'],x['fused_over_support'],x['wins']['four_ms'])
    else:
        d={n:check(n) for n in ['amazon','dblp','pokec']}
        (L/'summary.json').write_text(json.dumps(d,indent=2)+'\n')
        P('TABLES.md').write_text(md(d))
        print('Three matching input directories, 48 fresh processes, 36 point streams and 144 full ledgers.')
