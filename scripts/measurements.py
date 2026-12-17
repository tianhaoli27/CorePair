"""Build the additional typeset measurements from the distributed CSV and JSON files."""
import csv, json, statistics, sys
from pathlib import Path
def rows(p):
    with (root/p).open() as f:return list(csv.DictReader(f))
def data(s):out.append(s.strip()+'\n')
def tab(caption,header,records,fmt=None,sections=None):
    data(r'\begin{measures}{'+caption+'}\n'+r'\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}}'+(fmt or 'l'+'r'*(len(header)-1))+'@{}}\n'+r'\toprule')
    data(' & '.join(header)+r'\\'+'\n'+r'\midrule')
    for i,record in enumerate(records):
        if sections and i in sections:data(r'\midrule')
        assert len(record)==len(header),record
        data(' & '.join(str(x) for x in record)+r'\\')
    data(r'\bottomrule'+'\n'+r'\end{tabular*}'+'\n'+r'\end{measures}')
def integer(x):return f'{int(x):,}'
def dec(x,n=2):return f'{float(x):,.{n}f}'
def name(case):
    kind,g,size=case.split('-')
    if g.startswith('star'):return 'Paths '+g[4:]
    if kind=='family':return 'Clique '+g[6:]
    k={'core':{'amazon':5,'astro':50,'grqc':8,'dblp':10},'truss':{'amazon':5,'astro':7,'grqc':4},'views':{}}[kind].get(g)
    return {'core':'C','truss':'T','views':'R'}[kind]+' '+{'amazon':'Amazon','astro':'AstroPh','grqc':'GrQc','dblp':'DBLP','alpha':'Alpha','epinions':'Epinions','otc':'OTC'}[g]+(' '+str(k) if k else '')+('*' if size!='0' else '')
root=Path(sys.argv[1]) if len(sys.argv)>1 else Path('lab')
direct=Path(sys.argv[2]) if len(sys.argv)>2 else Path('direct')
dest=Path(sys.argv[3]) if len(sys.argv)>3 else Path('src/measurements.tex')
out=[]
data(r'''\datahead{Minimal cuts across rows and input pairs}
$B-Q$ measures repeated row incidences and $Q-K$ counts positive pairs saved by key sharing.
''')
runs=rows('cut/summary.csv')
assert len(runs)==144
bygroup={}
for r in runs:bygroup.setdefault((r['sequence'],r['case']),{})[r['arm']]=r
counts=[];cost=[]
for j,((seq,c),group) in enumerate(bygroup.items(),1):
    p,l,g=[group[str(i)] for i in range(3)]
    assert all(len({x[key] for x in group.values()})==1 for key in ['sha','bank_sha','Q','B','M'])
    assert int(l['K'])==int(l['Q'])
    a={'stream':'I','bounded':'II','symbolic':'III'}[seq]
    key=f"{j:02d}"
    counts.append([key,a,name(c),p['nproc']]+[integer(p[k]) for k in ['bank','M','Q','B']]+[integer(x['K']) for x in [p,g]])
    def times(x):
        return [dec(x['work_ms_med'],3),dec(x['wall_ms_med']),dec(x['rss_max_MiB'],1)]
    cost.append([key,name(c)]+times(p)+times(l)+times(g))
assert len(cost)==48
tab(r'Inputs, singleton incidences $M$, interacting pairs $Q$, row incidences $B$ and keys $K$. L has $K=Q$ in every row. The last column gives G for I and II, S for III. The same bank and output fingerprints agree within every triplet.',
['ID','Set','Workload','$n$','Inputs','$M$','$Q$ (L)','$B$','$K$ (P)','$K$ (G/S)'],counts,'lllrrrrrrr',[18,40])
data(r'''\stage{Reading the workloads.}
C, T and R denote core, truss and roles. A star marks 2,048 inputs, otherwise the full bank applies. Paths and Clique give $L$ and $k$. Each arm has $n$ Xeon processes. Sets I, II and III stream, delay background scans and enable blocks, respectively.''')
data(r'''\datahead{When does a smaller label set reduce execution time?}
Compare within rows. Work includes preparation and evaluation. Wall adds input, checks, object destruction and exit.''')
tab(r'The 48 triplets in the same order as Table S5. Work and wall are medians in milliseconds. RSS is the maximum process peak in MiB. The rightmost arm uses G in rows 01--40 and S in rows 41--48.',
['ID','Workload','P work','P wall','RSS','L work','L wall','RSS','G/S work','G/S wall','RSS'],cost,'llrrrrrrrrr',[18,40])
data(r'''\stage{Checking each arm.}
Untimed runs compare full arrays in canonical row order. Timed processes fingerprint both arrays. The adjacency clock lies inside computation. Separate stage times and paired ratios are in \texttt{experiments/cut/summary.csv}.''')
data(r'''\datahead{Two recursive premises per triangle}
A truss witness survives exactly when both other edge rows of its triangle survive. If two tight edges share a triangle, losing either forces the other out. Monotonicity gives equal singleton exits in both directions. Taking the transitive closure through edges outside the bank is safe because those edges remain structural premises. Every eligible edge loses its own row, so equal exits also remove every direct read of the candidate. Tight grouping can refine the full exit partition. On Amazon's full bank P has 548,667 keys while grouping by complete exits gives 466,766.

\stage{Where overlap matters.}
Adding the lengths of two loss lists gives a necessary filter. A shared triangle can invalidate an apparent deficit, but many overlapping lists still lose enough distinct triangles to force an exit. A deficit is a row--group-pair incidence. Only after removing the row identifier do duplicate discoveries collapse to a single key.''')
graphs=['grqc','astro','dblp','amazon']
names=dict(zip(graphs,['GrQc 4','AstroPh 7','DBLP 5','Amazon 5']))
inv=rows('truss/inventory.csv')
tr=rows('truss/costs.csv')
order=lambda x: (int(x['want'])>0,graphs.index(x['graph']))
def tag(r):return names[r['graph']]+(' *' if r['bank']=='2048' else '')
tab(r'Triangle IDs lost across singleton profiles and the surviving boundary on each bank. False and true partition candidates with overlapping loss lists. A star denotes 2,048 edges.',
['Truss','Lost IDs','Length hits','Overlap','False','True','Deficits','Keys'],
[[tag(x)]+[integer(x[k]) for k in ['labels','candidates','with_overlap','rejected','surviving_overlap','events','K']] for x in sorted(inv,key=lambda x:(x['bank']=='2048',graphs.index(x['graph'])))],sections=[4])
tab(r'Four-run median times for the compact join in ms, with peak RSS in MiB. The kernel includes executor setup and finalization. The process also builds the truss from the normalized input.',
['Truss','Profile','Join','Replay','Kernel','Wall','RSS','$Q$','$B$'],
[[tag(r)]+[dec(r[k+'_ms_median']) for k in ['profile','join','replay','kernel','wall']]+[dec(float(r['rss_kib_max'])/1024,1),integer(r['Q']),integer(r['B'])] for r in sorted(tr,key=order) if r['mode']=='compact'],sections=[4])
records=[]
for r in sorted(tr,key=order):
    if r['mode']!='rollback':continue
    def other(mode):return next(x for x in tr if x['graph']==r['graph'] and x['want']==r['want'] and x['mode']==mode)
    t,p=other('tight'),other('compact')
    assert t['ledger_sha']==r['ledger_sha']==p['ledger_sha']
    records.append([tag(r)]+[integer(u['second']) for u in [r,t,p]]+[dec(u['wall_ms_median']) for u in [r,t,p]]+[dec(min(float(t['wall_ms_median']),float(r['wall_ms_median']))/float(p['wall_ms_median']))+r'$\times$'])
tab(r'Executed second deletions after containment skips, followed by median process time in ms. Gain uses the faster rollback path. GrQc alone has full-bank measurements of both pairwise paths.',
['Truss','Pair calls','Tight calls','Join calls','Pair','Tight','Join','Gain'],records)
data(r'''\stage{Where memory goes.}
AstroPh has 198,050 input edges and 1,296,832 surviving triangles. Amazon has 925,872 edges but only 292,189 surviving triangles. The corresponding triangle buffers occupy 50.95 and 23.68\,MiB, and boundary postings follow lost IDs. With only 2,048 inputs, the RSS ordering reverses as the graph arrays and dense output account for more of the peak.

\stage{A dense limit.}
In $K_{k+1}$ each edge has one unit of triangle slack. Two adjacent deletions remove distinct triangles from a surviving edge at their common endpoint. Two disjoint deletions remove distinct triangles from an edge joining their endpoints. Thus every pair interacts, and a tight-group join has $Q=K=\binom{m}{2}$. Disjoint copies of $K_4$ at $k=3$ still have one key per positive pair, but all cross-component pairs disappear.''')
data(r'''\datahead{Direct export of the effective edge directory}
The default edge has no singleton loss and contributes to no excess list. To see why the resulting directory is minimal for this default, suppose an omitted edge has a singleton loss. A singleton request distinguishes it immediately. If it is silent but has an interacting partner, that pair distinguishes it from a default. Conversely, a silent edge with no interaction always returns just its partner's singleton result.

\stage{Algebra and construction.}
Let $P$ be the union of all active group members, the silent sides of positive AS products and all members of nonempty SS stars. For row $v$ write $M_{1,v}$ and $M_{2,v}$ for the sum and sum of squares of its singleton weights. With $T$ the total weight, the singleton-covered part splits into cross pairs and pairs internal to the singleton set:
\[
 M_{1,v}(T-M_{1,v})+\frac{M_{1,v}^2-M_{2,v}}{2}
 =T M_{1,v}-\frac{M_{1,v}^2+M_{2,v}}{2}.
\]
The remaining term $b_v(t)$ reads only $P$. A default edge can therefore change a total by changing $T$ whenever a positive singleton cause exists. A general external vector without its total requires a scan in the worst case. If all singleton masses vanish, the dependency disappears.

The exporter provisionally counts silent edges by endpoint degree sum. The first AS or SS use marks an edge and debits its bucket once, even if the edge participates in two stars. Two distinct edges share at most one star in a simple graph. Rank within the marked set preserves order for AS searches. Each 64-ID word carries its prefix count. A population count locates the marked record in constant time. At $m<2^{31}$, three 32-bit fields encode the group or first star, second star and degree sum. Missing IDs require no lookup beyond the bitmap. Endpoints still come from the graph.

If $Z$ counts the original thirteen arrays without their separate metadata, $c$ counts stars and $d$ counts populated default buckets, the single compact file has
\[
 Z-12m-4c+12\lceil m/64\rceil+12|P|+8d+200\quad\text{bytes}.
\]
The last term holds the header, identity and lengths. The comparison below charges both layouts for complete files. The directory alone uses $O(\lceil m/64\rceil+|P|+d)$ words. Common factors and output rows are additional. For the full bank of $K_{k+2}$ every edge lies in a star, so even an exact support map need not save space.''')
oldroot=root;root=direct
cap=rows('results/capacity.csv'); cn={'amazon5':'Amazon 5','dblp10':'DBLP 10','pokec8':'Pokec 8','pokec24':'Pokec 24'}
cases=list(cn)
tab(r'Complete sizes include metadata. The percentage is the share of edges needing an individual record. The inverse ratio uses exact file lengths before rounding.',
['Core','$m$','$|P|$','Effective','$d$','Standard MiB','Direct MiB','Ratio'],[[cn[x['case']],integer(x['m']),integer(x['live']),dec(100*int(x['live'])/int(x['m']))+r'\%',integer(x['buckets'])]+[dec(int(x[a])/2**20) for a in ['old','compact']]+[dec(x['ratio'])+r'$\times$'] for x in cap])
st=rows('results/stages.csv'); sm={(x['case'],x['mode'],x['field']):float(x['median']) for x in rows('results/summary.csv')}
modes=[(c,m) for c in cases for m in ['standard','direct']]
def label(c,m):return cn[c]+' '+('S' if m=='standard' else 'D')
def mid(c,m,k):return statistics.median(float(x[k]) for x in st if x['case']==c and x['route']==m)
tab(r'Exporter clocks in ms over four builds per layout. S uses the standard writer with fused projection. D writes the compact file directly for support projection. Stage medians need not add to the process median.',
['Core','Load','Core build','Select','Profile','Query','Finalize','Wall','Peak MiB'],[[label(c,m)]+[dec(mid(c,m,k+'_ms'),3 if k=='selection' else 2) for k in ['load','core','selection','profile','query','result_finalize','process']]+[dec(sm[c,m,'build_mib'],1)] for c,m in modes])
data(r'''\stage{Correctness.}
Independent peeling checks every singleton and all interacting pairs in both orders. All other pairs follow from the boundary certificate. Each core also receives 4,096 point checks and all 8,128 pairs on a 128-edge bank. Across 1,253 Atlas graphs, 3,126 nonempty cores give 157,886 pair checks and 12,504 ledgers over four policies. The readers agree on every returned row.

\datahead{Reopening an index and changing weights}
Each layout has four independent builds. Each build supplies four fresh service processes that reopen the same files. Graph and array bytes use memory-backed files. Cold here describes the process and reader state. The build clocks start at normalized edges. Each reader retains all four output vectors and computes their fingerprints.''')
def strows(fields,digits):
    return [[label(c,m)]+[dec(sm[c,m,k],d) for k,d in zip(fields,digits)] for c,m in modes]
tab(r'First reader per build, medians in ms except service RSS in MiB. Batch includes copying 4,096 results. Stages sum open, batch and four projections within each run. Process includes weight creation, hashing and exit.',
['Core','Open','Batch','Unit','Inverse','Supplied','Skew','Stages','Process','RSS'],strows(['open_ms','queries_ms','unit_ms','inverse_ms','supplied_ms','skew_ms','session_ms','process_ms','service_mib'],[2,3,2,2,2,2,2,2,1]))
data(r'''\stage{Why projection savings vary.}
Unit weights use $T=m$. The inverse policy uses $\max(1,\lfloor65536/j\rfloor)$ for endpoint degree sum $j$, which the histogram aggregates exactly. Supplied weights include zero and the unsigned 32-bit maximum. The skewed policy generates 256, 16 or 1 by edge ID. Both latter policies touch the full domain. On Pokec 24 opening becomes much faster while the skewed projection costs slightly more.''')
tab(r'Point decoding in $\mu$s. Each reader processes 2,048 certified interactions followed by 2,048 uniform pairs. Each cell is the median of four nearest-rank quantiles, with four decimal places to preserve half-nanosecond medians.',
['Core','Certified P50','Certified P99','Uniform P50','Uniform P99','Rows returned'],[[*r,integer(float(sm[c,m,'rows']))] for (c,m),r in zip(modes,strows(['cert50_us','cert99_us','uniform50_us','uniform99_us'],[4]*4))])
paired={(x['case'],x['field']):x for x in rows('results/paired.csv')}
tab(r'Cumulative wall times in ms include the build once and each complete reader. Wins count rounds with a smaller D total. The final column gives the interval of paired savings on the first session, S minus D.',
['Core','First','Through 2','Through 3','Through 4','D wins at 1/2/3/4','First saving (ms)'],[[*r,' / '.join(paired[c,'wall'+str(j)]['direct_lower'] for j in range(1,5)) if m=='standard' else '', ' to '.join('$'+dec(paired[c,'wall1'][k],1)+'$' for k in ('low_ms','high_ms')) if m=='standard' else ''] for (c,m),r in zip(modes,strows(['wall'+str(j) for j in range(1,5)],[2]*4))])
data(r'''\stage{Construction versus conversion.}
A converter that reads the standard index must first pay for that index. In the separate Pokec 24 conversion control, the median conversion interval is 102.983\,ms inside a 246.013\,ms process. Direct export avoids this intermediate representation entirely. On Pokec 8 its build peak increases by about 14.4\,MiB even as the service peak drops by 217.5\,MiB. Reader and writer therefore place different demands on the memory budget.''')
root=oldroot
data(r'''\datahead{Point explanations and independent maintenance}
Uniform pairs seldom exercise a correction. To measure the work of an explanation, we select uniformly from the interacting pairs alone. Enumerate the disjoint AA and AS products and the unordered pairs of each silent star. Prefix sums of their cardinalities define an exact rank space. Floyd sampling without replacement at seed 7117 selects 2,048 ranks per core. Map each rank back to its pair and randomize orientation. The resulting mix reflects the underlying support sizes.

For each pair an independent synchronous peel computes both singleton closures and the joint closure. The joint result must contain an additional row. Both GS deletion orders and Plan C return the same sorted original vertex IDs as the oracle. Each timed process warms up once and then traverses the same shuffled trace. Each route copies and fingerprints the results separately. GS includes callback filtering, ID mapping and sorting before journal rollback.''')
gs=json.loads((root/'gs/results/summary.json').read_text())['points']
gg=[(cn[k],gs[k[:-1] if k=='amazon5' else k[:-2]]) for k in ('amazon5','dblp10','pokec24')]
tab(r'Certified requests in natural proportions. Each core contributes exactly 2,048 distinct unordered pairs and both deletion orders agree with peeling.',
['Core','Vertices','Edges','Interactions','AA','AS','SS','Rows'],[[n,integer(x['gate']['vertices']),integer(x['gate']['edges']),integer(x['Q'])]+[integer(x['gate'][k]) for k in ['aa','as','ss','rows']] for n,x in gg])
def pt(x,k):return ' / '.join(dec(x[k+y+'_us'][0],3) for y in ['50','99'])
tab(r'Resident P50 / P99 in $\mu$s. Quantiles use nearest ranks inside each process and medians across three independent processes. The last column adds reset to the same request before taking quantiles.',
['Core','C decode','GS query','GS reset','GS with reset'],[[n,pt(x['planC'],'total')]+[pt(x['callback'],k) for k in ['query','reset','total']] for n,x in gg])
tab(r'Whole build process and reader open versus GS graph input, extraction and initialization, in ms. Each batch sums measured service over 2,048 requests, including GS reset.',
['Core','C build','C open','GS core','GS init','C batch','GS batch'],[[n,dec(x['build']['wall_ms'][0]),dec(x['planC']['init_ms'][0]),dec(x['callback']['precore_ms'][0]),dec(x['callback']['init_ms'][0])]+[dec(x[k]['total_ms'][0],3) for k in ['planC','callback']] for n,x in gg])
data(r'''\stage{When does a batch repay construction?}
Including construction, C pays 118.56, 31.05 and 697.09\,ms more at startup than GS, summing unrounded medians. A single batch saves only 8.276, 11.082 and 17.438\,ms. When the file already exists, opening it costs less than starting GS on every core.

\stage{An entire bank poses a different question.}
Each worker owns a separate state. GS reuses a first deletion and undoes later changes. GrQc has only one interaction, against 57 on Amazon and 56 on DBLP. Eight workers reverse the ordering on the small GrQc bank.''')
tab(r'Paired aggregate processes on the same Xeon. Median times from launch through exit include graph preparation and the output fingerprint. Ratios use unrounded times.',
['Core','Edges','Threads','Plan B (ms)','GS (ms)','GS / B'],[['GrQc 8','90',1,'8.45','22.31','2.64'],['GrQc 8','90',8,'40.38','21.90','0.54'],['Amazon 5','2,048',1,'69.89','1,813.48','25.95'],['Amazon 5','2,048',8,'106.49','574.63','5.40'],['DBLP 10','2,048',1,'75.16','15,749.23','209.54'],['DBLP 10','2,048',8,'138.40','3,500.64','25.29']])
data(r'''\datahead{A class count cannot predict the value of grouping}
A safe dictionary replaces several inputs with one representative, but it saves a replay only when those inputs have partners. In the controlled graph, 48 cycles of length nine contribute 432 active inputs and 48 classes. Adding observer rows changes the partners while holding the 88.89\% reduction fixed. With no observers the dictionary saves zero keys. With 48 observers it saves 4,608.

\stage{Decision rule.}
For $A\ge2$ active facts, partition ordered IDs into $h=\min(A-1,\lceil\sqrt A\rceil)$ contiguous strata and sample one per stratum using seed 7117. Otherwise omit the dictionary. For a sampled fact with empty surviving damage, inspect its exited tight clauses for an earlier equivalent input and verify the full singleton vector. If such a predecessor exists, count distinct active and silent partners $P_i,S_i$ and assign
\[
 z_i=\tfrac12\sum_{j\in P_i}(1+|F_i|+|F_j|)+|S_i|(1+|F_i|).
\]
Charge zero otherwise. Multiply each score by its stratum size and sum. This estimates a work proxy, since the number of partner keys alone does not measure the cost of a cascade. With $b$ the bit width of $A$, $L$ boundary entries and $N_c$ clauses, charge $A b+2\sum_i|F_i|+L+N_c$ for grouping. Charge probes by operations with a budget $H=hb^3$. The full probe groups if it finishes and the score exceeds grouping plus probe cost. The early rule can also group at a completed stratum once the accumulated score exceeds grouping plus $H$.''')
er=rows('gate/early_structure.csv')
tab(r'Controlled nested roles with the early rule. The reduction in classes is identical across all rows. Observers increase only the opportunity to reuse work.',
['Observers','Active','Classes','Without','With','Keys saved','Samples','Decision'],[[x['case'][4:].split('-')[0],x['A'],x['C'],integer(x['K_never']),integer(x['K_always']),integer(int(x['K_never'])-int(x['K_always'])),x['h'],'Group' if x['choice']=='Always' else 'Skip'] for x in er if x['cohort']=='control'])
data(r'''\stage{Transfer across views.}
The full rule uses positive, signed and outgoing-cycle roles on Alpha, OTC and Epinions. The early rule uses alternating roles on the same three graphs. With all node labels zero, a department cycle has no baseline rows and a nested department view reduces to outgoing-cycle support. We keep those controls separate. A full rotation covers all six orders of the fixed and adaptive policies. Each ratio divides a process median by the faster fixed median on that same view and clock. All probes are charged.''')
rr=[]
for f,co in [('cost','real'),('early','alt'),('early','correlated'),('early','empty'),('early','control'),('early','regression')]:
    z=rows('gate/'+f+'_regret.csv')
    def reg(m,k):
        r=next(r for r in z if r['cohort']==co and r['method']==m and r['metric']==k)
        return dec(r['median'],3)+' / '+dec(r['maximum'],3)
    for k in ['query','wall']:
        rr.append([dict(real='Full, held out',alt='Early, held out',correlated='Correlated',empty='Empty',control='48 cycles',regression='32 observers')[co],k,{'real':9,'regression':1}.get(co,3)]+[reg(m,k) for m in ['Always','Never','Adaptive']])
tab(r'Within-view time ratios, median / maximum across cases. Nearest-rank P95 equals the maximum in these small sets. Ratios below one can arise because the adaptive policy runs separately.',
['View set','Clock','Cases','Always','Never','Adaptive'],rr,'llrrrr',[2,4,6,8,10])
data(r'''\stage{Why early stopping is insufficient.}
The full probe exhausted its budget on a separate 32-observer case and missed profitable grouping. The early rule accepted after five samples on that case. Yet on all three independent alternating views it selected no dictionary, and the worst query ratio rose to 1.067 compared with 1.000 for never grouping. The native Pokec comparison is separate from these held-out views.

\datahead{Separating query clocks from process clocks}
A query clock starts from a compiled view or an extracted core, whereas a process includes the work required to reach that state and to release it. Pairing observations by repetition preserves fluctuations shared by adjacent processes. For a stage breakdown of a process median we use the record at the middle wall time, averaging both middle records when the count is even.

\stage{Directed Pokec.}
The same executable rotates the bit dictionary, no dictionary and the adaptive rule on CPU 0. All three reproduce a 15,087,443-byte ledger for 30,622,564 arcs, 2,214,247 rows and 46,943,988 witnesses. Each of the 510,665 active inputs has its own class and every route evaluates 411,819 keys. Query time includes weight input through the projection fingerprint. The process clock starts before fork and ends after the child exits.''')
z=rows('gate/pokec_cost/comparison.csv')
tab(r'Three paired runs on Xeon, medians in seconds. The last column uses the lower fixed query median as denominator. The rule that wins the process clock has a different compilation cost.',
['Policy','Query','Process','Query ratio'],[[name0]+[dec(float(next(r for r in z if r['metric']==k and r['policy']==m)['median_ms'])/1000,3) for k in ['query','wall']]+[dec(next(r for r in z if r['metric']=='query' and r['policy']==m)['ratio_to_Oracle'],3)] for m,name0 in [('Never','No dictionary'),('Always','BIT'),('Gate','Adaptive')]])
data(r'''\stage{Why separate drivers cannot identify the dictionary effect.}
The ablation executable retains the graph and builder through output. The residual-comparison executable releases the graph before querying and charges local destruction inside its query interval. Only the former contains the bit-only switch. Its full signature, BIT and no-dictionary wall medians are 29.811, 28.720 and 22.117\,s. The other executable uses the full signature for its 25.752\,s reference. These clocks describe different lifetimes. The paired single-executable comparison above fixes that ambiguity.

\stage{Two reversals on undirected graphs.}
In six Pokec 8 trials the median paired process ratio A/B is 1.033, although the ratio of separate medians is 0.981. The sixth B process spends 331.040\,ms more on reading and CSR. For DBLP 10, grouping by silent center reduces the joint loop from 0.7510 to 0.0676\,ms. All five service intervals improve. In the middle process records the outer cost alone rises from 5.113 to 7.164\,ms, with additional variation in the input prefix.''')
ps=rows('provenance/results/pairs.csv')
q=[]
for test,clock,name0 in [('pokec8_65536','kernel','Pokec kernel, A minus B'),('pokec8_65536','wall','Pokec process, A minus B'),('dblp10_focus','service','DBLP service, grouped minus raw'),('dblp10_focus','wall','DBLP process, grouped minus raw')]:
    xs=[float(v['after_minus_before_ms']) for v in ps if v['clock']==clock and v['test']==test]
    assert len(xs) in [5,6]
    q.append([name0]+['$'+dec(x,3)+'$' for x in xs]+['---']*(6-len(xs)))
tab(r'Within-pair differences in ms, in recorded order. For Pokec the bank has 65,536 edges. DBLP has five randomized blocks and compares individual eligible pairs with their center closures.',
['Clock','1','2','3','4','5','6'],q)
data(r'''\stage{Amazon 5-truss object lifetimes.}
The bounded propagator comparison on 2,048 edges yields 66 keys for both P and G. Work measures preparation and compute, while the process additionally includes input, verification, release and exit. The original P release intervals are 304.824, 28.009 and 279.516\,ms in order. G records 41.408, 37.364 and 51.609\,ms. In six separate alternating processes per route we measured object scopes with a lightweight clock. The table reports the median of each component and the median within-run adjacency fraction.''')
tab(r'Destruction spans return of the answer to the caller. The common adjacency structure retains capacity for 925,872 input edges. Timings in ms exclude the separate heap-counting instrumentation.',
['Route','Release','Range','Engine or model','Adjacency','Share'],[['P','26.308','22.672--36.941','0.181','24.653',r'93.08\%'],['G','37.515','34.069--39.613','1.070','29.677',r'80.05\%']])
data(r'''These observations identify the ordinary cost center. The two long intervals occurred outside the instrumented runs, so the table cannot assign them to a particular object.

\datahead{Thread scaling and independent checks}
\stage{Where more workers stop helping.}
OpenMP can divide profiling, the boundary join and replay among workers. Input, core extraction and serial data preparation remain on the process path. On Pokec 8 the parallel regions occupy only 5.10\% of the single-thread wall time. Even eliminating all of that work gives an ideal speedup of $1/(1-0.0510)=1.054$ with other costs fixed. On Pokec 24 the corresponding share is 10.44\%, giving a ceiling of 1.117. Improving an individual loop by a factor of four therefore need not produce a large process improvement.''')
para=rows('parallel/summary.csv')
trials=[]
for rev,c,n in [('v1','Amazon 5','Initial'),('v2','Amazon 5','Revised'),('v2','Pokec 8','Revised'),('v2','Pokec 24','Revised')]:
    def timing(t,k):return float(next(x['median'] for x in para if x['core']==c and x['revision']==rev and x['metric']==k and x['method']==str(t)))
    for k in ['kernel','wall']:
        trials.append([c,n,k]+[dec(timing(t,k)) for t in [1,2,4,8]]+[dec(timing(1,k)/timing(8,k),3)])
tab(r'OpenMP medians over four processes per thread count, in ms. Ratios use unrounded one-thread and eight-thread times within the same implementation. The separate serial comparator is excluded from these ratios.',
['Core','Loop','Clock','1 thread','2 threads','4 threads','8 threads','1 / 8'],trials,'lllrrrrr',[2,4,6])
data(r'''\stage{Why the kernel and process differ.}
At eight threads the Pokec 8 boundary join and replay accelerate by factors of 3.40 and 3.90. Posting construction and local reductions remain serial. The four-thread kernel median of 85.09\,ms is lower than the eight-thread median of 115.36\,ms. On Pokec 24 replay falls from 131.92 to 33.81\,ms. Each Pokec core includes an eight-thread trial slower than its paired one-thread process. The two Amazon implementations changed several loops together. The 72 processes include both Amazon batches and the four additional serial runs per Pokec core.

\stage{Guarded residual aggregation.}
The independent implementation computes connected components directly after each first deletion. It reproduces the weighted ledger for every Atlas setting without relying on the production disjoint set. The 85 graphs yield 378 graph--threshold settings and four policies, or 1,512 ledgers with 3,688 rows. Twenty totals exceed the unsigned 64-bit limit. Four custom masks include an empty bank and maximum 32-bit weights. Cross-row deduplication occurs 84 times, and 192 silent edges require a choice between two newly tight endpoints. The run records 296 residual buckets, 264 additional bucket members, 120 row debits and 952 centers.

The direction condition on $j$ charges each active pair once. A separate stamp per first group suppresses duplicates across certifying rows. Install all tight-component unions before inserting any silent edge, so that a late union cannot split an existing bucket. If both endpoints qualify, use the smaller ID. After peeling one representative, subtract each active member's own covered rows $F_j\setminus F_i$. This removes its entire contribution when the length guard admitted a false positive, even if another member of the bucket did interact.

\stage{Two boundary cases.}
Two triangles joined by a two-edge path at $k=2$ provide a redundant second seed. The first closure removes rows $\{0,1,2,3\}$ and the second singleton removes only $\{3\}$. The guard passes but the seed is gone. In a 20-vertex 4-core, two closures both lose neighbor 12 at row 13 with slack one. Their lengths pass the guard although the union has size one. The conditional peel removes six rows already covered by the second singleton. The debit cancels that mass exactly under weights 7 and 11.

\stage{Reproduction.}
The \texttt{experiments} directory includes the propagation, truss and substitution tests under \texttt{cut}, \texttt{truss} and \texttt{equiv}. The \texttt{directory} module supplies writer and reader timings. The other paired controls are under \texttt{experiments}. Tables can be regenerated from local records without collecting new timings.''')
dest.write_text('\n'.join(out))
