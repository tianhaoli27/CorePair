"""Materialize a private reference directory from the common benchmark store."""
from pathlib import Path
import csv,hashlib,shutil,sys
ROOT=Path(__file__).resolve().parents[1]
def stage(target):
    dest=Path(target).resolve()
    if dest==ROOT or ROOT in dest.parents and ROOT/'.work' not in dest.parents:
        raise ValueError('Use a new external scratch path or .work/')
    shutil.copytree(ROOT/'sampling',dest)
    (dest/'reference').mkdir()
    for row in csv.DictReader((ROOT/'checks/raw-sources.tsv').open(),delimiter='\t'):
        if row['path'].startswith('sampling/reference/'):
            f=Path(row['path']).name
            p=ROOT/'validation/results'/('raw' if f.endswith('.jsonl') else 'processed')/f
            if hashlib.sha256(p.read_bytes()).hexdigest()!=row['distributed_sha256']: raise ValueError(f)
            shutil.copyfile(p,dest/'reference'/f)
if __name__=='__main__':stage(sys.argv[1])
