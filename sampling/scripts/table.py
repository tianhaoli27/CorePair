"""Generate the timing rows for the separate measurement sheet from ordered suites."""
from pathlib import Path
import csv,sys
p=Path(__file__).resolve().parents[1]
v=list(csv.DictReader((p/'results/processed/V.csv').open()))
phase=list(csv.DictReader((p/'results/processed/phase-medians.csv').open()))
lines=[]
for g,k in [('livejournal8','LiveJournal 8'),('pokec8','Pokec 8')]:
 rows=[z for z in v if z['case']==g and z['method'] in ('seedonly','control')]
 assert [int(z['pct']) for z in rows]==[-1,1,10,50,100]
 if lines:lines.append(r'\midrule')
 for z in rows:
  b=int(z['pct'])
  cond=[r for r in phase if r['case']==g and int(r['pct'])==b]
  def fmt(u):return format(float(u),'.2f')
  a=[k if b==-1 else '',r'Seed' if b==-1 else str(b)+r'\%',format(int(z['q']),',d'),fmt(z['prep'])]
  a+=['--','--','--'] if b==-1 else [fmt(cond[0][nm+'_ms']) for nm in ('select_sort','replay_loop','extra')]
  a+=[fmt(z['cost']),format(100*float(z['recall']),'.0f')+r'\%',str(int(z['below']))]
  lines.append(' & '.join(a)+r'\\')
dst=p/'table-s2.tex'
text='\\begin{tabular*}{\\textwidth}{@{\\extracolsep{\\fill}}lrrrrrrrrr@{}}\n\\toprule\n& & & \\multicolumn{5}{c}{Time after singleton profiling (ms)} & \\multicolumn{2}{c}{Top 100}\\\\\n\\cmidrule(lr){4-8}\\cmidrule(l){9-10}\nCore & Fraction & Keys & Build & Select + sort & Replay & Correction & Total & Recall & Below\\\\\n\\midrule\n'+'\n'.join(lines)+'\n\\bottomrule\n\\end{tabular*}'+'\n'
if '--check' in sys.argv:assert text==dst.read_text()
else:dst.write_text(text)
print('Table S2. Ordered replay, 10 rows checked.')
