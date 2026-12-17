import hashlib,subprocess as sp,json,pathlib,os,sys
P=pathlib.Path(__file__).absolute().parents[1]
src=json.loads((P/'base/recursive/scripts/sources.json').read_text())
def sha(path):
 with open(path,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def build():
 sp.run(['g++','-std=c++20','-O3',P/'common/normalize.cpp','-lz','-o',P/'common/normalize'],check=True)
if __name__=='__main__':
 (P/'data').mkdir(exist_ok=True);build()
 results={}
 for name in ['grqc','astro','amazon','dblp','alpha','otc','epinions']:
  g=src[name];fp=P/'data'/g['file']
  if not fp.exists():sp.run(['curl','-fSL','--retry','3',g['url'],'-o',fp],check=True)
  assert sha(fp)==g['sha256']
  s=results[name]={'compressed_sha256':sha(fp),'url':g['url']}
  if 'graph.u32' in g['derived']:
   edges=P/'data'/(name+'.u32');ids=P/'data'/(name+'.ids')
   d=json.loads(sp.check_output([P/'common/normalize',fp,edges,ids,'1100000']))
   assert sha(edges)==g['derived']['graph.u32'] and sha(ids)==g['derived']['source-ids.u32']
   s.update(d,sha256=sha(edges),ids=sha(ids))
  print(name,s,flush=True)
 (P/'checks/sources.json').write_text(json.dumps(results,indent=2)+'\n')

