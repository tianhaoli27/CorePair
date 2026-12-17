import hashlib,json,os
from pathlib import Path
root=Path(__file__).resolve().parents[1]
cases=json.loads((root/'environment/snapshots.json').read_text())
for c,r in cases.items():
 g=c.rstrip('0123456789')
 p=Path(os.environ['NET'])/g/'graph.u32'
 with p.open('rb') as fp:d=hashlib.file_digest(fp,'sha256').hexdigest()
 assert d==r['graph'],(c,d)
 print(c,p.stat().st_size//8,d,flush=True)
