import struct
from common import *
for d in (128,512,2048,4096,8192):
 n=d+3;u=d+1;v=d+2
 edges=[(0,y,1) for y in range(1,d+1)]+[(y,u,1) for y in range(1,d+1)]+[(u,v,1),(v,u,1)]
 folder=Path('work/spool')/f'guard-{d}';folder.mkdir(exist_ok=True)
 g=folder/'graph.db';w=folder/'bank.w'
 g.write_bytes(struct.pack('<II',n,len(edges))+bytes(4*n)+b''.join(struct.pack('<III',*e) for e in edges))
 w.write_bytes(bytes(4*d)+struct.pack('<I',1)*d+bytes(8))
 cnt=run(['work/bin/residual_counter',g,n,w],'results/guard-counts.jsonl',7,degree=d)
 assert json.loads(cnt['stdout'])=={'visits':d*(d-1),'guards':d,'replays':0}
 oracle=bytearray(b'row,a,b,N\n')
 for y in range(1,d+1):oracle.extend(f'{y},1,0,{d-1}\n'.encode())
 for rep in range(8):
  modes=['IMPLICIT','RESIDUAL']
  for j,mode in enumerate(modes[rep%2:]+modes[:rep%2]):
   exe='work/bin/'+('engine' if mode=='IMPLICIT' else 'residual')
   pref=str(folder/'r-') if not rep else '-'
   run([exe,mode,g,n,'outcycle','-',pref,w],'results/guard-family.jsonl',7,degree=d,mode=mode,rep=rep,order=j)
   if not rep:assert Path(pref+'0.csv').read_bytes()==oracle
 log('results/guard-checks.jsonl',dict(degree=d,oracle_sha256=hashlib.sha256(oracle).hexdigest(),support_visits=d*(d-1),excess_pairs=0))
