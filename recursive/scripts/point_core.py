from common import *
import shutil
idx=Path('work/astro10-index')
if not idx.exists():run(exe('astro','k10','C',[data('astro')/'b24.w'],idx=idx),'results/point-core-build.jsonl',6)
for mode in ['original','callback']:
    cmd=['work/bin/gs_'+mode,idx,'results/archive52.txt']
    r=run(cmd,'work/gs-points-process.jsonl',6);path=Path('results')/('corepoints-'+mode+'.csv');path.write_text(r.pop('stdout'))
    log('results/point-core-receipt.jsonl',dict(**r,output=path.name,sha256=sha(path),archive_sha256=sha('results/archive52.txt')))
