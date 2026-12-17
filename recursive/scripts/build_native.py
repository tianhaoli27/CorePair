import argparse,hashlib,json,os,shlex,subprocess,sys,tarfile,tempfile
from pathlib import Path
root=Path(__file__).resolve().parents[1];os.chdir(root)
p=argparse.ArgumentParser()
p.add_argument('--corepair');p.add_argument('--maint');a=p.parse_args()
rev='eef457d25917660d54b08fa10d413c0054cac1d6';ext='cd488d838ddc31474242d0e3006aaaed08bbd57a'
def call(cmd):
    cmd=list(map(str,cmd));print(shlex.join(cmd),flush=True);subprocess.run(cmd,check=True)
def repository(arg,url,commit):
    if arg:path=Path(arg).resolve()
    else:
        path=(root/'work'/('repo-'+commit[:10])).resolve()
        if not path.exists():call(['git','clone','--bare',url,path])
    if subprocess.check_output(['git','-C',path,'rev-parse',commit+'^{commit}']).decode().strip()!=commit:raise ValueError('commit')
    return path
work=Path('work');work.mkdir(exist_ok=True)
c=repository(a.corepair,'https://github.com/tianhaoli27/CorePair.git',rev)
m=repository(a.maint,'https://github.com/Itisben/Parallel-CoreMaint.git',ext)
f=work/'pinned';f.mkdir(exist_ok=True)
catalog = subprocess.check_output(['git','-C',c,'ls-tree','-r','--name-only',rev],text=True).splitlines()
for name,digest in json.loads(Path('scripts/pinned_hashes.json').read_text()).items():
    # Resolve renamed paths by exact basename and authenticated file content.
    candidates = [name] if name in catalog else [p for p in catalog if Path(p).name == Path(name).name]
    raw = b''
    for path in candidates:
        raw=subprocess.check_output(['git','-C',c,'show',rev+':'+path])
        if hashlib.sha256(raw).hexdigest()==digest:break
    if hashlib.sha256(raw).hexdigest()!=digest:raise ValueError(name)
    dst=f/name;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(raw)
mc=work/'external';mc.mkdir(exist_ok=True)
with tempfile.TemporaryFile() as archive:
    subprocess.run(['git','-C',m,'archive',ext,'core-maint'],stdout=archive,check=True);archive.seek(0)
    with tarfile.open(fileobj=archive) as t:t.extractall(mc,filter='data')
gen=work/'gen';gen.mkdir(exist_ok=True);Path('work/bin').mkdir(exist_ok=True)
call([sys.executable,'-B',f/'factors/prepare_exporter.py',f/'stress/engines',gen/'export'])
source=(gen/'export/build_factors.cpp').read_text().split('int main(int argc,char** argv)')[0]
(gen/'export_core.inc').write_text(source.replace('#include "corepair_common.hpp"',''))
call(['g++','-O3','-DNDEBUG','-std=c++20','-iquote',f/'residual/pinned','-I'+str(f),'-I'+str(f/'factors'),'-I'+str(gen),'src/native.cpp','-lcrypto','-o','work/bin/native'])
d=mc/'core-maint';orig=(d/'ours-csr-new/seq-csr-new.cpp').read_text();idx=orig.index('int SeqCM::CoreMaint::EdgeRemove(');part=orig[idx:]
for x,y in [('graph.remove(u, v);','remove_logged(graph, u, v);'),('if(off) --V[u].mcd;','if(off) { remember(V[u].mcd); --V[u].mcd; }'),('--core[u];','changed.emplace_back(u,core[u]); remember(core[u]); --core[u];'),('V[u].mcd = mcd;','remember(V[u].mcd); V[u].mcd = mcd;'),('OrderDelete(u);','/* deletion path does not need insertion order */'),('OrderInsertTail(K-1, u);','/* rollback restores the original branch */')]:
    if part.count(x)!=1:raise ValueError(x)
    part=part.replace(x,y)
(gen/'gs_delete.cpp').write_text(orig[:idx]+'\n#include "gs_journal.hpp"\n'+part)
call(['g++','-std=gnu++20','-O3','-DNDEBUG','-fopenmp','-fpermissive','-Wno-deprecated-declarations','-ffunction-sections','-fdata-sections','-Isrc','-I'+str(d),'-I'+str(d/'ours-csr-new'),'-I'+str(d/'gm_graph/inc'),'src/gs.cpp',gen/'gs_delete.cpp',d/'gadget/gadget.cc','-Wl,--gc-sections','-o','work/bin/gs'])
call(['g++','-DCORE_ONLY','-std=gnu++20','-O3','-DNDEBUG','-fopenmp','-fpermissive','-Wno-deprecated-declarations','-ffunction-sections','-fdata-sections','-Isrc','-I'+str(d),'-I'+str(d/'ours-csr-new'),'-I'+str(d/'gm_graph/inc'),'src/gs.cpp',gen/'gs_delete.cpp',d/'gadget/gadget.cc','-Wl,--gc-sections','-o','work/bin/gs_h'])

for suffix,impl,flags in [('original',d/'ours-csr-new/seq-csr-new.cpp',[]),('callback',gen/'gs_delete.cpp',['-DDIFF_CALLBACK'])]:
    call(['g++','-std=gnu++20','-O3','-DNDEBUG','-fopenmp','-fpermissive','-Wno-deprecated-declarations','-ffunction-sections','-fdata-sections',*flags,'-Isrc','-I'+str(d),'-I'+str(d/'ours-csr-new'),'-I'+str(d/'gm_graph/inc'),'-I'+str(f/'factors'),'src/gs_points.cpp',impl,d/'gadget/gadget.cc','-Wl,--gc-sections','-lcrypto','-o','work/bin/gs_'+suffix])
