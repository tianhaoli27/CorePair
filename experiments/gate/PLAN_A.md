# Plan A · Guarded residual aggregation

输入是简单无向 $k$-core $H$ （$k\ge 1$）与每条核内边的非负 32 位权重 $t_e$。掩码外与零权边不参与查询，但仍提供图结构支持。$D=\{e:t_e>0\}$，$s_v=\deg_H(v)-k$。$M(B)=(\sum_{e\in B}t_e,\sum_{e\in B}t_e^2)$，$Z(M)=(M_1^2-M_2)/2$。所有矩和质量使用原实现的 128 位无符号算术。$A_v$ 为导致 $v$ 单删退出的边矩，$b_v$ 为仅双删引起的退出总权。两者初始为零。

十行伪代码。第 4–8 行在第 3 行循环内，第 7–8 行逐桶执行，第 3 行每次迭代结束时回滚。$D_i$ 是原图上按度 $k$ 连通分量分出的活跃输入类，$q_i$ 取该类的一枚度 $k$ 种子，$w_i=M_1(D_i)$。$S$ 是静默边，$S_v$ 是其中与 $v$ 关联者。$L_i(v)$ 只在单删 $i$ 后仍存活的行上定义。新紧点满足原度大于 $k$ 且剩余度恰为 $k$。

~~~text
1  Form degree-k components on H. Partition D into active classes Di and silent edges S.
2  For each i profile one edge → Fi,Li. Add M(Di) to A[Fi]. Post (i, |Li(v)|) by v, longest first.
3  For each i install Hi = H − Fi. Start fresh buckets and a local DSU on surviving tight vertices.
4    For each newly tight v, union it with every tight neighbor, reusing all surviving old roots.
5    Add once per j>i with qj ∉ Fi and ∃v∉Fi∪Fj with |Li(v)|+|Lj(v)|>sv the active mass wj to bucket(root(qj)).
6    Add te for each surviving e=vu in S with v newly tight and (u slack in Hi or v<u) to bucket(root(v)).
7    For each bucket T peel its representative once on Hi → Y. Add wi · mass(T) to b[Y].
8      For each active j in T subtract wi · wj from b[Fj ∖ Fi]. Clear local buckets and undo Hi after all T.
9  For each v with sv=1 and |Sv|≥2 peel any two incident silent inputs on H → C. Add Z(M(Sv)) to b[C].
10 Return (A[v].sum, b[v], Z(M(D)) − Z(M(D)−A[v]) + b[v]) for every v.
~~~

## 逐段源码定位

|行号|相对项目根目录路径|核对要点|
|---|---|---|
|1–2|mixed/weighted_rca.cpp:22–57，143–157|度 $k$ 连通分量基于全部核边；按正权重选种子与质量，建立单删余边界的倒排长度。|
|3–4|mixed/weighted_rca.cpp:59–81，mixed/guarded_primitives.hpp:1–57|删首边会损失至少一个端点，$H_i$ 无需再次显式删除首边。存活的旧度 $k$ 分量保持完整，只联结新紧点，使用 epoch 隔离。|
|5|mixed/weighted_rca.cpp:83–105|源码仅扫描 $L_i$ 非空的边界行。$L_j$ 对存活行至多用尽松弛度，因此完整长度条件也必有 $L_i$ 非空。降序表遇到长度不足提前停。seen[j] 按 i 去重，跳过已退出种子。|
|6|mixed/weighted_rca.cpp:69–80，106|候选边在扫描紧点时收集，等全部 union 完成再入桶。静默边两个端点同为剩余紧点时只认编号小者；权重只加一次。|
|7–8|mixed/weighted_rca.cpp:107–124|每桶以最先加入的有效成员作为代表。残余重放死亡集合 Y 包含每个存活 $F_j$ 分量；校验时间戳及余额后逐成员抵消。|
|9–10|mixed/weighted_rca.cpp:125–140，171–180，weights/weighted.cpp:77–83|按星心一次剥离；不重复计入静默边平方项。每顶点把所余边集的对矩从全体对矩扣除，再加 b。|

## 关键边界

长度守卫是必要筛选条件，不直接证明交互。活跃 $j$ 的旧种子被第一次闭包删除时，整组代表边在 $H_i$ 中已经失效，因此可跳过。所有保留的同桶代表触及同一剩余度 $k$ 分量。在 $H_i$ 上，它们删除后都产生同一条件退出集 $Y$。双删真正新增的退出集为 $Y\setminus(F_j\setminus F_i)$，静默成员取 $F_j=\varnothing$。第 7、8 行恰好逐成员完成这个差集，长度假阳性即使和真阳性同桶也净记零。$j>i$ 与 seen 分别消除方向重复和跨行重复，双端静默归属消除新紧边重复，星心唯一性保证第 9 行不重数。残余桶以首删后的紧分量计数，原始 AA 和 AS 键以首删前的类计数。

## 伪代码的可执行检验

`check_plan.py` 用小图等价的连通分量重算代替稀疏并查集，保持上述十行的候选判定、桶内逐项扣账和权重计算。逐份重新生成加权账本，按原 CSV 格式比较 SHA-256。与 `mixed/results/atlas_ledgers.csv` 的独立穷举、编译版条件残余和因子投影三列同时一致，共 85 张图、378 组图与阈值组合、4 个权重策略、1,512 份账本、3,688 行，其中 20 行总计超出 64 位。另核对 `mixed/results/atlas.json` 的 4 组自定义位图输入，含零库与 32 位最大权重，全部一致。这一步复算的是伪代码与原始账本，未重跑历史 C++ 性能实验。

常规用例实际出现 84 次守卫跨行重复、192 次静默双紧端归属、296 个残余桶、264 个同桶附加成员、120 次逐行扣账、952 个星心，见 `logs/plan.json`。两条未被这批计数覆盖的分支另由 `check_guard.py` 构造确定性输入，用逐对直接剥离核对，见 `logs/edge-cases.jsonl`。

* 7 点 2-core 在两个三角形之间用一条两边路径相连。首删触发退出集 {0,1,2,3}，第二单删只退出 {3}。长度条件命中，但第二种子已经退出，残余无需重放。
* 20 点 4-core 里两个四团各有两个缓冲点，两个闭包共享损失行 12。行 13 的松弛度为 1，两份长度都是 1，丢失的却都是同一邻居 12。守卫会交出一个候选，条件剥离后恰好扣回另外六行的旧单删贡献。权重 7 和 11 的双删得到零额外质量，直接剥离结果相同。

