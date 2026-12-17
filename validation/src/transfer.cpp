// No original external engine is claimed. Four policies, one common compile and bank.
// g++ -pipe -std=c++20 -O3 -I"$LAB3/src" transfer.cpp
#include <bits/stdc++.h>
#include <sys/resource.h>
#include "pairs.hpp"
using namespace std;using namespace wf;
using U=uint64_t;using VV=vector<Ints>;
U mix(U h,U v){return (h^v)*1099511628211ULL;}
void norm(Ints& a){sort(a.begin(),a.end());a.erase(unique(a.begin(),a.end()),a.end());}
using Product=array<vector<U32>,4>;
// Deletion events are lane masks. A disabled ID must be counted only once in a lane.
// Count down from post-prefix slack on the first change of a clause in this block.
struct Batch{
 const System&s; Machine& first;
 vector<U> dead,off,covered;vector<array<U,32>> bits;Ints dirty,old,marked;vector<pair<int,U>> Q;
 vector<int> tag;int epoch=0;U blocks=0,cost=0;
 Batch(const System& s,Machine& one):s(s),first(one),dead(s.n),off(s.ws.size()),covered(s.n),bits(s.clauses.size()),tag(s.clauses.size()){}
 void drop(int j,U mask){
  if(first.off[j])return;
  auto c=s.ws[j].clause;int r=s.clauses[c].row;if(first.dead[r])return;
  mask&=~(off[j]|dead[r]);if(!mask)return;
  if(!off[j])dirty.push_back(j);off[j]|=mask;
  int slack=first.count[c]-s.clauses[c].need;assert(slack>=0);
  if(slack>0){
   int width=bit_width((unsigned)slack);
   if(tag[c]!=epoch){for(int i=0;i<width;i++)bits[c][i]=-(U)((slack>>i)&1);tag[c]=epoch;}
   for(int i=0;mask&&i<width;i++){U t=bits[c][i];bits[c][i]^=mask;mask&=~t;}
  }
  if(mask){if(!dead[r])old.push_back(r);dead[r]|=mask;Q.push_back({r,mask});}
 }
 template<class Func>void run(int at,int to,const Ints& D,const VV& singleton,Func& emit){
  epoch++;blocks++;
  for(int j=at;j<to;j++){U mask=1ULL<<(j-at);
   for(int v:singleton[j]){if(!covered[v])marked.push_back(v);covered[v]|=mask;}
   for(int z:s.byinput[D[j]])drop(z,mask);
  }
  for(size_t j=0;j<Q.size();j++){auto [r,m]=Q[j];for(int w:s.bydep[r])drop(w,m);}
  for(int r:old){
    U m=dead[r]&~covered[r];while(m){int b=countr_zero(m);emit(at+b,r);m&=m-1;}dead[r]=0;}
  for(int w:dirty)off[w]=0;for(int v:marked)covered[v]=0;
  cost+=dirty.size();dirty.clear();old.clear();marked.clear();Q.clear();
 }
};
struct Engine{
 const System& s;Product& weights;Ints D;
 string mode;Stats st;vector<Answer> ans;Factors idx;vector<pair<U,int>> keys;
 U checks=0,blocks=0,visits=0;double prepare=0,work=0,project=0;
 Engine(const System&s,const Ints& bank,Product& w,string m):s(s),weights(w),D(bank),mode(m){
  U prep=now();
  if(m=="implicit"||m=="implicit0"){
   Builder b(s,st,m=="implicit",false);idx=b.build(w[0],"IMPLICIT");
   for(auto f:idx.keys)keys.emplace_back(key(f.a,f.b),f.payload);sort(keys.begin(),keys.end());
   U tt=now();prepare=(st.single)*1e-6;work=(tt-prep)*1e-6-prepare;
   for(auto& x:w)ans.push_back(idx.project(x));project=(now()-tt)*1e-6;visits=st.replays;checks=st.probes;return;
  }
  Machine mm(s);VV singles;Ints active,silent;
  for(int p=0;p<4;p++){ans.emplace_back(s.n);for(int e:D)ans[p].all.add(w[p][e]);}
  for(int e:D)if(!s.byinput[e].empty()){
   mm.erase(e);if(mm.rows.empty())silent.push_back(e);else{
    active.push_back(e);singles.push_back(mm.rows);norm(singles.back());
    for(int p=0;p<4;p++)for(int r:mm.rows)ans[p].single[r].add(w[p][e]);}
   mm.undo();}
  D=active;D.insert(D.end(),silent.begin(),silent.end());singles.resize(D.size());int b=D.size(),a=active.size();
  unique_ptr<Batch> lanes; if(m=="lanes")lanes=make_unique<Batch>(s,mm);
  Ints loc,seen; if(m=="frontier"){loc.assign(s.m,-1);seen.assign(b,-1);for(int j=0;j<b;j++)loc[D[j]]=j;
   // Checked once per compiled schema: each fact hits at most one ID per clause.
   for(int e:D){Ints z;for(int t:s.byinput[e])z.push_back(s.ws[t].clause);int old=z.size();norm(z);assert(old==int(z.size()));}}
  U t=now();prepare=(t-prep)*1e-6;
  for(int i=0;i<b-1;i++){
   mm.erase(D[i]);auto nr=mm.rows.size(),nw=mm.removed.size();
   auto emit=[&](int j,int row){for(int p=0;p<4;p++)ans[p].excess[row]+=Wide(w[p][D[i]])*w[p][D[j]];};
   auto visit=[&](int j){visits++;mm.erase(D[j]);
    for(size_t l=nr;l<mm.rows.size();l++)if(!has(singles[j],mm.rows[l]))emit(j,mm.rows[l]);mm.undo(nr,nw);};
   if(m=="lanes"){
    for(int j=i+1;j<b;j+=64)lanes->run(j,min(b,j+64),D,singles,emit);visits+=b-i-1;
   }else if(m=="frontier"){
    // Active-active by prefix rollback. A silent second can fire only at a newly tight clause.
    for(int j=i+1;j<a;j++)visit(j);
    Ints candidates;for(int wid:mm.removed){int c=s.ws[wid].clause;auto h=s.clauses[c];
     if(mm.dead[h.row]||mm.count[c]!=h.need)continue;
     for(int t=h.begin;t<h.end;t++)if(!mm.off[t]){
      ++checks;int e=s.ws[t].input;if(e<0)continue;int j=loc[e];
      if(j>i&&j>=a&&seen[j]!=i){seen[j]=i;candidates.push_back(j);}
     }}
    for(int j:candidates)visit(j);
   }else{assert(m=="rollback");for(int j=i+1;j<b;j++)visit(j);}
   mm.undo();
  }
  work=(now()-t)*1e-6;if(lanes){blocks=lanes->blocks;checks=lanes->cost;}
 }
 U points(const Ints& ids){
  U h=1469598103934665603ULL;mt19937 rr(977);Machine* p=nullptr;unique_ptr<Machine> machine;
  if(!mode.starts_with("implicit")){machine=make_unique<Machine>(s);p=machine.get();}
  for(int q=0;q<512;q++){
   size_t x=rr()%ids.size(),y=rr()%ids.size();if(x==y)y=(y+1)%ids.size();
   int e=ids[x],f=ids[y];Ints ret;
   if(p){p->erase(e);p->erase(f);ret=p->rows;norm(ret);p->undo();}
   else{int a=idx.group[e],b=idx.group[f];
    if(a>=0)ret=idx.single[a];
    if(b>=0&&a!=b)ret.insert(ret.end(),idx.single[b].begin(),idx.single[b].end());
    if(a>=0&&b>=0&&a!=b){auto z=lower_bound(keys.begin(),keys.end(),pair<U,int>(key(a,b),-1));
     if(z!=keys.end()&&z->first==key(a,b)){auto& l=idx.extra[z->second];ret.insert(ret.end(),l.begin(),l.end());}}
    norm(ret);}
   h=mix(h,ret.size());for(int v:ret)h=mix(h,v);
  }return h;
 }
};
int main(int argc,char**argv){
 U start=now();string name=argv[1],mode=argv[5];int n=stoi(argv[2]),k=stoi(argv[3]),b=stoi(argv[4]);Raw raw;
 if(name=="cycle"){raw.n=n;for(int i=0;i<n;i++)raw.edges.push_back({i,(i+1)%n,1});}
 else raw=read_graph(name,n,k!=0);
 U t=now();auto s=k?compile_core(raw,k):compile_sim(raw,pattern("nested"));U c=now();
 Ints d;for(int i=0;i<s.m;i++)if(s.eligible[i])d.push_back(i);
 mt19937 rng(7117);if(b>0&&b<int(d.size())){shuffle(d.begin(),d.end(),rng);d.resize(b);sort(d.begin(),d.end());}
 if(b==-3){assert(k==0);d={4368,4369,4370};}
 Product w;for(auto& v:w)v.resize(s.m);
 for(int e:d){w[0][e]=1;w[1][e]=e%7==0?4294967295u:(1+23u*e%101);w[2][e]=(e%2==0);w[3][e]=w[1][e]*w[2][e];}
 U before=now();Engine m(s,d,w,mode);U after=now();U h=1469598103934665603ULL;
 for(auto& a:m.ans){auto [z,r]=a.finish("-");h=mix(mix(h,z),r);}
 U p0=now();U ph=m.points(d);U finish=now();rusage rr{};getrusage(RUSAGE_SELF,&rr);
 cout<<setprecision(10)<<s.n<<","<<s.m<<","<<d.size()<<","<<m.visits<<","<<m.blocks<<","<<m.checks<<","<<(t-start)*1e-6<<","<<(c-t)*1e-6<<","<<(before-c)*1e-6<<","<<m.prepare<<","<<m.work<<","<<m.project<<","<<(after-before)*1e-6<<","<<(p0-after)*1e-6<<","<<(finish-p0)*1e-6<<","<<(finish-start)*1e-6<<","<<rr.ru_maxrss<<","<<h<<","<<ph<<"\n";
}
