import os,hashlib,json,sys,csv,zipfile
from pathlib import Path as P
B=P(os.environ['CORE']); N=P(os.environ['NET']); I=P(os.environ['IDX'])
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
out={}
ref=json.loads((B/'provenance/reference_array_hashes.json').read_text())['cases']
for g,k in [('amazon',5),('astro',10),('dblp',10),('pokec',8),('pokec',24),('livejournal',8)]:
 case=g+str(k)
 src=next(x for x in json.loads((B/'inputs/datasets.json').read_text()) if x['dataset']==g)
 graph=N/g/'graph.u32'
 assert sha(graph)==src['edge_file_sha256']
 ar={p.stem:sha(p) for p in (I/case).glob('*.bin') if p.stem in ref['amazon5']['arrays']}
 assert len(ar)==13
 if case in ref:assert ar==ref[case]['arrays']
 out[case]={'graph':sha(graph),'arrays':ar,'pinned_arrays':case in ref,'URL':src['url']}
print(json.dumps(out,indent=1))
