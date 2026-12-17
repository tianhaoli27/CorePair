#!/usr/bin/env python3
"""Build normalized signed graph inputs and verify each binary against its receipt."""
import hashlib,gzip,json,struct,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
spec=json.loads((root/'base/recursive/scripts/sources.json').read_text())
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def build(name):
    if name not in ('alpha','otc','epinions'):raise ValueError(name)
    src=root/'data'/spec[name]['file']
    if sha(src)!=spec[name]['sha256']:raise RuntimeError('input SHA-256 mismatch')
    btc=name!='epinions';nodes=set();edges={}
    with gzip.open(src,'rt')as f:
        for j,line in enumerate(f):
            if not line.strip() or line.lstrip().startswith(('#','%')):continue
            fields=line.split(','if btc else None)
            u,v=map(int,fields[:2]);nodes.update((u,v))
            if u==v:continue
            sign=1 if int(fields[2])>0 else 2
            if btc:
                r=(float(fields[3]),j,sign)
                if (u,v)not in edges or r[:2]>edges[u,v][:2]:edges[u,v]=r
            else:edges[u,v]=sign
    dense={v:i for i,v in enumerate(sorted(nodes))}
    path=root/'cut/tmp'/(name+'.db')
    path.parent.mkdir(exist_ok=True)
    if not path.exists():
        with path.open('xb')as f:
            f.write(struct.pack('<II',len(dense),len(edges))+bytes(4*len(dense)))
            for e in sorted(edges):
                u,v=e;tag=edges[e][2]if btc else edges[e]
                f.write(struct.pack('<III',dense[u],dense[v],tag))
    h=sha(path)
    if h!=spec[name]['derived']['graph.db']:raise RuntimeError('normalized SHA-256 mismatch')
    print(json.dumps(dict(name=name,n=len(dense),m=len(edges),graph_sha256=h)))
for name in sys.argv[1:]or ['alpha','otc','epinions']:build(name)
