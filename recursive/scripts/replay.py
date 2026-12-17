"""Re-execute measurements in a new directory. Existing inputs and recorded receipts stay read-only."""
import argparse,os,shutil,subprocess,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--out',required=True,type=Path);p.add_argument('--raw-cache',type=Path);p.add_argument('--corepair',type=Path);p.add_argument('--maint',type=Path);p.add_argument('--suite',choices=['all','roles','core','pokec'],default='all');a=p.parse_args();dst=a.out.resolve()
if dst.exists():raise SystemExit('Choose a new replay output directory.')
for key in ('raw_cache','corepair','maint'):
 if getattr(a,key):setattr(a,key,getattr(a,key).resolve())
dst.mkdir(parents=True)
for folder in ('scripts','src'):
 shutil.copytree(root/folder,dst/folder,ignore=shutil.ignore_patterns('__pycache__'))
for folder in ('results','work/bin','work/data','work/raw','work/spool','work/policies'): (dst/folder).mkdir(parents=True,exist_ok=True)
shutil.copyfile(root/'results/archive52.txt',dst/'results/archive52.txt')
os.chdir(dst)
def py(name,*args):
 cmd=[sys.executable,'-B','scripts/'+name+'.py',*map(str,args)]
 print(' '.join(cmd),flush=True);subprocess.run(cmd,check=True)
def prepare(*names):py('prepare',*names,*(['--raw-cache',a.raw_cache] if a.raw_cache else []))
py('build')
if a.suite in ('all','roles'):
 prepare('alpha','otc','epinions')
 py('ablation');py('direct_checks');py('main_controls');py('density');py('density','--refine');py('crossings');py('confirm_phase');py('phase_envelope');py('sessions');py('point_sim');py('raw_points');py('session_oracle');py('reopen');py('fan','--tag','fan3','--cpu',7);py('path_bench');py('guard_family');py('residual_bench');py('signature_audit','alpha','otc','epinions')
 with Path('results/fig-a-trace.csv').open('w') as f:subprocess.run(['work/bin/triple_rows','work/data/epinions/graph.db','131828','nested','4369','4370','4368','90'],stdout=f,check=True)
if a.suite in ('all','core'):
 prepare('grqc','astro','dblp','amazon')
 opts=[]
 for flag in ('corepair','maint'):
  if getattr(a,flag):opts.extend(['--'+flag,getattr(a,flag)])
 py('build_native',*opts);py('core');py('core_h','--graphs','grqc','astro','--cpu',3);py('core_h','--graphs','dblp','--cpu',1);py('core_h','--graphs','amazon','--cpu',6);py('point_core')
if a.suite in ('all','pokec'):
 prepare('pokec');py('stress');py('ablation','--graphs','pokec','--rounds',3,'--cpu',4);py('signature_audit','pokec');py('residual_bench','--graphs','pokec','--rounds',3,'--cpu',4);py('pokec_points');py('pokec_width');py('integrity')
py('analyze')
