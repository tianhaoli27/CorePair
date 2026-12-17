from pathlib import Path
import csv,hashlib,io,sys
from zipfile import ZipFile
ROOT=Path(__file__).resolve().parents[1]
TABLE=ROOT/'provenance/record-identities.tsv'
def records():
    """Hash stored streams. Gzip identities refer to the compressed bytes."""
    def take(outer,name,content):
        loc=outer+name
        if name.endswith('.zip'):
            with ZipFile(io.BytesIO(content)) as z:
                for k in z.namelist():
                    if not k.endswith('/'):
                        yield from take(loc+'!',k,z.read(k))
        elif name.removesuffix('.gz').endswith(('.json','.jsonl','.csv','.tsv','.log','.stderr')):
            yield loc,hashlib.sha256(content).hexdigest()
    for path in sorted(ROOT.rglob('*')):
        if not path.is_file():
            continue
        rel=path.relative_to(ROOT).as_posix()
        if rel.startswith(('checks/','provenance/','plots/','.', 'recursive/scripts/','validation/scripts/')):
            continue
        if not rel.startswith(('factors/', 'history/', 'mixed/', 'point_lookup/', 'protection/', 'recursive/results/', 'residual/', 'review/', 'sampling/results/', 'spectrum/', 'validation/results/', 'weights/')):
            continue
        if not path.name.removesuffix('.gz').endswith(('.json','.jsonl','.csv','.tsv','.log','.stderr','.zip')):
            continue
        yield from take('',rel,path.read_bytes())
def verify_records():
    by_name=dict(records())
    with TABLE.open(encoding='utf-8',newline='') as f:
        entries=list(csv.DictReader(f,delimiter='\t'))
    for row in entries:
        path=row['location']
        if by_name.pop(path,None)!=row['distributed_sha256']:
            raise ValueError('Measurement record mismatch: '+path)
        if len(bytes.fromhex(row['input_sha256']))!=32:
            raise ValueError('Source digest length mismatch: '+path)
    if by_name:
        raise ValueError('Unindexed measurement record: '+next(iter(by_name)))
    print('Verified',len(entries),'data and process records across all archive levels.')
if __name__=='__main__':
    verify_records()
