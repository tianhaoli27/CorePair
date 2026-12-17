"""Render the article exhibits and the technical notes in a fresh directory."""
from pathlib import Path
import os,sys,subprocess as sp,hashlib,shutil,json,re
from stage_sampling import ROOT as root, stage
if len(sys.argv)!=3: raise SystemExit('Usage: python3 -B scripts/render.py NEW_DIRECTORY TEMPLATE_DIRECTORY')
work,tpl=map(lambda p:Path(p).resolve(),sys.argv[1:])
if work.exists(): raise SystemExit('Use a new directory')
if root in work.parents and root/'.work' not in work.parents: raise SystemExit('Select a new directory outside the repository or under .work/')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
work.mkdir(parents=True)
for line in (root/'checks/template.sha256').read_text().splitlines():
    h,n=line.split()
    if sha(tpl/n)!=h:raise SystemExit('Template mismatch: '+n)
    shutil.copyfile(tpl/n,work/n)
for n in ('plots','tables'):shutil.copytree(root/n,work/n)
(work/'figures').mkdir()
for p in (root/'figures').glob('*.tex'):shutil.copy(p,work/'figures')
stage(work/'sampling')
for p in (root/'docs/tex').glob('*.tex'):shutil.copy(p,work)
# ReportLab uses its constant-date setting unless a parent TeX build sets this variable.
plot_env = os.environ.copy()
plot_env.pop('SOURCE_DATE_EPOCH', None)
def py(*a):sp.run([sys.executable,'-B',*a],cwd=work,check=True,env=plot_env)
py('sampling/scripts/table.py')
py('plots/collect.py',root,root/'recursive')
py('plots/draw.py')
py('plots/supports.py')
for k in ['plots/values.json','plots/supports.json','sampling/table-s2.tex']:
    if (work/k).read_bytes()!=(root/k).read_bytes():raise ValueError('Payload changed: '+k)
env=dict(os.environ,LC_ALL='C',TZ='UTC',SOURCE_DATE_EPOCH='1797033600',FORCE_SOURCE_DATE='1')
def build(name,src,pages):
    d=work/name;d.mkdir()
    for i in (1,2):
        with (d/f'run-{i}.txt').open('wb') as log:
            sp.run(['pdflatex','-no-shell-escape','-halt-on-error','-file-line-error','-interaction=nonstopmode','-output-directory='+name,src],cwd=work,check=True,env=env,stdout=log)
    f=d/(Path(src).stem+'.pdf')
    log=f.with_suffix('.log').read_text(errors='replace')
    if re.search(r'Overfull \\[hv]box|undefined references|multiply defined|undefined citations',log):raise ValueError('See '+str(f.with_suffix('.log')))
    info=sp.check_output(['pdfinfo',f],text=True)
    assert re.search(r'Pages:\s+'+str(pages)+r'\s',info)
    fonts=sp.check_output(['pdffonts',f],text=True).splitlines()[2:]
    assert all(s.split()[-5]=='yes' and 'Type 3' not in s and 'DejaVu' not in s for s in fonts)
    assert len(sp.check_output(['pdfimages','-list',f],text=True).splitlines())==2
    return f
t=build('diagrams','figures/diagrams.tex',1)
s=build('add','technical_notes.tex',14)
ref=root/'docs/technical_notes.pdf'
pics=sorted((root/'figures').glob('*.pdf'))
assert len(pics)==9
output={p.name:sha(p)==sha(work/'figures'/p.name) for p in pics}
assert all((work/'figures'/p.name).stat().st_size>0 for p in pics)
output['docs/technical_notes.pdf']=sha(s)==sha(ref)
report={'payloads_equal':True,'byte_equal':output,'technical_notes_sha256':sha(s),'diagrams_sha256':sha(t)}
(work/'render.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report))
if not all(output.values()):
    print('Renderer-dependent PDF bytes differ. Check render.json and the toolchain, then inspect the new output.',file=sys.stderr)
    if os.getenv('STRICT_PDF')=='1':raise SystemExit(1)
