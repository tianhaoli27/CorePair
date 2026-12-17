"""Verify the timed programs, input identities, array migration, and ablation-derived statistics."""
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[1]
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def data(p):return json.loads((ROOT/p).read_text())
def table(p):
    with (ROOT/p).open() as f:return list(csv.DictReader(f))
def measured_message(lock):
    """Identify the historical wording using the measured header's SHA-256."""
    name = 'factors/index_metadata.hpp'
    source = (ROOT / name).read_bytes()
    template = b'Missing index.meta: attach the %s manifest with factors/bind_v1.py'
    public = template % b'array'
    if source.count(public) != 1:
        raise ValueError('Expected one missing-index diagnostic')
    # The recorded header used a letter followed by two decimal digits.
    for number in range(100):
        message = template % (b'V%02d' % number)
        candidate = source.replace(public, message)
        if hashlib.sha256(candidate).hexdigest() == lock['sources'][name]:
            return message + b'\0'
    raise ValueError('Cannot reconstruct the measured index header')


def verify_binaries(lock):
    measured = lock['binaries']
    distributed = lock['distributed_binaries']
    if len(measured) != 8 or measured.keys() != distributed.keys():
        raise ValueError('Inconsistent binary inventory')
    original = measured_message(lock)
    public = b'Missing index.meta: attach a valid manifest with factors/bind_v1.py\0'
    readers = {'point', 'session', 'weighted', 'weighted_file', 'weighted_rca'}
    if len(original) != len(public) or not readers <= measured.keys():
        raise ValueError('Invalid reader inventory or diagnostic length')
    for name, digest in measured.items():
        content = (ROOT / 'bin' / name).read_bytes()
        if hashlib.sha256(content).hexdigest() != distributed[name]:
            raise ValueError('Distributed binary mismatch: ' + name)
        if name in readers:
            if content.count(public) != 1 or original in content:
                raise ValueError('Unexpected index diagnostic: ' + name)
            content = content.replace(public, original)
        if hashlib.sha256(content).hexdigest() != digest:
            raise ValueError('Measured binary mismatch: ' + name)


def main():
    lock=data('provenance/build.json')
    for path,digest in lock['distributed_sources'].items():
        source = 'provenance/build-measured.sh' if path == 'build.sh' else path
        if sha(ROOT/source)!=digest:raise ValueError(source)
    bins=lock['binaries']
    verify_binaries(lock)
    factors=ROOT/'factors/results'
    b=data('factors/results/build_environment.json');p=data('factors/results/point_environment.json');s=data('mixed/results/environment.json')
    assert b['solver_binary_sha256']==s['writer_binary']==bins['build_factors']
    assert p['point_binary_sha256']==bins['point'] and s['session_binary']==bins['session']
    assert all(bins[k]==v for k,v in s['sha256'].items())
    assert b['cpu']==p['cpu']==s['logical_cpu'] and p['cap_bytes']==s['as_limit']==8<<30
    assert b['repetitions']==p['trials']==s['rounds']==3
    legacy=data('provenance/reference_array_hashes.json')
    specs={r['dataset']:r for r in data('inputs/datasets.json')}
    snapshots=data('provenance/inputs.json')
    count=0
    for dataset,r in snapshots.items():
        for key in ('compressed_sha256','edge_file_sha256','id_file_sha256'):assert r[key]==specs[dataset][key]
    results=table('factors/results/point_summary.csv')
    assert len(results)==49 and sum(int(x['equal']) for x in results)==150528
    for case,old in legacy['cases'].items():
        m=data('factors/results/'+case+'.manifest.json')
        assert m['original_graph_sha256']==old['snapshot']==snapshots[old['dataset']]['edge_file_sha256']
        assert {n:d['sha256'] for n,d in m['files'].items()}==old['arrays'] and len(old['arrays'])==13
        rows=table('mixed/results/'+case+'_standalone.csv')
        unit=next(x['sha256'] for x in table('mixed/results/'+case+'_ledgers.csv') if x['id']=='u100')
        assert {x['program'] for x in rows}=={'weighted_file','weighted_rca'}
        for x in rows:
            assert x['binary_sha256']==bins[x['program']] and int(x['rows'])==m['n'] and x['sha256']==unit
        count+=len(old['arrays'])
    sharing=subprocess.check_output([sys.executable,'-B',ROOT/'paper/sharing.py'])
    assert sharing==(factors/'sharing_summary.csv').read_bytes()
    print('Verified',len(bins),'distributed and measured binary pairs,',len(snapshots),'snapshots,',count,'v1 array identities and 150528 three-way point comparisons.')
if __name__=='__main__':main()
