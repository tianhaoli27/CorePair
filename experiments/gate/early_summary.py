"""Score the early-stop run, keeping support-equivalent and regression rows separate."""
from pathlib import Path
src=Path('cost_summary.py').read_text()
for a,b in [
    ('cost-logs','early-logs'),
    ("'hold2','hold32'","'hold3','hold48','hold32'"),
    ("['positive','signed','outcycle']","['alt','deptnested','deptcycle']"),
    ("        cfg=graph","        cohort='regression' if graph=='hold32' else 'control' if synthetic else 'alt' if view=='alt' else 'empty' if view=='deptcycle' else 'correlated'\n        cfg=graph"),
    ("'gate','cutoff','compact','budget'","'gate','cutoff','compact','budget','early'"),
    ("cutoff=z['cutoff'],choice=","cutoff=z['cutoff'],early=z['early'],choice="),
    ("        select=b","        if z['early']:assert z['compact'] and z['saved2']>2*(z['group']+z['budget'])\n        select=b"),
    ("==216","==234"),("('real','control','all')","('alt','correlated','empty','control','regression')"),
    ("    write(name,table)","    write(name.replace('cost_', 'early_'),table)"),
]:
    assert a in src
    src=src.replace(a,b)
exec(compile(src,'early_summary.py','exec'))

