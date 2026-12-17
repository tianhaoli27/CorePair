"""Build a post-hoc control-variate comparator from the primary runner without
editing the runner. Requires the exact file from this package."""
import os
from pathlib import Path
L=Path(__file__).resolve().parents[1]
s=(L/'src/significance.cpp').read_text()
def sub(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
sub('if(!isolated||mode=="degreeIS"||mode=="uniform"){','if(false){')
sub('unordered_set<u64> uniq;V','unordered_map<u64,vector<int>> starts;unordered_set<u64> uniq;V')
sub('if(uniq.insert(pair_key(a,b))','starts[pair_key(sc[a].edge,sc[b].edge)].push_back(v);if(uniq.insert(pair_key(a,b))')
sub('if(uniq.insert(pair_key(p.group','starts[pair_key(sc[p.group].edge,e)].push_back(v);if(uniq.insert(pair_key(p.group')
sub('ks[2].push_back','starts[pair_key(silent[0].e,silent[1].e)].push_back(v);ks[2].push_back')
sub('bool full=mode=="census";','mode="stratified";bool full=false;')
sub('for(string method:{"boundaryIS","stratified"})','for(string method:{"stratified"})')
sub('Simulator sm(g,k);V pred(n);','Simulator sm(g,k);V pred=seedmass;')
sub('auto& out=sm.run(x.e,x.f);','auto& list=starts.at(pair_key(x.e,x.f));auto& out=sm.run(x.e,x.f);')
sub('if(!present(x.i)&&!present(x.j))','if(!binary_search(list.begin(),list.end(),v)&&!present(x.i)&&!present(x.j))')
sub('score.score(method,seed,q,build+', 'score.score("control",seed,q,build+')
sub('auto z=best(x);double mass=',r'''auto z=best(x);
  if(method=="seedonly"||method=="slack"||method=="control"){
   auto cut=b[truth.back()];auto pcut=x[z.back()];int strict=0,ties=0,below=0,abovehit=0,eqhit=0,eq=0,above=0;
   unordered_set<int> answer(truth.begin(),truth.end());
   for(int v:z)below+=(b[v]<cut);
   for(int v=0;v<int(a.size());++v)if(!a[v]){
    strict+=(b[v]>cut);ties+=(b[v]==cut);
    above+=x[v]>pcut;eq+=x[v]==pcut;
    if(answer.count(v)){abovehit+=x[v]>pcut;eqhit+=x[v]==pcut;}
   }
   cout<<"tie,"<<method<<","<<seed<<","<<cov<<","<<cut<<","<<strict<<","<<ties<<","<<below<<","<<abovehit+max(0,100-above-(eq-eqhit))<<","<<abovehit+min(100-above,eqhit)<<"\n";
  }
  double mass=''')
(Path(os.environ['BIN'])/'cv.cpp').write_text(s)

