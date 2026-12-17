"""Build the fixed cost gate and add it to the same independent synchronous checks."""
from pathlib import Path
import subprocess as sp,hashlib,json,os,time
out=Path('build')
target=Path('cost-logs')
target.mkdir(exist_ok=True)
base=(out/'check.cpp').read_text()
s='#include "cost.hpp"\n'+base
marker='    struct Cash{Wide single=0,extra=0,total=0;};'
assert s.count(marker)==1
s=s.replace(marker,r'''
    if(!oracle.core){
        Stats st;Builder b(s,st,false,false);
        auto d=cost::choose(b,input?*input:unit,"COST");
        if(d.open && (b.active_classes!=classcount || d.cutoff || !(d.saved>d.group+d.gate)))
           throw std::logic_error("gate predicate or partition");
        if(!d.open && b.dictionary_keys)throw std::logic_error("dictionary before decision");
        b.join("IMPLICIT");b.quiet_join();b.replay();
        routes.emplace_back(std::move(b.index));
        ++cost_cases;cost_open+=d.open;cost_cut+=d.cutoff;
    }
'''+marker).replace('U64 opened=0','U64 cost_cases=0,cost_open=0,cost_cut=0;\nU64 opened=0')
s=s.replace('<<checked-opened<<"}\\n";return 0;',r'''<<checked-opened<<",\"cost_cases\":"<<cost_cases<<",\"cost_open\":"<<cost_open<<",\"cost_cutoff\":"<<cost_cut<<"}\n";return 0;''')
assert '<<cost_cases' in s
(out/'costcheck.cpp').write_text(s)
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
commands=[]
for f,t in [('cost.cpp','cost'),('build/costcheck.cpp','costcheck')]:
    cmd=['g++','-std=c++20','-O3','-DNDEBUG','-I.','-I../base/recursive/src',f,'-o','build/'+t]
    commands.append(cmd)
    sp.run(cmd,check=True)
source_sha={p:sha(p) for p in ['cost.hpp','cost.cpp','gate.hpp','build/costcheck.cpp','build/cost','build/costcheck','build/watch','build/reference','build/independent','probe_protocol.md','run_cost.py','run.py']}
(target/'compiler.json').write_text(json.dumps(dict(sha=source_sha,recipe=commands,epoch_ns=time.time_ns()),indent=2)+'\n')

