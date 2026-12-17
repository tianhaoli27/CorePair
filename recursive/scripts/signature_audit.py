import argparse,struct
from common import *
args=argparse.ArgumentParser();args.add_argument('graphs',nargs='+');a=args.parse_args()
for g in a.graphs:
    n,m,p=info(g)
    for v in (['outcycle','nested'] if g=='pokec' else ['nested','alt']):
        r=run(['work/bin/audit3',p,n,v],'results/audit-runs.jsonl',4 if g=='pokec' else 2,cap_mb=7200,graph=g,view=v)
        audit=json.loads(r['stdout']);tr=audit['first_raw_edge_triple']
        if tr:
            ck=run(['work/bin/view_oracle','triple',p,n,v,*tr],'results/audit-runs.jsonl',4 if g=='pokec' else 2,cap_mb=7200,graph=g,view=v)
            audit['independent_raw_answer']=json.loads(ck['stdout'])
            with p.open('rb') as f,(data(g)/'source-ids.u32').open('rb') as ids:
                def orig(u):ids.seek(4*u);return struct.unpack('<I',ids.read(4))[0]
                def arc(e):f.seek(8+4*n+12*e);u,z,t=struct.unpack('<III',f.read(12));return [orig(u),orig(z),t]
                audit['source_arcs']=[arc(e) for e in tr]
        log('results/signature-audit.jsonl',dict(graph=g,view=v,**audit))
