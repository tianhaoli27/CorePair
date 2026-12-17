"""Recover exact ordered row digests independently of the experimental solver."""
from pathlib import Path
import os,sys,struct,json,hashlib,fcntl,time
R=Path(__file__).absolute().parents[1]
sys.path[0:0]=[str(R/'base/scripts'),str(R/'base/spectrum')]
from identities import verify_records
from verify_spectrum import old_ledger
with (R/'common/bench.lock').open('a') as f:
 fcntl.flock(f,fcntl.LOCK_EX)
 verify_records()
 data=[]
 for r in json.loads((R/'base/spectrum/raw/ledger_references.json').read_text()):
  g,k=r['graph'],r['k']
  if g=='livejournal':continue
  textsha=hashlib.sha256();binsha=hashlib.sha256()
  n=0;last=-1;m=0;B=0;N=0;H=0
  packed=struct.Struct('<IIQQQ')
  with old_ledger(g,k,R/'base/history') as reader:
   line=reader.readline()
   assert line.rstrip()==b'vertex,d_core,a_single,b_union_correction,all_pair_losses'
   textsha.update(line)
   for l in reader:
    textsha.update(l);v,d,a,b,count=map(int,l.split(b','))
    assert v>last and d>=k
    last=v;m+=d;B+=b;N+=count;H+=(a==0 and b>0)
    binsha.update(packed.pack(v,d,a,b,count));n+=1
  assert n==r['non_header_rows'] and textsha.hexdigest()==r['full_csv_sha256']
  out=dict(graph=g,k=k,format='<IIQQQ',n=n,core_edges=m//2,B=B,N=N,H=H,raw_csv_sha256=textsha.hexdigest(),ordered_binary_sha256=binsha.hexdigest())
  print(out,flush=True);data.append(out)
 (R/'checks/packed-ledgers.json').write_text(json.dumps(data,indent=2)+'\n')

