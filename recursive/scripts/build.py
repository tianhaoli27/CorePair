"""Compile standalone operators in the sandbox. Native core plans and external GS have their own pinned builder."""
import argparse,subprocess
from common import *
p=argparse.ArgumentParser();p.add_argument('--oracle-only',action='store_true');a=p.parse_args()
Path('work/bin').mkdir(parents=True,exist_ok=True)
items={'view_oracle':'oracle','engine':'engine','plain':'plain','width':'width','role':'role','path':'path','ablate':'ablate','audit3':'audit','residual':'residual','point_sim':'point_sim','raw_points':'raw_points','corebank':'corebank','pokec_input':'pokec_input','triple_rows':'triple_rows','pokec_points':'pokec_points','session_oracle':'session_oracle','residual_counter':'residual_counter'}
for dest,src in items.items():
 if a.oracle_only and dest!='view_oracle':continue
 cmd=['g++','-std=c++20','-O3','-DNDEBUG','src/'+src+'.cpp','-o','work/bin/'+dest]
 if src=='pokec_input':cmd.append('-lz')
 print(' '.join(cmd),flush=True);subprocess.run(cmd,check=True)
