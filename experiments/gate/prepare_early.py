"""Materialize a separate executable without modifying the initial measurements."""
from pathlib import Path
def edit(text,old,new):
    assert old in text,old
    return text.replace(old,new)
src=Path('cost.hpp').read_text()
src=edit(src,'bool cutoff=false,open=false;','bool cutoff=false,open=false,early=false;')
src=edit(src,'z.saved+=(hi-lo)*reduction(id);',r'''z.saved+=(hi-lo)*reduction(id);
                // Future strata have nonnegative scores. This is a property of the estimate.
                if(z.saved>z.group+z.budget) {
                    z.open=z.early=true;
                    return;
                }''')
Path('build/early.hpp').write_text(src)
src=Path('cost.cpp').read_text().replace('"cost.hpp"','"early.hpp"')
src=edit(src,'budget,cutoff','budget,cutoff,early')
src=edit(src,"<<d.cutoff<<","<<d.cutoff<<','<<d.early<<")
Path('build/early.cpp').write_text(src)
driver=Path('run_cost.py').read_text()
driver=edit(driver,'import run as r','sys.path.insert(0,os.getcwd())\nimport run as r')
for a,b in [('cost-logs','early-logs'),('build/cost','build/early'),("watchers=int(graph[4:])","watchers=int(graph[4:])"),("L,count=12,32","L,count=(12,32) if graph=='hold32' else (9,48)"),("'hold2','hold32'","'hold3','hold48','hold32'"),("['positive','signed','outcycle']","['alt','deptnested','deptcycle']")]:
    driver=edit(driver,a,b)
Path('build/run_early.py').write_text(driver)
recipe=Path('prepare_cost.py').read_text()
for a,b in [('cost-logs','early-logs'),('costcheck','earlycheck'),('#include "cost.hpp"','#include "early.hpp"'),("('cost.cpp','cost')","('build/early.cpp','early')"),("'cost.hpp','cost.cpp'","'build/early.hpp','build/early.cpp'"),("'build/cost'","'build/early'"),("'probe_protocol.md','run_cost.py'","'prepare_early.py','early_protocol.md','build/run_early.py'")]:
    recipe=edit(recipe,a,b)
exec(compile(recipe,'prepare_early.py','exec'))

