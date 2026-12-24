#!/usr/bin/env python3
"""Verify published counts, selection, and wall-clock summaries from recorded rows."""
import argparse,hashlib,zipfile
from pathlib import Path
import pandas as pd
p=argparse.ArgumentParser();p.add_argument('--replay',type=Path);a=p.parse_args()
r=Path(__file__).resolve().parent/'reference_results'
groups={'fixed_school':'work','adaptive_school':'work_sensitivity','fixed_office':'work_external','adaptive_office':'work_external_adaptive','college':'college'}
configs={g:pd.read_csv(r/'case_metadata'/d/'cases.csv') for g,d in groups.items()}
assert {g:len(c) for g,c in configs.items()}=={'fixed_school':15,'adaptive_school':15,'fixed_office':11,'adaptive_office':23,'college':40}
assert configs['fixed_school'].dataset.value_counts().to_dict()=={'HS':12,'PS':3}
def combined(name):return pd.concat([pd.read_csv(r/s/name) for s in ['contacts','college']],ignore_index=True)
b=combined('baseline.csv');s=combined('states.csv');guard=combined('guarded.csv')
assert len(b)==104 and b.case.nunique()==104
assert len(s)==1248 and s.verified.eq(1).all()
assert not s.duplicated(['case','alpha','budget']).any()
for g,c in configs.items():
 assert list(b[b.group==g].original_case)==list(c.case)
for case,x in s.groupby('case'):
 assert set(zip(x.alpha,x.budget))=={(k,b) for k in (-1,0,25,50,75,100) for b in (1,5)}
for _,x in guard.iterrows():
 y=s[(s.case==x.case)&(s.budget==x.budget)]
 eligible=y[y.train_all>=y[y.alpha==-1].iloc[0].train_all]
 best=eligible.sort_values(['train_hidden','train_all','alpha'],ascending=[False,False,True]).iloc[0]
 assert x.alpha==best.alpha and x.pin_ids==best.pin_ids
assert len(guard)==208
summary=pd.read_csv(r/'contacts/all_summary.csv')
g=guard.copy();g['alpha']='guard';allrows=pd.concat([s,g]);allrows.alpha=allrows.alpha.astype(str)
j=allrows.merge(b,on=['case','group','original_case'])
for _,row in summary.iterrows():
 q=j[(j.group==row.group)&(j.budget==row.budget)&(j.alpha==str(row.policy))]
 h,h0,aa,a0=q.held_hidden.sum(),q.held_H0.sum(),q.held_all.sum(),q.held_A0.sum()
 assert (len(q),h,h0,aa,a0)==(row.settings,row.H,row.H0,row.A,row.A0)
 assert abs(100*h/h0-row.H_rate)<1e-10 and abs(100*aa/a0-row.A_rate)<1e-10
o=pd.read_csv(r/'contacts/optimizer/optimizer.csv')
expected=[g+'_'+c for g in ('fixed_school','fixed_office','college') for c in list(configs[g].case[:3])+list(configs[g].case[-3:])]
assert list(o.case.drop_duplicates())==expected
assert len(o)==216 and o.verified.eq(1).all()
assert not o.duplicated(['case','budget','mode','rep']).any()
assert set(o['mode'])=={'implicit','deltaopt'} and set(o.rep)=={0,1,2} and o.alpha.eq(50).all()
for _,x in o.iterrows():
 y=s[(s.case==x.case)&(s.alpha==50)&(s.budget==x.budget)].iloc[0]
 for k in ['pin_ids','train_hidden','train_all','held_hidden','held_all','candidates','pruned','score_calls']:assert str(x[k])==str(y[k])
z=o.groupby(['case','budget','mode']).choose_ms.median().unstack()
ratio=z.deltaopt/z.implicit
assert len(ratio)==36 and f'{ratio.min():.2f}'=='1.34' and f'{ratio.max():.2f}'=='35.74'
with zipfile.ZipFile(r/'per_case_logs.zip') as f:
 assert f.testzip() is None
 m=f.read('MANIFEST.sha256').decode().splitlines()
 assert len(m)==424 and len(f.namelist())==425
 for row in m:
  h,n=row.split('  ',1);assert hashlib.sha256(f.read(n)).hexdigest()==h
if a.replay:
 for group,d in groups.items():
  path=a.replay/'work'/('college' if d=='college' else 'contacts/'+d)/'cases.csv'
  actual=pd.read_csv(path); expected=configs[group]
  if group=='fixed_school' and 'cohort' not in expected:
   assert actual.cohort.eq('fixed').all()
   actual=actual.drop(columns='cohort')
  pd.testing.assert_frame_equal(actual,expected,check_dtype=False)
 print('All five ordered case configurations match the replay.')
print('104 settings, 1,248 exact checkpoints, 208 guard decisions, 18 paired settings, 216 timing rows, 424 original per-case logs: PASS')
print('Paired median selection speedup: %.8f–%.8f (36 strata)'%(ratio.min(),ratio.max()))
print('Fixed and adaptive incidence-weighted rates:')
print(summary[(summary.budget==1)&summary.policy.isin(['-1','guard'])][['group','policy','H_rate','A_rate']].to_string(index=False))
