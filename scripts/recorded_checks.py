"""Replay the compact historical evidence without the large cycle stress test."""
from pathlib import Path
import sys, tempfile, zipfile, subprocess, os
R=Path(__file__).resolve().parents[1]
os.chdir(R)
def run(*args):
    print('Checking',args[0],flush=True)
    subprocess.run([sys.executable,'-B',*args],check=True)
with tempfile.TemporaryDirectory() as tmp:
    t=Path(tmp).resolve()
    with zipfile.ZipFile('history/CorePair_PVLDB_Artifact.zip') as z:
        if not all(t in (t/f).resolve().parents for f in z.namelist()):raise ValueError('Unsafe history entry')
        z.extractall(t)
    p=t/'CorePair_PVLDB_Artifact'
    run('factors/verify_factors.py','--pinned-census',p/'legacy/results/full_census.csv')
    run('weights/verify_weights.py')
    run('residual/verify_residual.py','--replay-oracle')
    run('spectrum/verify_spectrum.py','--history',R/'history')
    run('protection/verify_protection.py','--prior-artifact',p)
    pinned=R/'history/CorePair_Pokec_CrossPlatform_Data.zip'
    run(p/'scale/verify_scale.py','--pinned',pinned)
    run(p/'stress/verify_stress.py')
    run(p/'legacy/derive_pinned_evidence.py',pinned,'--out',t/'derived')
    assert (t/'derived/full_census.csv').read_bytes()==(p/'legacy/results/full_census.csv').read_bytes()
    run(p/'utility/query_utility.py',pinned,t/'utility')
    run(p/'utility/verify_utility.py')
    for name in ['hardening.csv','rankings.csv']:
        actual=(t/'utility'/name).read_bytes()
        expected=(p/'utility/results'/name).read_bytes()
        if actual!=expected:
            import csv, math, io
            def rows(v):return list(csv.DictReader(io.StringIO(v.decode())))
            a,b=rows(actual),rows(expected)
            assert len(a)==len(b)
            for x,y in zip(a,b):
                assert x.keys()==y.keys()
                for k in x:
                    if k=='independent_tie_expected_intersection' and x[k]!=y[k]:
                        assert math.isclose(float(x[k]),float(y[k]),abs_tol=2e-11,rel_tol=0)
                    else:assert x[k]==y[k],(name,k)
            print('Validated with recorded absolute tolerance:',name)
        else:print('Byte match:',name)
print('Historical checks passed.')
