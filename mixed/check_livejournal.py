"""A seventh distinct topology in addition to the seven original core configurations."""
import argparse
import filecmp
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from zipfile import ZipFile
import numpy as np
from run_sessions import ROOT,build_index,save,sha,trace

HISTORICAL='CorePair_PVLDB_Artifact/scale/raw/livejournal.k8.nodes.csv.gz'
def frozen_hash():
    with ZipFile(ROOT/'history/CorePair_PVLDB_Artifact.zip') as z:
        with z.open(HISTORICAL) as src, gzip.GzipFile(fileobj=src) as rows:
            return hashlib.file_digest(rows,'sha256').hexdigest()
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for flag in ['graph','bin','scratch','out']:p.add_argument('--'+flag,type=Path,required=True)
    a=p.parse_args()
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    a.scratch.mkdir(parents=True,exist_ok=True);a.out.mkdir(exist_ok=True,parents=True)
    spec=next(r for r in json.loads((ROOT/'inputs/datasets.json').read_text()) if r['dataset']=='livejournal')
    assert sha(a.graph)==spec['edge_file_sha256']
    env=dict(os.environ)
    for key in ('PAIRCORE_NODES','PAIRCORE_FACTORS'):env.pop(key,None)
    session=a.bin.resolve()/'session'
    with tempfile.TemporaryDirectory(dir=a.scratch) as d:
        t=Path(d);idx=t/'factors'
        _,report=build_index(a.bin.resolve()/'build_factors',a.graph,8,idx,env)
        n,m=int(report['core_v']),int(report['core_e'])
        assert (n,m)==(1553753,27800192)
        mask=t/'bank'
        subprocess.run([session,'mask',str(m),'50','71',mask],check=True)
        plan=trace(t/'policy.plan',[('unit','unit',0,71,'-'),('inverse','inverse',2048,71,'-'),
                   ('skew','skew',0,71,'-'),('half','bitmap',0,71,'bank')])
        old=frozen_hash();checks=[]
        for mode in 'ABC':
            dest=t/mode
            subprocess.run([session,mode,idx if mode=='C' else a.graph,'8',plan,'0',dest],check=True,capture_output=True)
            for key in ['unit','inverse','skew','half']:
                f=dest/(key+'.csv');h=sha(f)
                assert mode=='A' or filecmp.cmp(t/'A'/f.name,f,shallow=False)
                if key=='unit':assert h==old
                checks.append(dict(plan=mode,policy=key,rows=n,bytes=f.stat().st_size,sha256=h))
            if mode!='A':shutil.rmtree(dest)
        shutil.rmtree(t/'A')
        # Arbitrary externally supplied uint32 values, masked at the public RCA API.
        # Plan C receives the same effective values through its frozen file interface.
        bits=np.memmap(mask,mode='r',dtype=np.uint8)
        with (t/'raw.u32').open('wb') as raw,(t/'effective.u32').open('wb') as eff:
            for offset in range(0,m,1<<20):
                e=np.arange(offset,min(m,offset+(1<<20)),dtype=np.uint64)
                w=((e*2654435761+27644437)&0xffffffff).astype('<u4')
                w[e%13==0]=0;w[e%17==0]=0xffffffff
                raw.write(w.tobytes())
                b=((bits[e//8]>>(e%8))&1).astype('<u4');eff.write((w*b).tobytes())
        real_weights=sha(t/'raw.u32');effective=sha(t/'effective.u32')
        external=a.bin.resolve()/'weighted_file'
        for mode in 'ABC':
            f=t/(mode+'.csv')
            cmd=([a.bin.resolve()/'weighted_rca',a.graph,'8',t/'raw.u32',f,mask] if mode=='A' else
                 [external,'resident' if mode=='C' else 'direct',idx if mode=='C' else a.graph,
                  '8',t/'effective.u32',f])
            subprocess.run(cmd,check=True,capture_output=True)
            if mode!='A':assert filecmp.cmp(f,t/'A.csv',shallow=False)
            checks.append(dict(plan=mode,policy='custom_u32_bitmap',rows=n,bytes=f.stat().st_size,sha256=sha(f)))
        save(a.out/'livejournal8_ledgers.csv',checks)
        rec=dict(case='livejournal8',k=8,n=n,m=m,policies=5,plans=3,rows_per_plan=5*n,
                 graph_sha256=sha(a.graph),id_sha256=spec['id_file_sha256'],
                 frozen_unit_sha256=old,mask_sha256=sha(mask),custom_u32_sha256=real_weights,
                 effective_u32_sha256=effective,comparison='full exported bytes, filecmp shallow=False')
        (a.out/'livejournal8.json').write_text(json.dumps(rec,indent=2)+'\n')
        print(json.dumps(rec))
if __name__=='__main__':main()
