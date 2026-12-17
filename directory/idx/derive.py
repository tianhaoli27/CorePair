"""Expose the two Plan B callbacks to either writer, keeping the join unchanged."""
from pathlib import Path as P
s=P('idx/gen/build_factors.cpp').read_text()
def once(s,a,b):
 assert s.count(a)==1,a
 return s.replace(a,b)
s=once(s,'ProfileSet build_profiles(', 'template<class Writer> ProfileSet build_profiles(')
s=once(s,'Result query(', 'template<class Writer> Result query(')
assert s.count('Factors& factors')==2
s=s.replace('Factors& factors','Writer& factors')
i=s.index('int main(')
P('build/plan.hpp').write_text(s[:i])
body=s[i:]
h=body.index('        corepair_meta::BuildGuard')
t=body.index('        const auto profiles')
body=body[:h]+'''        ActiveDirectory factors(g,k,ids,snapshot);
'''+body[t:]
body=once(body,'factors.flush(); guard.publish(k,snapshot,factors.nodes_hash,factors.edges_hash);',
'''factors.finish();
        corepair_meta::Sha256 digest_out;
        factors.out.transfer<false>(std::getenv("PAIRCORE_FACTORS"),&digest_out);
        std::cerr<<digest_out.finish()<<"\\n";''')
P('build/emit.cpp').write_text('#include "kernel.hpp"\n'+body)
w=P('idx/project.hpp').read_text()
w=once(w,'void transfer(const string& file)','void transfer(const string& file,corepair_meta::Sha256* hasher=nullptr)')
w=once(w,'else f.write((char*)ptr,n);','else {f.write((char*)ptr,n);if(hasher)hasher->update(ptr,n);}')
P('build/layout.hpp').write_text(w)
a=P('idx/control.cpp').read_text()
p=a[a.index('using Pair='):a.index('static void atlas()')]
P('build/test.hpp').write_text(p)
a=P('idx/sample.txt').read_text()
P('build/sample.hpp').write_text(a)

