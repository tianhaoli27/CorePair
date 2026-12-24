"""Paired optimizer evaluation on first settings in fixed cohorts and new domain.
Select by case order, not outcomes. Same tie breaking and zero-loss screen."""
import csv, pathlib, subprocess, pandas as pd, argparse
p=argparse.ArgumentParser();p.add_argument('--out',default='results/contacts/optimizer');a=p.parse_args()
out=pathlib.Path(a.out);out.mkdir(parents=True,exist_ok=True)
root=pathlib.Path('.');exe=root/'work/decision'
groups={'fixed_school':root/'work/contacts/work','fixed_office':root/'work/contacts/work_external','college':root/'work/college'}
results=[]
for group,folder in groups.items():
 # First 3 settings in recorded order, and last 3 to cover sparse later snapshots.
 cases=list(csv.DictReader(open(folder/'cases.csv')))
 chosen=cases[:3]+cases[-3:]
 expected=pd.read_csv(root/('results/college' if group=='college' else 'results/contacts')/'states.csv')
 for c in chosen:
  case=c['case'];name=group+'_'+case;path=folder/case.split('_k')[0]/('k'+case.split('_k')[1])/'case.txt'
  for rep in range(3):
   for i in range(2):
    mode='deltaopt' if (rep+i)%2 else 'implicit'
    # normal program without benchmark for optimizer-only; alpha=50 selected from output.
    prefix=out/f'{name}_{rep}_{mode}'
    subprocess.run([str(exe),str(path),name,mode,str(prefix)],check=True,capture_output=True,text=True)
    z=pd.read_csv(str(prefix)+'_states.csv');z=z[z.alpha==50]
    for _,row in z.iterrows():
     ref=expected[(expected.case==name)&(expected.alpha==50)&(expected.budget==row.budget)].iloc[0]
     for k in ['pin_ids','train_hidden','train_all','held_hidden','held_all','candidates','pruned','score_calls']:assert str(row[k])==str(ref[k]),(name,k,row[k],ref[k])
     results.append(dict(row,mode=mode,rep=rep,group=group))
   print(name,rep,flush=True)
   pd.DataFrame(results).to_csv(out/'optimizer.csv',index=False)
