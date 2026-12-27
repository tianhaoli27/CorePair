"""Compile three matched Plan B loops from the same serial implementation."""
from pathlib import Path
import sys, subprocess, hashlib
root=Path(__file__).resolve().parent
src=root/'src'
work=Path(sys.argv[1]).resolve()
work.mkdir(parents=True,exist_ok=True)
orig=(src/'paircore_implicit.cpp').read_text()
def partition(s,needle):
    assert s.count(needle)==1
    return s.split(needle)
prefix,rem=partition(orig,'Result query(')
middle,tail=partition(rem,'int main(int argc,char** argv)')
lead,after=partition(middle,'        std::sort(items.begin()')
loop,last=partition(after,'        // With one silent edge')
loop='        std::sort(items.begin()'+loop
original=loop.replace('++out.scans;', '++out.scans; ++counts.tests;').replace('++out.witnesses;', '++out.witnesses; ++counts.hits;')
head=prefix+'''#include "row_join.hpp"
template<int mode> Result evaluate('''+lead.replace('Access& access)', 'Access& access, Counters& counts, std::unordered_set<u64>* seen)').replace('    vector<Arc> silent_neighbors;', '    vector<Arc> silent_neighbors; vector<size_t> start;')
body=head+'''        if constexpr(mode==2){
            lazy_join(items,slack,touched,out,counts,start);
        } else if constexpr(mode==1){
            grouped_join(items,slack,touched,out,counts,start);
        } else {
'''+original+'''        }
        // With one silent edge'''+last.replace('    return out;', '    if(seen) seen->swap(touched);\n    return out;')
cpp=work/'matched.cpp'
cpp.write_text(body+'\n#include "driver.hpp"\n')
for target,source in [('join',cpp),('exhaustive',src/'exhaustive.cpp')]:
    subprocess.run(['g++','-std=c++20','-O3','-I',str(src),str(source),'-o',str(work/target)],check=True)
