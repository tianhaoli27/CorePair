"""Independent antichain transfer. ID failure via Boolean OR, threshold via DP.
Everything retained is a minimal trigger of cardinality at most two."""
import itertools,json
from collections import Counter
count=Counter()
def minimize(C):
 if 0 in C:return {0}
 single=0
 for s in C:
  if s.bit_count()==1:single |= s
 return {s for s in C if s.bit_count()==1 or (s.bit_count()==2 and not s&single)}
def mul(A,B):return minimize({a|b for a in A for b in B if (a|b).bit_count()<=2})
def evaluate(cl,rows,m):
 K=[set() for _ in range(rows)]
 for it in range(rows+1):
  nextK=[z.copy() for z in K]
  for owner,tau,body in cl:
   h=len(body)-tau+1
   if h<=0:nextK[owner]={0};continue
   L=[{0}]+[set() for _ in range(h)]
   for a,b in body:
    bad={1<<i for i in range(m) if a>>i&1}
    for x in range(rows):
     if b>>x&1:bad.update(K[x])
    bad=minimize(bad)
    for j in range(h,0,-1):L[j]=minimize(L[j]|mul(L[j-1],bad))
   nextK[owner]=minimize(nextK[owner]|L[h])
  if nextK==K:return K
  K=nextK
 raise AssertionError('too many rounds')
def audit(cl,rows,m,ans):
 K=evaluate(cl,rows,m);count['systems']+=1
 for s,ref in ans.items():
  if s.bit_count()>2:continue
  pred=sum(1<<i for i,k in enumerate(K) if not any(a&s==a for a in k))
  assert pred==ref;count['states']+=1;count['row_checks']+=rows
  if s.bit_count()==2:
   a=s&-s;b=s^a
   for i in range(rows):
    if ans[0]>>i&1 and not ref>>i&1:
     excess=bool(ans[a]&ans[b]&(1<<i));assert excess==(s in K[i]);count['excess' if excess else 'base']+=1
def stress():
 # Two recursive paths are intact unless broken. Target survives if either path survives.
 for m in [4,8,16,32,64]:
  q=[]
  for i in range(2*m):q.append((i,1,[(1<<i,0 if i%m==0 else 1<<(i-1))]))
  q.append((2*m,1,[(0,1<<(m-1)),(0,1<<(2*m-1))]))
  z=evaluate(q,2*m+1,2*m)
  assert z[-1]=={(1<<x)|(1<<y) for x in range(m) for y in range(m,2*m)}
  count['two_path_pairs_'+str(m)]=len(z[-1])
if __name__=='__main__':
 import runpy
 from contextlib import redirect_stdout
 from pathlib import Path
 import io
 with redirect_stdout(io.StringIO()):runpy.run_path(str(Path(__file__).with_name('logic.py')),init_globals={'antichain_test':audit})
 stress();print(json.dumps(dict(count,errors=0),sort_keys=True))
