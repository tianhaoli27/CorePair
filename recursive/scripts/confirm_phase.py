"""Hold the primary brackets fixed. Start a second cohort at both endpoints and two outside controls."""
import statistics
from common import *
for g,flanks in [('otc',(.05,.25)),('epinions',(.02,.05))]:
 n,m,raw=info(g);bb=[json.loads(x) for x in Path('results/phase-brackets.jsonl').read_text().splitlines()]
 ks={int(m*y) for y in flanks}
 for r in bb:
  if r['graph']==g and r['A']=='ROLE':ks.update((r['lower']['bank'],r['upper']['bank']))
 for k in sorted(ks):
  bank=Path('work/policies')/g/f'n{k}.w';assert bank.exists()
  modes=['ROLE','IMPLICIT','WIDTH'];samples={v:[] for v in modes}
  for rep in range(8):
   for j,mode in enumerate(modes[rep%3:]+modes[:rep%3]):
    r=run(exe(g,'nested',mode,[bank]),'results/phase-confirm.jsonl',0,graph=g,total=m,view='nested',mode=mode,rep=rep,order=j,bank=k)
    dg=metrics(r)[0]['fingerprint']
    if j==0:want=dg
    assert dg==want
    if rep:samples[mode].append(r['wall_ns'])
  log('results/phase-confirm-medians.jsonl',dict(graph=g,bank=k,percent=100*k/m,ms={mode:statistics.median(v)/1e6 for mode,v in samples.items()},role_wins={b:sum(x<y for x,y in zip(samples['ROLE'],samples[b])) for b in ['IMPLICIT','WIDTH']}))
