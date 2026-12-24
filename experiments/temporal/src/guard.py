"""Select a training-only policy with total rescue >= singleton baseline, maximize hidden rescue."""
import pandas as pd
import sys
from pathlib import Path
for f in sys.argv[1:]:
 r=Path(f); s=pd.read_csv(r/'states.csv'); b=pd.read_csv(r/'baseline.csv')
 guard=[]
 for (g,bu),a in s.groupby(['group','budget']):
  base=a[a.alpha==-1].set_index('original_case')
  guarded=[]
  for c,subset in a.groupby('original_case'):
   x=base.loc[c];eligible=subset[subset.train_all>=x.train_all]
   best=eligible.sort_values(['train_hidden','train_all','alpha'],ascending=[False,False,True]).iloc[0]
   assert best.train_hidden>=x.train_hidden and best.train_all>=x.train_all
   guarded.append(best);guard.append(best)
  y=pd.DataFrame(guarded).set_index('original_case').reindex(base.index);bb=b[b.group==g]
  print(g,bu,'alpha',dict(y.alpha.value_counts()),'H',round(100*y.held_hidden.sum()/bb.held_H0.sum(),2),'A',round(100*y.held_all.sum()/bb.held_A0.sum(),2),'baseline',round(100*base.held_hidden.sum()/bb.held_H0.sum(),2),round(100*base.held_all.sum()/bb.held_A0.sum(),2),'train >= both',len(y),'held >= both',((y.held_hidden>=base.held_hidden)&(y.held_all>=base.held_all)).sum())
 pd.DataFrame(guard).to_csv(r/'guarded.csv',index=False)
