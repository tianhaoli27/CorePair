"""Same-contract controls on a prefiltered core, including its construction inside the timer."""
import argparse
from common import *
p=argparse.ArgumentParser();p.add_argument('--graphs',nargs='+',required=True);p.add_argument('--cpu',type=int,required=True);a=p.parse_args()
for g in a.graphs:
 k={'grqc':8,'astro':10,'dblp':10,'amazon':5}[g];n,m,raw=info(g);d=Path('work/policies')/(g+'-h')
 run(['work/bin/corebank',raw,n,k,d],'results/h-banks.jsonl',a.cpu,graph=g,k=k)
 for bank in (24,2048,4096):
  for rep in range(4):
   models=['A','B','C','GS-H']
   for j,mode in enumerate(models[rep:]+models[:rep]):
    with tempfile.TemporaryDirectory(dir='work') as folder:
     t=Path(folder);cmd=exe(g,'k'+str(k),'GS' if mode=='GS-H' else mode,[d/f'b{bank}.w'],t/'o' if rep==0 else '-',t/'idx')
     if mode=='GS-H':cmd[0]='work/bin/gs_h'
     r=run(cmd,'results/core-h.jsonl',a.cpu,cap_s=120,cap_mb=3000,allow=True,graph=g,k=k,bank=bank,mode=mode,rep=rep,order=j)
     if not r['exit'] and not rep:
      h=sha(t/'o0.csv')
      if j==0:want=h
      assert want==h;log('results/core-h-checks.jsonl',dict(graph=g,bank=bank,mode=mode,sha256=h))
  print(g,bank,flush=True)
