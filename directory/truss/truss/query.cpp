// Compiles the original truss prototype from the companion archive.
#define main truss_original_entry
#include "truss.cpp"
#undef main
#include <openssl/sha.h>
template<class T> string sha(const vector<T>& v) {
 unsigned char d[SHA256_DIGEST_LENGTH];
 SHA256((const unsigned char*)v.data(),v.size()*sizeof(T),d);
 ostringstream out; out<<hex<<setfill('0');
 for(auto c:d)out<<setw(2)<<(int)c;
 return out.str();
}
vector<E> read_input(string path) {
 if(path.ends_with(".u32"))return input(path);
 ifstream f(path);
 vector<E> es;
 int a,b;
 while(f>>a>>b)es.emplace_back(a,b);
 assert(f.eof()&&!es.empty());return es;
}
VI choose(const Truss& g,int want){
 VI d;for(int x=0;x<g.m;x++)if(g.live[x])d.push_back(x);
 if(want && want<int(d.size())){
  mt19937 rng(7117);shuffle(d.begin(),d.end(),rng);d.resize(want);sort(d.begin(),d.end());}
 return d;
}
struct Metrics{
 U groups=0,labels=0,candidates=0,events=0,keys=0,second=0,Q=0,B=0;
 double profile=0,join=0,replay=0,finish=0;
};
struct Result{
 Metrics t;
 vector<U> ledger;
};
Result prior(Truss &g,const VI& d,const string& mode,int p=0){
 Bank b(g,d,mode);
 double t=tick(); auto out=b.census(p);
 return {{b.rep.size(),b.labels,b.tested,b.certs,b.extra.size(),b.visits,b.represented,b.nonzero,
 b.profile,b.join,b.replay,tick()-t},move(out)};
}
// Independent synchronous reference. No oriented triangle lists or decremental support counters.
struct Recount {
 vector<vector<E>> adj;
 vector<E> ed;
 vector<unsigned char> alive,seen;
 VI base,changed,dirty;
 int tau;
 template<class Fn> void common(int e,Fn fn){
  auto [u,v]=ed[e];
  const auto &a=adj[u],&b=adj[v];
  for(size_t i=0,j=0;i<a.size()&&j<b.size();){
   if(a[i].first<b[j].first)++i;
   else if(b[j].first<a[i].first)++j;
   else {fn(a[i].second,b[j].second);++i;++j;}
  }
 }
 bool weak(int e){
  int s=0;
  common(e,[&](int i,int j){s+=alive[i]&alive[j];});
  return s<tau;
 }
 void flag(int e){if(alive[e]&&!seen[e]){seen[e]=1;dirty.push_back(e);}}
 // After a synchronous wave only edges sharing a triangle with a removed edge can lose support.
 void solve(){
  size_t first=0;
  while(first<changed.size()){
   size_t end=changed.size();
   for(size_t i=first;i<end;++i)alive[changed[i]]=0;
   for(size_t i=first;i<end;++i)common(changed[i],[&](int a,int b){flag(a);flag(b);});
   for(int e:dirty){seen[e]=0;if(weak(e))changed.push_back(e);}
   dirty.clear(); first=end;
  }
 }
 explicit Recount(const vector<E>& edges,int n,int k):adj(n),ed(edges),alive(ed.size(),1),seen(ed.size()),tau(k-2){
  for(int e=0;e<int(ed.size());++e){auto [x,y]=ed[e];adj[x].emplace_back(y,e);adj[y].emplace_back(x,e);}
  for(auto &a:adj){
   sort(a.begin(),a.end());
   for(int i=1;i<int(a.size());i++)assert(a[i].first!=a[i-1].first);
  }
  for(int e=0;e<int(ed.size());++e)if(weak(e))changed.push_back(e);
  solve();base.assign(alive.begin(),alive.end());changed.clear();
 }
 VI loss(int x,int y=-1){
  assert(alive[x]);changed.push_back(x);
  if(y>=0){assert(alive[y]);changed.push_back(y);}
  solve(); VI ans=changed;
  for(int e:changed)alive[e]=1;
  changed.clear();sort(ans.begin(),ans.end());return ans;
 }
};
struct Truth{
 vector<vector<U>> ledger;
 U B=0,Q=0;
 // Only nonempty differences are stored. Missing keys compare to an exact empty vector.
 unordered_map<U,VI> extra;
 vector<VI> F;
 Truth(Recount &r,const VI& d,int policies):ledger(policies,vector<U>(r.ed.size()*2)){
  const int m=r.ed.size(); F.reserve(d.size());
  for(int x:d)F.push_back(r.loss(x));
  for(int i=0;i<(int)d.size();i++)for(int j=i+1;j<(int)d.size();j++){
   int a=d[i],b=d[j];
   VI z=r.loss(a,b),y;
   auto ai=F[i].begin(),bj=F[j].begin();
   A w=wt(a),q=wt(b);
   for(int v:z){
    bool c=ai!=F[i].end()&&*ai==v,h=bj!=F[j].end()&&*bj==v;
    if(c)++ai;if(h)++bj;
    if(!c&&!h)y.push_back(v);
    for(int p=0;p<policies;p++)ledger[p][v+((!c&&!h)?m:0)]+=w[p]*q[p];
   }
   assert(ai==F[i].end()&&bj==F[j].end());
   if(!y.empty()){Q++;B+=y.size();extra[pairkey(a,b)]=move(y);}
  }
 }
 template<class BankType> void verify(const VI& d,BankType& b){
  for(int i=0;i<(int)d.size();i++){
   assert(F[i]==b.F[b.cl[d[i]]]);
   for(int j=i+1;j<(int)d.size();j++){
    auto x=extra.find(pairkey(d[i],d[j]));
    auto y=b.extra.find(pairkey(b.cl[d[i]],b.cl[d[j]]));
    assert((x==extra.end())==(y==b.extra.end()));
    if(x!=extra.end())assert(x->second==y->second);
   }
  }
 }
 void check(const Result& x,int p){
  assert(x.t.B==B && x.t.Q==Q);
  assert(x.ledger.size()==ledger[p].size());
  if(x.ledger.size())assert(memcmp(x.ledger.data(),ledger[p].data(),8*x.ledger.size())==0);
 }
};
#ifdef COMPACT
#include "compact.hpp"
#endif
Result run(Truss& g,const VI& d,string mode,int p=0){
#ifdef COMPACT
 if(mode=="compact"||mode=="rollback"||mode=="tight"){
   Engine eng(g,d,mode,p,false);
   return move(eng.r);
 }
#endif
 return prior(g,d,mode,p);
}
void verify(Truss& g, const VI& d,Truth &truth){
 for(string mode:{"factor","fast","group"}){
  Bank b(g,d,mode);truth.verify(d,b);
  assert(b.nonzero==truth.B && b.represented==truth.Q);
  for(int p=0;p<(int)truth.ledger.size();p++)assert(b.census(p)==truth.ledger[p]);
 }
#ifdef COMPACT
 for(string mode:{"compact","rollback","tight"}){
  for(int p=0;p<(int)truth.ledger.size();p++){
   Engine e(g,d,mode,p,true);
   truth.verify(d,e);truth.check(e.r,p);truth.check(run(g,d,mode,p),p);
  }
 }
#endif
}
void atlas(){
 int id,n,m;U graphs=0,settings=0,banks=0,weights=0,pairs=0,missing=0;
 while(cin>>id>>n>>m){
  graphs++;vector<E> e(m);for(auto& [x,y]:e)cin>>x>>y;
  for(int k=3;k<=7;k++){
   Truss g(e,k);Recount ref(e,n,k);
   VI base=oracle(n,e,k);assert(base==g.live&&base==ref.base);settings++;
   for(int a=0;a<m;a++){
    if(!base[a]){assert(oracle(n,e,k,a)==base);missing++;continue;}
    auto F=ref.loss(a);auto tmp=base;for(int x:F)tmp[x]=0;
    assert(tmp==oracle(n,e,k,a));
    for(int b=a+1;b<m;++b)if(base[b]){
     auto z=ref.loss(a,b);auto u=base;for(int x:z)u[x]=0;
     assert(u==oracle(n,e,k,a,b));
    }
   }
   for(int mask=0;mask<3;mask++){
    VI d;for(int a=0;a<m;a++)if(base[a]&&(mask==0||(mask==1&&a%2==0)||(mask==2&&d.size()<5)))d.push_back(a);
    Truth truth(ref,d,4);verify(g,d,truth);
    banks++;weights+=4;pairs+=U(d.size())*(d.size()-1)/2;
   }
  }
 }
 assert(graphs==1253&&settings==6265&&weights==75180&&pairs==98621);
 cout<<"{\"graphs\":"<<graphs<<",\"settings\":"<<settings<<",\"banks\":"<<banks<<",\"policies\":"<<weights<<",\"points\":"<<pairs<<",\"absent\":"<<missing<<",\"errors\":0}\n";
}
int main(int argc,char**argv){
 ios::sync_with_stdio(false);
 if(argc==1){atlas();return 0;}
 if(argc!=5)return 1;
 string path=argv[1],mode=argv[4];int k=stoi(argv[2]),b=stoi(argv[3]);
 assert(k>=3&&b>=0);
 double t=tick();auto es=read_input(path);double io=tick()-t;
 Truss g(move(es),k);
 t=tick();auto d=choose(g,b);double bank=tick()-t;
 if(mode=="shape"){
  cout<<path<<" "<<k<<" "<<g.m<<" "<<g.ts.size()<<" "<<g.csize<<" "<<accumulate(g.ok.begin(),g.ok.end(),0LL)<<"\n";return 0;}
 if(mode=="oracle"){
  Recount ref(g.es,g.n,k);assert(ref.base==g.live && (int)d.size()==b);
  Truth truth(ref,d,4);verify(g,d,truth);
  cout<<"{\"rows\":"<<g.m<<",\"bank\":"<<b<<",\"core\":"<<g.csize<<",\"k\":"<<k<<",\"pairs\":"<<U(b)*(b-1)/2<<",\"Q\":"<<truth.Q<<",\"B\":"<<truth.B<<",\"bank_sha\":\""<<sha(d)<<"\",\"ledger_sha\":[";
  for(int p=0;p<4;p++)cout<<(p?",":"")<<"\""<<sha(truth.ledger[p])<<"\"";
  cout<<"],\"errors\":0}\n";return 0;
 }
 t=tick();Result r=run(g,d,mode);double kernel=tick()-t;
 if(const char *f=getenv("LEDGER")){ofstream out(f,ios::binary);out.write((char*)r.ledger.data(),r.ledger.size()*8);assert(out);}
 if(getenv("CHECK")){
  Result orig=prior(g,d,"factor");assert(orig.ledger==r.ledger);
  assert(orig.t.Q==r.t.Q&&orig.t.B==r.t.B);
  if(mode!="rollback"&&mode!="fast")assert(orig.t.keys==r.t.keys);
  cout<<path<<" "<<k<<" "<<b<<" "<<mode<<" "<<sha(d)<<" "<<sha(r.ledger)<<" "<<r.t.Q<<" "<<r.t.B<<" "<<r.t.keys<<" exact\n";
  return 0;
 }
 t=tick();string fingerprint=sha(r.ledger),ids=sha(d);double digest=tick()-t;
 rusage ru{};getrusage(RUSAGE_SELF,&ru); auto &z=r.t;
 cout<<fixed<<setprecision(6)<<"{\"mode\":\""<<mode<<"\",\"k\":"<<k<<",\"m\":"<<g.m<<",\"triangles\":"<<g.ts.size()<<",\"core\":"<<g.csize<<",\"bank\":"<<d.size()<<",\"groups\":"<<z.groups<<",\"labels\":"<<z.labels<<",\"candidates\":"<<z.candidates<<",\"events\":"<<z.events<<",\"K\":"<<z.keys<<",\"second\":"<<z.second<<",\"Q\":"<<z.Q<<",\"B\":"<<z.B<<",\"rss_kib\":"<<ru.ru_maxrss<<",\"bank_sha\":\""<<ids<<"\",\"ledger_sha\":\""<<fingerprint<<"\",\"read_ms\":"<<io<<",\"triangles_ms\":"<<g.en<<",\"core_ms\":"<<g.comp<<",\"bank_ms\":"<<bank<<",\"profile_ms\":"<<z.profile<<",\"join_ms\":"<<z.join<<",\"replay_ms\":"<<z.replay<<",\"finalize_ms\":"<<z.finish<<",\"kernel_ms\":"<<kernel<<",\"digest_ms\":"<<digest<<"}\n";
}
