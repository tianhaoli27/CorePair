from pathlib import Path as P
import gzip,json,sys,os,subprocess
def graphs():
 bundled=P(__file__).resolve().parents[1]/'counterexamples/atlas.txt'
 if bundled.is_file():return bundled.read_text()
 a=[]
 with gzip.open(P(os.environ["CORE"])/'residual/atlas.dat.gz','rt') as f:
    for line in f:
      x,y=line.split()
      if x=='GRAPH':a.append([int(y),None,[]])
      elif x=='NODES':a[-1][1]=int(y)
      else:a[-1][2].append(tuple(sorted([int(x),int(y)])))
 return ''.join(' '.join(map(str,[i,n,len(g),*(k for e in sorted(g) for k in e)]))+'\n' for i,n,g in a)
if __name__=='__main__':
 out=subprocess.check_output(['taskset','-c','2',str(P(os.environ['BIN'])/'truss')],input=graphs().encode())
 assert json.loads(out)['graphs']==1253
 print(out.decode().strip())
