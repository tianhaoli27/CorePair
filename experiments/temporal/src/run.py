import csv, pathlib, subprocess, argparse
p=argparse.ArgumentParser();p.add_argument('--root',default='.');p.add_argument('--output',default='results/contacts');p.add_argument('--college',action='store_true');a=p.parse_args()
r=pathlib.Path(a.root).resolve();out=pathlib.Path(a.output).resolve();out.mkdir(parents=True,exist_ok=True)
work=out/'logs';work.mkdir(exist_ok=True)
exe=r/'work/decision'
groups={'fixed_school':'work','adaptive_school':'work_sensitivity','fixed_office':'work_external','adaptive_office':'work_external_adaptive'}
if a.college: groups={"college":"college"}
base=[];states=[];bench=[]
for group,d in groups.items():
    folder=(r/'work/college') if a.college else (r/'work/contacts'/d)
    for c in csv.DictReader(open(folder/'cases.csv')):
        case=c['case'];k=case.split('_k')[1];name=group+'_'+case
        path=folder/case.split('_k')[0]/('k'+k)/'case.txt'
        mode='allcheck' if int(c['core_n'])<=30 and int(c['bank'])<=100 else 'normal'
        prefix=work/name
        cmd=[str(exe),str(path),name,mode,str(prefix)]
        print('RUN',name,flush=True)
        z=subprocess.run(cmd,check=True,text=True,capture_output=True).stdout.strip()
        row=dict(zip('case,n,core_n,bank,held,train_H0,train_A0,held_H0,held_A0,mode'.split(','),z.split(',')))
        row.update(group=group,original_case=case);base.append(row)
        for target,suffix in [(states,'states'),(bench,'bench')]:
            target.extend(dict(x,group=group,original_case=case) for x in csv.DictReader(open(str(prefix)+'_'+suffix+'.csv')))
        for data,label in [(base,'baseline'),(states,'states'),(bench,'bench')]:
            if data:
                with open(out/(label+'.csv'),'w') as f:
                    w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
