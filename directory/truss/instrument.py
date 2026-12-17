"""Insert read-only time probes at C++ lifetime boundaries."""
from pathlib import Path as P
a=P('truss/cut/truss.cpp').read_text()
b=P('truss/src/truss.cpp').read_text()
a='#include "clocks.hpp"\n'+a.replace('    truss_query::Truss g','    Mark after_graph{4};\n    truss_query::Truss g').replace('    bank =','    Mark after_query{1};\n    bank =').replace('clk.mark("compute_ns");','clk.mark("compute_ns");\n        record_tick(0);').replace('    return solve(s, bank, mode, clk);','    auto out=solve(s, bank, mode, clk);\n    record_tick(0);\n    return out;').replace('../truss/truss_api.hpp','truss_api.hpp')
b=b.replace('vector<VI> adj;', 'Mark after_rows{3}; vector<VI> adj; Mark before_rows{2};')
assert 'before_rows' in b
P('build/probe.cpp').write_text(a)
P('build/truss.cpp').write_text(b)
