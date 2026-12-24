"""Derive every aggregate from exact per-case counts. Does not select using held-out outcomes."""
from pathlib import Path
import pandas as pd
import sys
r=Path(sys.argv[1] if len(sys.argv)>1 else 'results/contacts')
r2=Path(sys.argv[2] if len(sys.argv)>2 else 'results/college')
grouped=[]
for p in [r,r2]:
 b=pd.read_csv(p/'baseline.csv'); a=pd.read_csv(p/'states.csv'); g=pd.read_csv(p/'guarded.csv');g['alpha']='guard';a=pd.concat([a,g]);a.alpha=a.alpha.astype(str)
 s=a.merge(b,on=['case','group','original_case'])
 s['H_single']=s.held_hidden/s.held_H0;s['A_single']=s.held_all/s.held_A0
 for (gp,bu,alpha),z in s.groupby(['group','budget','alpha']):
  grouped.append(dict(group=gp,budget=bu,policy=alpha,settings=len(z),H=z.held_hidden.sum(),H0=z.held_H0.sum(),A=z.held_all.sum(),A0=z.held_A0.sum(),H_rate=100*z.held_hidden.sum()/z.held_H0.sum(),A_rate=100*z.held_all.sum()/z.held_A0.sum(),H_macro=100*z.H_single.mean(),A_macro=100*z.A_single.mean(),hidden_nonzero=(z.held_H0>0).sum()))
pd.DataFrame(grouped).to_csv(r/'all_summary.csv',index=False)
q=pd.concat([pd.read_csv(p/'bench.csv') for p in [r,r2]])
v=q.groupby(['group','case','budget','mode']).agg(ms=('ms','median'),replays=('replays','first')).unstack('mode')
v['speedup']=v['ms']['DELTA']/v['ms']['IMPLICIT'];v=v.reset_index();v.to_csv(r/'paired_query_summary.csv',index=False)
o=pd.read_csv(r/'optimizer/optimizer.csv')
z=o.groupby(['group','case','budget','mode']).choose_ms.median().unstack()
z['speedup']=z.deltaopt/z.implicit;z.reset_index().to_csv(r/'optimizer_summary.csv',index=False)
