from pathlib import Path as P
import hashlib,json,subprocess as sp,sys,re,io,tarfile
root=P.cwd()
gsroot=P('core-maint')
build=P('build')
build.mkdir(exist_ok=True)
base=P('../base')
rev='cd488d838ddc31474242d0e3006aaaed08bbd57a'
src=gsroot/'ours-csr-new'
if not src.exists():
    data=sp.check_output(['curl','-fsSL','--max-time','100','https://codeload.github.com/Itisben/Parallel-CoreMaint/tar.gz/'+rev])
    with tarfile.open(fileobj=io.BytesIO(data),mode='r:gz') as tar:
        for entry in tar:
            if not entry.isfile():continue
            filename=entry.name.split('/',1)[-1]
            if filename.startswith(('core-maint/ours-csr-new/','core-maint/gadget/','core-maint/gm_graph/inc/','core-maint/gm_graph/platform/')) or filename in ['core-maint/main.cc','core-maint/defs.h','core-maint/core.h']:
                assert '..' not in P(filename).parts
                p=P(filename);p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(tar.extractfile(entry).read())
def h(path):return hashlib.sha256(path.read_bytes()).hexdigest()
paths=[*sorted(src.glob('*')),*(gsroot/'gadget'/f'gadget.{ext}' for ext in ['h','cc']),*sorted((gsroot/'gm_graph/platform').rglob('*.h')),*sorted((gsroot/'gm_graph/inc').rglob('*.h')),gsroot/'main.cc',gsroot/'defs.h']
hashes={str(p):h(p) for p in paths if p.is_file()}
pin=P('upstream.json')
if not pin.exists():pin.write_text(json.dumps(dict(revision=rev,files=hashes),indent=2)+'\n')
else:assert hashes==json.loads(pin.read_text())['files']
def patch(s,a,b):
    if s.count(a)!=1:raise ValueError(a)
    return s.replace(a,b)
# Reapply the pinned journal adapter, keeping per-worker state and counters local.
gs=(src/'seq-csr-new.cpp').read_text()
before,body=gs.split('int SeqCM::CoreMaint::EdgeRemove(')
for x,y in [('graph.remove(u, v);','remove_logged(graph, u, v);'),('if(off) --V[u].mcd;','if(off) { remember(V[u].mcd); --V[u].mcd; }'),('--core[u];','changed.emplace_back(u,core[u]); remember(core[u]); --core[u];'),('V[u].mcd = mcd;','remember(V[u].mcd); V[u].mcd = mcd;'),('OrderDelete(u);',''),('OrderInsertTail(K-1, u);','')]:
    body=patch(body,x,y)
gs=before+'\n#include "journal.hpp"\nint SeqCM::CoreMaint::EdgeRemove('+body
gs=gs.replace('extern int cnt_', 'extern thread_local int cnt_')
(build/'gseq.cpp').write_text(gs)
journal=(base/'recursive/src/gs_journal.hpp').read_text().replace('inline std::vector','inline thread_local std::vector')
(build/'journal.hpp').write_text(journal)
# Never share per-operation performance counters. This does not alter graph or order updates.
par=(src/'par-csr-new.cpp').read_text().replace('extern int cnt_', 'extern thread_local int cnt_')
par=par.replace('    Ecolor_cnt = 0;', '    int Ecolor_cnt = 0;')
(build/'gpar.cpp').write_text(par)
sp.check_call([sys.executable,'-B',base/'factors/prepare_exporter.py',base/'stress/engines',build])

