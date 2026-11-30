#!/usr/bin/env python3
"""Deduplicate six inherited ledger exports after byte-stream equality verification."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path

from verify_spectrum import REPEATS, PREVIOUS, FROZEN, old_ledger

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for key in ['raw','history','reserve']:ap.add_argument('--'+key,type=Path,required=True)
    a=ap.parse_args();a.reserve.mkdir(exist_ok=True,parents=True);out=[]
    for name,k in sorted(REPEATS):
        fn=f'{name}_k{k}.nodes.csv.gz';source=a.raw/fn;backup=a.reserve/fn
        if not source.exists():source=backup
        report=json.loads((a.raw/f'{name}_k{k}_nodes.json').read_text())
        with old_ledger(name,k,a.history) as old, gzip.open(source,'rb') as new:
            sha=hashlib.sha256();count=0
            while True:
                block=old.read(2**20);candidate=new.read(2**20)
                if block!=candidate:raise ValueError((name,k,'historical ledger byte mismatch'))
                if not block:break
                sha.update(block);count+=block.count(b'\n')
        assert sha.hexdigest()==report['audit']['node_csv_sha256'] and count==report['audit']['node_rows']+1
        out.append(dict(graph=name,k=k,ledger=fn,full_csv_sha256=sha.hexdigest(),non_header_rows=count-1,
                        source_archive=PREVIOUS if name in ('orkut','livejournal') else FROZEN,
                        actual_export_compressed_bytes=source.stat().st_size,byte_for_byte_equal=True))
        if source!=backup:
            if backup.exists():raise FileExistsError(backup)
            source.rename(backup)
    (a.raw/'ledger_references.json').write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()
