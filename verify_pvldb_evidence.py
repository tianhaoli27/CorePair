#!/usr/bin/env python3
"""Verify the final CorePair package offline, including its frozen predecessor by default."""
import argparse
import io
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
PREVIOUS = 'CorePair_PVLDB_Artifact.zip'
FROZEN = 'CorePair_Pokec_CrossPlatform_Data.zip'

def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def verify_manifest():
    manifest=(ROOT/'SHA256SUMS').read_bytes()
    if manifest!=(ROOT/'MANIFEST.sha256').read_bytes():
        raise ValueError('Repository checksum lists differ')
    indexed=set()
    for line in manifest.decode('utf-8').splitlines():
        expected, name=line.split('  ',1)
        p=(ROOT/name).resolve()
        if ROOT not in p.parents or name in indexed or not p.is_file() or sha(p)!=expected:
            raise ValueError('Missing or modified release member: '+name)
        indexed.add(name)
    return len(indexed)

def verify_archived_manifest(archive):
    """Authenticate every member, including manifests inside embedded ZIP files."""
    with ZipFile(archive) as z:
        entries = [e for e in z.infolist() if not e.is_dir()]
        names = {e.filename for e in entries}
        manifests = [n for n in names if n.rsplit('/', 1)[-1] == 'MANIFEST.sha256']
        if len(names) != len(entries) or len(manifests) != 1:
            raise ValueError('Expected unique archive members and one manifest')
        manifest, = manifests
        prefix = manifest[:-len('MANIFEST.sha256')]
        checks = {}
        for line in z.read(manifest).decode('utf-8').splitlines():
            expected, path = line.split('  ', 1)
            member = prefix + path
            if member in checks or path.startswith('/') or '..' in path.split('/'):
                raise ValueError('Invalid manifest member: ' + path)
            checks[member] = expected
        if set(checks) != names - {manifest}:
            raise ValueError('Manifest coverage differs in ' + manifest)
        count = 1
        for name, expected in checks.items():
            with z.open(name) as stream:
                actual = hashlib.file_digest(stream, 'sha256').hexdigest()
            if actual != expected:
                raise ValueError('Archive digest mismatch: ' + name)
            if name.lower().endswith('.zip'):
                count += verify_archived_manifest(io.BytesIO(z.read(name)))
        return count


def run(args):
    env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
    proc=subprocess.run([str(x) for x in args],cwd=ROOT,capture_output=True,text=True,env=env)
    if proc.returncode:
        raise RuntimeError('Execution failed: '+str(args[0])+'\n'+proc.stdout+'\n'+proc.stderr)
    return proc.stdout.strip()

def py(path,*args):
    return run([sys.executable,'-B',path,*args])

def build_check(scratch):
    engine=ROOT/'stress/engines'
    export=scratch/'exporter'
    py(ROOT/'factors/prepare_exporter.py',engine,export)
    flags=['g++','-O3','-DNDEBUG','-std=c++20','-I',str(engine)]
    executables={}
    for label,src in [('exporter',export/'build_factors.cpp'),('weights',ROOT/'weights/weighted.cpp'),
                      ('residual',ROOT/'residual/residual_corona.cpp'),('guarded',ROOT/'residual/residual_guarded.cpp')]:
        dst=scratch/(label+'.exe')
        run([*flags,src,'-o',dst,'-lcrypto'])
        executables[label]=dst
    out=scratch/'native_results.json'
    py(ROOT/'review/fixture_checks.py','--exporter',executables['exporter'],
       '--weighted',executables['weights'],'--residual',executables['residual'],
       '--residual-guarded',executables['guarded'],'--factor-include',ROOT/'factors','--out',out)
    if json.loads(out.read_text())!=json.loads((ROOT/'review/fixtures.json').read_text()):
        raise ValueError('C++ fixture replay differs from the published integer answer')
    mixed={}
    for name in ('weighted_rca','session'):
        binary=scratch/(name+'.exe')
        run(['g++','-O3','-DNDEBUG','-std=c++20','-I',ROOT/'residual/frozen',ROOT/'mixed'/(name+'.cpp'),'-o',binary,'-lcrypto'])
        mixed[name]=binary
    session_report=json.loads(py(ROOT/'mixed/verify.py','--builder',executables['exporter'],'--weighted',executables['weights'],
        '--rca',mixed['weighted_rca'],'--session',mixed['session'],'--scratch',scratch/'mixed-check'))
    weighted_file=scratch/'weighted_file.exe'
    run([*flags, ROOT/'weights/weighted_file.cpp','-o',weighted_file,'-lcrypto'])
    print('Checking the 4,194,304-vertex cycle, index identity and atomic CSV publication',flush=True)
    wide=json.loads(py(ROOT/'weights/check_wide_cycle.py','--builder',executables['exporter'],
                       '--weighted-file',weighted_file,'--scratch',scratch))
    identity=json.loads(py(ROOT/'review/check_index_identity.py','--builder',executables['exporter'],
                           '--weighted-file',weighted_file,'--session',mixed['session'],'--scratch',scratch))
    for name,actual in [('wide_cycle',wide),('index_identity',identity)]:
        if actual!=json.loads((ROOT/'review'/(name+'.json')).read_text()):
            raise ValueError(name+' regression differs from the archived release')
    return len(json.loads(out.read_text())['fixtures']),session_report,wide,identity

def check_all(history,replay_history):
    evidence={'manifest_members':verify_manifest(),'stages':{}}
    config=json.loads((ROOT/'provenance/baselines.json').read_text())
    for f in config['predecessor_files']:
        p=history/Path(f['path']).name
        if p.stat().st_size!=f['bytes'] or sha(p)!=f['sha256']:raise ValueError('Unexpected historical archive: '+p.name)
    nested = sum(verify_archived_manifest(history / Path(item['path']).name)
                 for item in config['predecessor_files'])
    expected_manifests = config['historical_archive_manifests']
    if nested != expected_manifests:
        raise ValueError(f'Expected {expected_manifests} manifests inside the historical archives')
    print(f'Verified {nested} historical archive manifests', flush=True)
    for f in config['frozen_solver_sources']:
        if sha(ROOT/f['path'])!=f['sha256']:raise ValueError('Unexpected frozen solver: '+f['path'])
    with tempfile.TemporaryDirectory(prefix='corepair-final-') as temp:
        scratch=Path(temp).resolve()
        prior=history/PREVIOUS
        with ZipFile(prior) as ar:
            for name in ar.namelist():
                if scratch not in (scratch/name).resolve().parents:raise ValueError('Invalid archive path')
            ar.extractall(scratch)
        old=scratch/'CorePair_PVLDB_Artifact'
        steps=[
            ('Measured source, binary and input identities','review/verify_measurements.py',[]),
            ('point query and index','factors/verify_factors.py',['--frozen-census',old/'legacy/results/full_census.csv']),
            ('weighted and restricted banks','weights/verify_weights.py',[]),
            ('residual and Atlas','residual/verify_residual.py',['--replay-oracle']),
            ('real graph thresholds','spectrum/verify_spectrum.py',['--history',history]),
            ('global protection','protection/verify_protection.py',['--prior-artifact',old]),
            ('protection policy scope','protection/policy_scope.py',['--check','--frozen',history/FROZEN]),
            ('external point-query trace and timings','point_lookup/verify.py',['--frozen',history/FROZEN])]
        for label,script,args in steps:
            print('Checking '+label,flush=True)
            py(ROOT/script,*args)
            evidence['stages'][label]='passed'
        print('Compiling native programs and replaying the weighted Atlas, mixed sessions and independent fixtures',flush=True)
        (evidence['native_fixture_graphs'],evidence['mixed_sessions'],
         evidence['weighted_cycle'],evidence['index_identity'])=build_check(scratch)
        if replay_history:
            print('Replaying historical cross-platform checks, Atlas, external membership and seven ledgers',flush=True)
            old_report=scratch/'historical_report.json'
            py(old/'verify_pvldb_evidence.py','--frozen',history/FROZEN,'--json',old_report)
            evidence['historical_report']=json.loads(old_report.read_text())
    return evidence

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--history',type=Path,default=ROOT/'history',help='Directory with the two authenticated historical ZIPs')
    parser.add_argument('--only-new',action='store_true',help='Verify the final experiments and native fixtures; omit rerunning the entire predecessor')
    parser.add_argument('--json',type=Path,help='Optional output file for the verification summary')
    a=parser.parse_args()
    report=check_all(a.history.resolve(),not a.only_new)
    encoded=json.dumps(report,indent=2,sort_keys=True)+'\n'
    if a.json:a.json.write_text(encoded)
    print(encoded,end='')
if __name__=='__main__':
    main()
