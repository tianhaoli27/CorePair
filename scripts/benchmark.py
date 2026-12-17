"""Launch a single new campaign outside the checked-out repository."""
import argparse,csv,json,os,platform,shutil,subprocess as sp,sys,hashlib
from pathlib import Path
from stage_sampling import stage,ROOT
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('suite',choices=['graphs','controls','ordered','epinions','gs-trace','recursive','roles','core','pokec','validation','sessions','spectrum'])
p.add_argument('out',type=Path)
p.add_argument('--graphs',type=Path,help='existing root containing <dataset>/graph.u32 and graph.ids.u32')
p.add_argument('--cache',type=Path,help='optional SNAP compressed inputs')
p.add_argument('--maint',type=Path,help='optional local Parallel-CoreMaint Git object store')
p.add_argument('--corepair',type=Path,help='optional repository containing the pinned CorePair Git object')
a=p.parse_args()
if not __debug__: sys.exit('Python assertions are required.')
for k in ('out','graphs','cache','maint','corepair'):
 if getattr(a,k):setattr(a,k,getattr(a,k).resolve())
W=a.out;root=ROOT;g=a.suite
if W==root or root in W.parents or W.exists():sys.exit('A new directory outside the repository is required.')
if g in ('ordered','controls','sessions','spectrum') and not a.graphs:sys.exit('Supply --graphs. Use the graphs campaign first.')
if g in ('ordered','controls','validation') and 2 not in os.sched_getaffinity(0):sys.exit('The reference driver requires logical CPU 2.')
os.environ['PYTHONDONTWRITEBYTECODE']='1'
for key in ('PYTHONOPTIMIZE','EXT','BANKSEED','PAIRCORE_FACTORS','PAIRCORE_NODES'):os.environ.pop(key,None)
def run(*args,cwd=root,env=None,**opts):
    print('Running',args[0],args[1],flush=True)
    sp.run(args,cwd=cwd,check=True,env=env,**opts)
def py(*args,**opts):run(sys.executable,'-B',*args,**opts)
def opt(*keys):return [x for k in keys if getattr(a,k) for x in ('--'+('raw-cache' if k=='cache' else k),getattr(a,k))]
def equal(file1,file2,fields):
    def rows(f):return sorted(tuple(row[k] for k in fields.split()) for row in csv.DictReader(f.open()))
    t=rows(file1)
    if not t or t!=rows(file2):raise ValueError(str(file1))
    print('Deterministic fields matched:',file1.name,len(t))
def digest(f):
    with f.open('rb') as s:return hashlib.file_digest(s,'sha256').hexdigest()
def check_graphs(names):
    for r in json.loads((root/'inputs/datasets.json').read_text()):
        if r['dataset'] in names:
            for k,f in [('edge_file_sha256','graph.u32'),('id_file_sha256','graph.ids.u32')]:
                path=a.graphs/r['dataset']/f
                if digest(path)!=r[k]:raise ValueError(str(path))
            print('Verified graph and ID map:',r['dataset'])
if g in ('recursive','roles','core','pokec'):
    py('recursive/scripts/replay.py','--suite','all' if g=='recursive' else g,'--out',W,*opt('cache','corepair','maint'))
elif g=='validation':run('bash','validation/scripts/rerun.sh',W)
else:
    W.mkdir(parents=True)
    if g=='graphs':
        py('inputs/prepare_graphs.py','--work',W,*(['--sources',a.cache] if a.cache else []),'amazon','astro','dblp','youtube','wiki','pokec','livejournal','orkut')
    elif g=='ordered':
        check_graphs(('astro','amazon','dblp','pokec','livejournal'))
        D=W/'sampling';stage(D)
        for f in ('results/raw/V.jsonl','results/processed/V.csv','results/processed/phase-medians.csv','results/checks.json','table-s2.tex'):
            (D/f).unlink()
        run('bash','measure.sh',cwd=D,env=dict(os.environ,NET=str(a.graphs)))
        for n in ['verify','table']:py('scripts/'+n+'.py',cwd=D)
        equal(D/'results/processed/V.csv',root/'sampling/results/processed/V.csv','case method pct trials q disc hL1 recall below')
    elif g=='controls':
        check_graphs(('astro','amazon','dblp'))
        D=W/'validation'
        for n in ['scripts','src']:shutil.copytree(root/'validation'/n,D/n)
        for n in ['raw','processed']:(D/'results'/n).mkdir(parents=True)
        b=W/'bin';b.mkdir()
        env=dict(os.environ,BIN=str(b),NET=str(a.graphs))
        for mode,tag in [([],''),(['-DFOCAL'],'2')]:
            run('g++','-pipe','-std=c++20','-O3',*mode,'-Isrc/compat/residual','-Isrc/compat/views/src','src/decouple.cpp','-o',b/('decouple'+tag),cwd=D)
        for extra in [[],['extra']]:py('scripts/decouple.py',*extra,env=env,cwd=D)
        py('scripts/dec_stats.py',cwd=D)
        equal(D/'results/processed/D_cells.csv',root/'validation/results/processed/D_cells.csv',
              'case rule rep exe n m size active aa as ss scheduled acted AA AS SS Q digest bank_hash total')
    elif g in ('epinions','gs-trace'):
        for n in ['scripts','src']:shutil.copytree(root/'recursive'/n,W/n)
        for n in ['work/bin','results']:(W/n).mkdir(parents=True)
        if g=='epinions':
            py('scripts/prepare.py','epinions',*opt('cache'),cwd=W)
            run('g++','-std=c++20','-O3','-DNDEBUG','src/triple_rows.cpp','-o','work/bin/triple_rows',cwd=W)
            out=W/'results/trace.csv'
            with out.open('wb') as f:run('work/bin/triple_rows','work/data/epinions/graph.db','131828','nested','4369','4370','4368','90',cwd=W,stdout=f)
            assert out.read_bytes()==(root/'recursive/results/fig-a-trace.csv').read_bytes()
            print('Five signed-arc states matched.')
        else:
            py('scripts/prepare.py','astro',*opt('cache'),cwd=W)
            py('scripts/build_native.py',*opt('corepair','maint'),cwd=W)
            shutil.copyfile(root/'recursive/results/archive52.txt',W/'results/archive52.txt')
            py('scripts/point_core.py',cwd=W)
            for s in ('original','callback'):
                n='corepoints-'+s+'.csv'
                equal(W/'results'/n,root/'recursive/results'/n,'pass row mode exits')
    elif g in ('sessions','spectrum'):
        check_graphs(('amazon','astro','dblp','youtube','wiki','pokec') if g=='sessions' else ('amazon','dblp','pokec','livejournal','orkut'))
        run('bash','scripts/core_campaign.sh',g,W,a.graphs)
spec={'campaign':g,'cpu_set':sorted(os.sched_getaffinity(0)),'python':platform.python_version(),'machine':platform.machine(),'compiler':sp.check_output(['g++','--version'],text=True).splitlines()[0]}
if Path('/proc/cpuinfo').exists():
    spec['cpu']=next((t.split(':',1)[-1].strip() for t in Path('/proc/cpuinfo').read_text().splitlines() if t.startswith('model name')),'unknown')
(W/'run.json').write_text(json.dumps(spec,indent=2)+'\n')
print('Campaign finished. Keep fresh clocks and RSS separate from reference measurements.')
