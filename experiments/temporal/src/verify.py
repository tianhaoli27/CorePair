import pandas as pd
from pathlib import Path
rt=Path('.')
def eq(x,y,exclude):
 a=pd.read_csv(x);b=pd.read_csv(y)
 cols=[c for c in b.columns if c not in exclude]
 pd.testing.assert_frame_equal(a[cols],b[cols],check_dtype=False)
for output,reference in [('results/contacts','reference_results/contacts'),('results/college','reference_results/college')]:
 for file in ['baseline.csv','states.csv','bench.csv','guarded.csv']:
  eq(rt/output/file,rt/reference/file,{'query_ms','choose_ms','ms'})
eq(rt/'results/contacts/optimizer/optimizer.csv',rt/'reference_results/contacts/optimizer/optimizer.csv',{'query_ms','choose_ms','ms'})
print('All reproducible non-timing fields match reference outputs.')
