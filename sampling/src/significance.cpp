// Compile against eef457d, see scripts/build.sh. Do not define NDEBUG.
#include <bits/stdc++.h>
#define main embedded_implicit_main
#include "paircore_implicit.cpp"
#undef main
#include "index.hpp"
using namespace std;
using V=vector<double>;
using Ul=unsigned long long;
static double now(){return clock_s()*1e3;}
static int rss(){rusage r{};getrusage(RUSAGE_SELF,&r);return r.ru_maxrss;}
bool isolated=false;
struct Scores{
 Scores()=default;
 vector<int> truth; vector<u64> a,b;double H=0,B=0,N=0,T=0;int hidden=0;
 vector<int> best(const V& x){vector<int> v;for(int i=0;i<(int)x.size();++i)if(!a[i])v.push_back(i);
  if(v.size()>100){nth_element(v.begin(),v.begin()+100,v.end(),[&](int i,int j){return x[i]>x[j]||(x[i]==x[j]&&i<j);});v.resize(100);}
  sort(v.begin(),v.end(),[&](int i,int j){return x[i]>x[j]||(x[i]==x[j]&&i<j);});return v;}
 Scores(const vector<u64>& a0,const vector<u64>& b0,u64 m):a(a0),b(b0){
  for(int v=0;v<(int)b.size();v++){B+=b[v];N+=double(c2(m)-c2(m-a[v]))+b[v];if(!a[v]){H+=b[v];hidden+=b[v]>0;}}
  truth=best(V(b.begin(),b.end()));for(int i:truth)T+=b[i];assert(hidden>=100);
 }
 void score(string method,int seed,u64 q,double prep,double query,int mem,const V& x,double cov=-1){
  if(isolated){u64 h=1469598103934665603ULL;for(double y:x)h=(h^bit_cast<u64>(y))*1099511628211ULL;
  cout<<"isolated,"<<method<<","<<seed<<","<<q<<","<<prep<<","<<query<<","<<mem<<","<<h<<"\n";return;}
  auto z=best(x);double mass=0,rec=0,hit=0,over=0,powp=1,le=0,he=0,obs=0,prec=0;
  unordered_set<int> ut,uz;int common=0;for(int j=0;j<100;j++){
   ut.insert(truth[j]);common+=uz.count(truth[j]);uz.insert(z[j]);common+=ut.count(z[j]);
   over+=.05*powp*common/(j+1.);powp*=.95;mass+=b[z[j]];prec+=b[z[j]]>0;
  }
  over+=powp*common/100.;
  for(int i:z)if(ut.count(i)){rec++;hit+=x[i]>0;}
  for(int i=0;i<(int)b.size();i++){le+=abs(x[i]-b[i]);if(!a[i]){he+=abs(x[i]-b[i]);obs+=x[i]>0&&b[i]>0;}}
  if(method=="degree")he=le=obs=hit=-1;
  cout<<"score,"<<method<<","<<seed<<","<<q<<","<<prep<<","<<query<<","<<mem<<","<<(obs<0?-1:obs/hidden)<<","<<(he<0?-1:he/H)<<","<<(le<0?-1:le/B)<<","<<(le<0?-1:le/N)<<","<<rec/100<<","<<(hit<0?-1:hit/100)<<","<<rec/(200-rec)<<","<<over<<","<<mass/T<<","<<prec/100<<","<<cov<<"\n";
 }
};
u64 digest(const vector<int>&ids,const vector<u64>&a,const vector<u64>&b){
 u64 h=1469598103934665603ULL;for(int i=0;i<(int)a.size();i++)for(u64 z:{u64(ids[i]),a[i],b[i]})h=(h^z)*1099511628211ULL;return h;
}
void resident(const char* path){
 double t=now();factors::Index ix(path);double lifted=now();
 for(int rep=0;rep<4;rep++){
  double s=now();vector<u64>a(ix.nodes.size()),b(a.size()),w(ix.singles.size());
  for(auto e:ix.edges)if(!(e.group&factors::quiet_tag))w[e.group]++;
  for(size_t i=0;i<w.size();i++)for(int v:ix.singles.row(i))a[v]+=w[i];
  for(size_t i=0;i<ix.keys.size();i++){
   u64 key=ix.keys[i];unsigned j=key;
   u64 z=w[key>>32]*((j&factors::quiet_tag)?1:w[j]);
   for(int v:ix.extras.row(i))b[v]+=z;
  }
  for(size_t i=0;i<ix.centers.size();i++){u64 z=c2(ix.members.row(i).size());for(int v:ix.stars.row(i))b[v]+=z;}
  vector<int> ids(ix.nodes.begin(),ix.nodes.end());u64 h=digest(ids,a,b);double stop=now();
  cout<<"resident,"<<rep<<","<<lifted-t<<","<<stop-s<<","<<h<<","<<rss()<<","<<ix.bytes()<<"\n";
 }
}
struct Key{int i,j,e,f;u64 mass;};
struct Wedge{int v;u64 end;};
int main(int argc,char** argv){
 cout<<setprecision(10);
 if(string(argv[1])=="resident"){resident(argv[2]);return 0;}
 int k=stoi(argv[2]);int run=stoi(argv[3]);string mode=argv[4];
 double start=now();ifstream in(argv[1],ios::binary|ios::ate);size_t size=in.tellg();assert(in&&size%8==0);
 in.seekg(0);vector<Edge> es(size/8);in.read((char*)es.data(),size);int nn=0;for(auto [u,v]:es)nn=max({nn,u+1,v+1});
 Graph orig(move(es),nn);double loaded=now();vector<int> ids;auto g=induced_core(orig,k,ids);double core=now();
 int n=g.n,m=g.edge.size();u64 P=c2(m);vector<int> bank(m);iota(bank.begin(),bank.end(),0);Factors none(nullptr);
 auto pr=build_profiles(g,k,bank,ids,none);auto& a=pr.a;auto& sc=pr.active;
 double prof=now();int prefixrss=rss();cout<<"prefix,"<<loaded-start<<","<<core-loaded<<","<<prof-core<<","<<prefixrss<<","<<n<<","<<m<<","<<sc.size()<<"\n";
 isolated=mode!="exact"&&mode!="suite";
 Scores score;Result res;
 {if(!isolated){
  double s=now();Access access;res=query(g,k,ids,pr,none,access);double end=now();auto h=digest(ids,a,res.node);
  cout<<"exact,"<<end-s<<","<<h<<","<<rss()<<","<<res.pairs<<","<<res.replays<<","<<dec(res.extra)<<","<<access.csr_arcs<<"\n";
  if(mode=="exact")return 0;
  score=Scores(a,res.node,m);V ones(n);vector<u64> hist;
  for(int v=0;v<n;v++)if(!a[v]&&res.node[v])hist.push_back(res.node[v]);sort(hist.begin(),hist.end());
  cout<<"census,"<<score.hidden<<","<<setprecision(17)<<score.H<<","<<score.N<<","<<score.T;
  for(double d:{0.,.1,.5,.9,.99,1.})cout<<","<<hist[size_t(d*(hist.size()-1))];cout<<"\n"<<setprecision(10);
  score.score("exact",0,res.replays,0,end-s,rss(),V(res.node.begin(),res.node.end()));
  }
  if(!isolated||mode=="cheap"){double f0=now();V zero(n);double f1=now();score.score("first",0,0,0,f1-f0,prefixrss,zero);
  for(string name:{"degree","slack"}){
   double t=now();V a1(n);for(int v=0;v<n;v++)if(!a[v])a1[v]=name=="degree"?-g.degree(v):(g.degree(v)==k+1?double(c2(k+1)):0);
   score.score(name,0,0,0,now()-t,prefixrss,a1);
  }
  if(isolated)return 0;}
  if(!isolated||mode=="degreeIS"||mode=="uniform"){
  // Profile all raw draws through an independent sparse two-edge replay.
  double dd=now();vector<Wedge> wg;u64 W=0;
  if(mode!="uniform")for(int v=0;v<n;v++)if(g.degree(v)==k+1){W+=c2(k+1);wg.push_back({v,W});}double wedge=now()-dd;
  double tagt=now();vector<int> tag(m,-1);DSU cc(n);
  for(auto [v,u]:g.edge)if(g.degree(u)==k&&g.degree(v)==k)cc.join(v,u);
  vector<int> rt(n,-1);
  auto seedof=[&](int e){auto [v,u]=g.edge[e];return g.degree(v)==k?cc.root(v):g.degree(u)==k?cc.root(u):-1;};
  for(int i=0;i<(int)sc.size();i++)rt[seedof(sc[i].edge)]=i;
  for(int e=0;e<m;e++){int r=seedof(e);tag[e]=r==-1?-1:rt[r];}
  double tagpre=now()-tagt;
  // The tag is redundant: even uniform pairs can be evaluated by three local peels.
  // We charge for it here because the conditional one-peel route uses it.
  for(string method:{"uniform","degreeIS"})if(!isolated||mode==method)for(int trial=0;trial<(isolated?1:7);trial++){
   int seed=7117+101*(isolated?run:trial);mt19937_64 rng(seed);auto pick=[&](u64 k){return uniform_int_distribution<u64>(0,k-1)(rng);};
   double t=now();V acc(n);Simulator sim(g,k);u64 prev=0,hits=0;double dur=0;
   for(u64 q:{4096,65536,1048576}){
    if(isolated&&q!=65536)continue;
    for(;prev<q;prev++){
     bool bias=method=="degreeIS"&&W;int e,f;
     if(bias&&(rng()&1)){
      u64 z=pick(W);int v=lower_bound(wg.begin(),wg.end(),z+1,[](Wedge x,u64 o){return x.end<o;})->v;
      int i=pick(k+1),j=pick(k);if(j>=i)j++;e=g.arc[g.off[v]+i].e;f=g.arc[g.off[v]+j].e;
     }else{e=pick(m);f=pick(m-1);if(f>=e)f++;}
     auto [u,v]=g.edge[e];auto [w,x]=g.edge[f];int c=(u==w||u==x)?u:(v==w||v==x)?v:-1;bool tight=c!=-1&&g.degree(c)==k+1;
     if(tag[e]<0&&tag[f]<0&&!tight)continue;
     double weight=bias?2./(1./P+(tight?1./W:0.)):P;
     auto& row=sim.run(e,f);bool plus=false;
     for(int y:row){auto present=[&](int l){return l>=0&&binary_search(sc[l].fell.begin(),sc[l].fell.end(),y);};
      if(!present(tag[e])&&!present(tag[f])){acc[y]+=weight;plus=true;}}
     hits+=plus;
    }
    V pred=acc;for(auto& val:pred)val/=q;dur+=now()-t;
    score.score(method,seed,q,tagpre+(method=="uniform"?0:wedge),dur,rss(),pred,double(hits)/q);t=now();
   }
  }
  if(isolated)return 0;}
  // Compile the first-round certificates only. The scoring object is not read by this path.
  double t=now();vector<vector<Entry>> post(n);
  for(int i=0;i<(int)sc.size();i++)for(auto& r:sc[i].boundary)post[r.node].push_back({i,&r});
  array<vector<Key>,3> ks;unordered_set<u64> uniq;V seedmass(n);
  for(int v=0;v<n;v++){
   auto& items=post[v];int slack=g.degree(v)-k;
   if(slack<=0)continue;
   sort(items.begin(),items.end(),[](auto a,auto b){return a.record->unavailable.size()>b.record->unavailable.size();});
   for(int i=0;i<(int)items.size();i++)for(int j=i+1;j<(int)items.size();j++){
    auto p=items[i],q=items[j];if(int(p.record->unavailable.size()+q.record->unavailable.size())<=slack)break;
    if(witnesses(*p.record,*q.record,slack)){
     int a=p.group,b=q.group;u64 z=u64(sc[a].weight)*sc[b].weight;seedmass[v]+=z;
     if(uniq.insert(pair_key(a,b)).second)ks[0].push_back({a,b,sc[a].edge,sc[b].edge,z});
    }}
   if(slack>1&&(items.empty()||items.front().record->unavailable.size()!=u64(slack)))continue;
   vector<Arc> silent;g.each(v,[&](Arc arc){if(pr.quiet.contains(arc))silent.push_back(arc);});
   if(slack==1&&silent.size()>=2){u64 z=c2(silent.size());ks[2].push_back({-1,-1,silent[0].e,silent[1].e,z});seedmass[v]+=z;}
   for(auto p:items){
    auto& r=p.record->unavailable;if(r.size()!=u64(slack))break;
    for(auto [u,e]:silent)if(!binary_search(r.begin(),r.end(),u)){u64 z=sc[p.group].weight;seedmass[v]+=z;
     if(uniq.insert(pair_key(p.group,silent_token(e))).second)ks[1].push_back({p.group,-1,sc[p.group].edge,e,z});}
   }
  }
  double build=now()-t;u64 K=0,mass=0;
  for(auto& ss:ks){K+=ss.size();for(auto& r:ss)mass+=r.mass;}if(!isolated)assert(K==res.replays&&mass==res.pairs);
  if(!isolated)for(int i=0;i<n;i++)assert(seedmass[i]<=score.b[i]);
  cout<<"support,"<<ks[0].size()<<","<<ks[1].size()<<","<<ks[2].size()<<","<<build<<"\n";
  if(!isolated||mode=="seedonly")score.score("seedonly",0,0,build,0,rss(),seedmass);
  if(mode=="seedonly")return 0;
  bool full=mode=="census";if(full)mode="stratified";
  t=now();vector<u64> ends;vector<Key> flat;u64 c=0;if(mode!="stratified")for(auto& ss:ks)for(auto x:ss){ends.push_back(c+=x.mass);flat.push_back(x);}double cum=now()-t;
  for(string method:{"boundaryIS","stratified"})if(!isolated||mode==method)for(int trial=0;trial<(isolated?1:7);trial++){
   int seed=7117+101*(isolated?run:trial);
   for(int pct:{1,10,50,100}){if(isolated&&pct!=(full?100:10))continue;
    mt19937_64 rng(seed);double t=now();Simulator sm(g,k);V pred(n);u64 q=0;
    double choose_ms=0, eval_ms=0;
    auto eval=[&](Key x,double wt){auto& out=sm.run(x.e,x.f);for(int v:out){
      auto present=[&](int i){return i>=0&&binary_search(sc[i].fell.begin(),sc[i].fell.end(),v);};
      if(!present(x.i)&&!present(x.j))pred[v]+=wt;}};
    if(method=="boundaryIS"){
     q=(K*pct+99)/100;
     for(u64 j=0;j<q;j++){u64 z=uniform_int_distribution<u64>(1,mass)(rng);auto p=lower_bound(ends.begin(),ends.end(),z)-ends.begin();eval(flat[p],double(mass)/q);}
    }else for(auto& ss:ks){
      size_t n0=ss.size(),b=(n0*pct+99)/100;if(!b)continue;q+=b;
      // ordered replay. Preserve the partial Fisher-Yates sample, then restore
      // the support order within AA, AS or SS before starting the replay.
      double start_pick=now();
      vector<unsigned> order(n0);iota(order.begin(),order.end(),0);
      if(n0>b){
        for(size_t j=0;j<b;j++)
          swap(order[j],order[uniform_int_distribution<size_t>(j,n0-1)(rng)]);
        sort(order.begin(),order.begin()+b);
      }
      double start_eval=now();
      choose_ms+=start_eval-start_pick;
      for(size_t j=0;j<b;j++){
        const auto& x=ss[order[j]];
        eval(x,x.mass*double(n0)/b);
      }
      eval_ms+=now()-start_eval;
    }
    double dur=now()-t;
    if(method=="stratified")cout<<"phases,"<<seed<<","<<pct<<","<<q<<","<<choose_ms<<","<<eval_ms<<","<<dur-choose_ms-eval_ms<<"\n";
    score.score(method,seed,q,build+(method=="boundaryIS"?cum:0),dur,rss(),pred,pct);
    if(full){vector<u64> x(pred.begin(),pred.end());cout<<"verify,"<<digest(ids,a,x)<<"\n";}else if(method=="stratified"&&pct==100)for(int i=0;i<n;i++)assert(pred[i]==score.b[i]);
   }
  }
 }
}
