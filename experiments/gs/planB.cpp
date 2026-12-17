// Full and restricted banks. Input is the normalized simple undirected edge file.
// Only CSR construction and extraction are shared with the serial check below.
#define main legacy_command
#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Wreturn-type"
#include "paircore_implicit.cpp"
#pragma GCC diagnostic pop
#undef main
#include <omp.h>
#include <sched.h>
#include <openssl/evp.h>
#include <memory>
#include <cstring>
#include <iomanip>
#include <cstdlib>
#include <cstdio>
#include <bit>
#include <cassert>
#include <sys/stat.h>
using namespace std;
static_assert(endian::native==endian::little && sizeof(Edge)==8);

void must(bool x,const char* what){if(!x)throw runtime_error(what);}
void pin(int num){
 cpu_set_t mask;
 CPU_ZERO(&mask); CPU_SET(num,&mask);
 must(!sched_setaffinity(0,sizeof mask,&mask) && sched_getcpu()==num,"pin");
}
void launch(int t){
 omp_set_dynamic(0);omp_set_num_threads(t);
 #pragma omp parallel
 {
  if (omp_get_num_threads()!=t)abort();
  pin(omp_get_thread_num());
 }
}

// Remove low-degree rows in the input CSR. Preserve original order of both IDs
// and edges. Reuse the allocated CSR buffers to bound the peak footprint.
void compact_core(Graph& g,int k,vector<int>& ids) {
 vector<int> d(g.n),q,keep(g.n,-1);
 for(int v=0;v<g.n;v++)if((d[v]=g.degree(v))<k)q.push_back(v);
 for(size_t j=0;j<q.size();++j)g.each(q[j],[&](Arc x){
  if(--d[x.v]==k-1)q.push_back(x.v);
 });
 ids.clear();ids.reserve(g.n-q.size());
 int n=0;
 for(int v=0;v<g.n;++v)if(d[v]>=k){keep[v]=n++;ids.push_back(v);}
 if(n==g.n)return;
 g.off[0]=0;
 for(int i=0;i<n;i++)g.off[i+1]=g.off[i]+d[ids[i]];
 auto ptr=g.off;
 int count=0;
 for(auto xy:g.edge) {
  int u=keep[xy.u],v=keep[xy.v]; if((u|v)<0)continue;
  g.edge[count]={u,v};g.arc[ptr[u]++]={v,count};g.arc[ptr[v]++]={u,count};++count;
 }
 must(g.off[n]==2*count,"core edge count");
 g.n=n; g.edge.resize(count);g.arc.resize(2*count);g.off.resize(n+1);
}
struct Bank {
 int m;
 bool full;
 vector<int> sub;
 Bank(const Graph& g,int b,int seed):m(g.edge.size()),full(!b||b>=m) {
  if(full)return;
  sub.resize(m);iota(sub.begin(),sub.end(),0);
  mt19937 gen(seed);shuffle(sub.begin(),sub.end(),gen);
  sub.resize(b);sort(sub.begin(),sub.end());m=b;
 }
 vector<int> explicit_rows()const{
  if(!full)return sub;
  vector<int> v(m);iota(v.begin(),v.end(),0);return v;
 }
};
struct Clocked {
 double read{},csr{},core{},bank{},groups{},profile{},invert{},join{},dedup{},replay{},reduce{},kernel{},finalize{},sha{},all{};
};
struct Answer {
 vector<u64> a,b;u64 pairs{},K{},stars{},groups{},posts{},candidates{},fingerprint{};
 Wide mass{},allcount{};
 bool same(const Answer& x)const{
  return a==x.a&&b==x.b&&pairs==x.pairs&&K==x.K&&stars==x.stars&&groups==x.groups&&posts==x.posts;
 }
};
Answer reference(const Graph& g,int k,const Bank& bank,const vector<int>& ids){
 auto keys=bank.explicit_rows();
 Factors disabled(nullptr); Access access;
 auto p=build_profiles(g,k,keys,ids,disabled);
 auto result=query(g,k,ids,p,disabled,access);
 Answer z; z.a=move(p.a);z.b=move(result.node);
 z.pairs=result.pairs;z.K=result.replays;z.stars=result.stars;z.groups=p.active.size();
 z.posts=p.explicit_posts;
 return z;
}

struct Star {int e,f;u64 weight;};
struct alignas(64) Local {
 vector<u64> keys;
 vector<Star> stars;
 unique_ptr<Simulator> sim;
 vector<u64> partial;
 vector<Arc> silent;
 u64 pairs{};
};
Answer parallel_B(const Graph& g,int k,const Bank& bank,int threads,Clocked& mark) {
 const double start=clock_s();
 Answer out;launch(threads);
 vector<Scenario> sc;
 SilentBank quiet(g,k,bank.full);
 {
  DSU ds(g.n);
  for(int u=0;u<g.n;u++)if(g.degree(u)==k)g.each(u,[&](Arc a){if(a.v<u&&g.degree(a.v)==k)ds.join(u,a.v);});
  vector<int> idx(g.n,-1);
  auto add=[&](int u,int e){
   int& p=idx[ds.root(u)];
   if(p<0){p=sc.size();sc.emplace_back(e);}
   ++sc[p].weight;
  };
  if(bank.full) {
   // A tight-tight edge belongs to the lower endpoint. All other tight
   // incidences own their edge. No full-bank bitmap is needed.
   for(int u=0;u<g.n;u++)if(g.degree(u)==k)
    g.each(u,[&](Arc a){if(u<a.v||g.degree(a.v)!=k)add(u,a.e);});
  }else{
   for(int e:bank.sub){auto [u,v]=g.edge[e];
    if(g.degree(u)==k)add(u,e);
    else if(g.degree(v)==k)add(v,e);
    else quiet.mark(e);
   }
  }
 }
 out.groups=sc.size();const double gdone=clock_s();
 vector<Local> pool(threads);
 #pragma omp parallel
 {
  auto& w=pool[omp_get_thread_num()];
  w.sim=make_unique<Simulator>(g,k);
  #pragma omp for schedule(dynamic,128)
  for(size_t i=0;i<sc.size();i++)w.sim->profile(sc[i]);
 }
 const double pdone=clock_s();
 out.a.assign(g.n,0);
 vector<int> ptr(g.n+1);
 for(const auto& s:sc){
  for(int v:s.fell)out.a[v]+=s.weight;
  for(auto& u:s.boundary)ptr[u.node+1]++;
 }
 partial_sum(ptr.begin(),ptr.end(),ptr.begin());
 out.posts=ptr.back();
 vector<Entry> ps(ptr.back());
 {auto cursor=ptr;
  for(size_t i=0;i<sc.size();++i)for(const auto& b:sc[i].boundary)
   ps[cursor[b.node]++]={int(i),&b};
 }
 const double idone=clock_s();
 #pragma omp parallel
 {
  auto& w=pool[omp_get_thread_num()];
  #pragma omp for schedule(dynamic,256)
  for(int v=0;v<g.n;v++){
   const int slack=g.degree(v)-k;
   int st=ptr[v],stop=ptr[v+1];
   if(slack==0||(slack>1&&st==stop))continue;
   if(stop-st>1)sort(ps.begin()+st,ps.begin()+stop,
       [](const Entry& a,const Entry& b){return a.record->unavailable.size()>b.record->unavailable.size();});
   for(int i=st;i<stop;++i){
    const auto& a=ps[i];
    for(int j=i+1;j<stop;++j){
     const auto& b=ps[j];
     if(int(a.record->unavailable.size()+b.record->unavailable.size())<=slack)break;
     if(witnesses(*a.record,*b.record,slack))w.keys.push_back(pair_key(a.group,b.group));
    }
   }
   if(slack>1 && (st==stop||int(ps[st].record->unavailable.size())!=slack))continue;
   auto& s=w.silent;s.clear();
   g.each(v,[&](Arc a){if(quiet.contains(a))s.push_back(a);});
   if(slack==1&&s.size()>=2)w.stars.push_back({s[0].e,s[1].e,u64(c2(s.size()))});
   for(int i=st;i<stop;++i){
    const auto& a=ps[i];const auto& u=a.record->unavailable;
    if(int(u.size())<slack)break;
    for(const auto& z:s)if(!binary_search(u.begin(),u.end(),z.v))
      w.keys.push_back(pair_key(a.group,silent_token(z.e)));
   }
  }
 }
 const double jdone=clock_s();
 vector<u64> tasks;
 vector<Star> stars;
 for(const auto& w:pool){out.candidates+=w.keys.size();out.stars+=w.stars.size();}
 tasks.reserve(out.candidates);stars.reserve(out.stars);
 for(auto& w:pool){tasks.insert(tasks.end(),w.keys.begin(),w.keys.end());stars.insert(stars.end(),w.stars.begin(),w.stars.end());}
 sort(tasks.begin(),tasks.end());
 tasks.erase(unique(tasks.begin(),tasks.end()),tasks.end());
 out.K=tasks.size()+stars.size();
 const double ddone=clock_s();
 #pragma omp parallel
 {
  auto& w=pool[omp_get_thread_num()];
  w.partial.assign(g.n,0);
  auto& sim=*w.sim;
  #pragma omp for schedule(dynamic,64) nowait
  for(size_t x=0;x<stars.size();++x){
   const Star& s=stars[x];
   for(int v:sim.run(s.e,s.f))w.partial[v]+=s.weight;
   w.pairs+=s.weight;
  }
  #pragma omp for schedule(dynamic,64)
  for(size_t x=0;x<tasks.size();++x) {
   const u64 key=tasks[x];Token i=key>>32,j=key;
   const auto& a=sc[i];const Scenario* b=(j&silent_tag)?nullptr:&sc[j];
   const int e=b?b->edge:int(j&~silent_tag);
   const u64 weight=u64(a.weight)*(b?b->weight:1);
   w.pairs+=weight;
   for(int v:sim.run(a.edge,e)){
    if(binary_search(a.fell.begin(),a.fell.end(),v))continue;
    if(b&&binary_search(b->fell.begin(),b->fell.end(),v))continue;
    w.partial[v]+=weight;
   }
  }
 }
 const double rdone=clock_s();
 for(auto& w:pool)out.pairs+=w.pairs;
 out.b=move(pool[0].partial);
 if(threads>1){
  #pragma omp parallel for schedule(static)
  for(int v=0;v<g.n;++v){
   u64 sum=out.b[v];
   for(int i=1;i<threads;i++)sum+=pool[i].partial[v];
   out.b[v]=sum;
  }
 }
 const double end=clock_s();
 mark.groups=gdone-start;mark.profile=pdone-gdone;mark.invert=idone-pdone;
 mark.join=jdone-idone;mark.dedup=ddone-jdone;mark.replay=rdone-ddone;mark.reduce=end-rdone;
 return out;
}


struct Row {uint32_t id,d;u64 a,b,total;};
static_assert(sizeof(Row)==32);
string ledger(const Graph& g,const Bank& bank,const vector<int>& ids,Answer& z,Clocked& mark) {
 const double st=clock_s();
 z.fingerprint=1469598103934665603ULL; z.mass=z.allcount=0;
 EVP_MD_CTX* ctx=EVP_MD_CTX_new();
 must(ctx&&EVP_DigestInit_ex(ctx,EVP_sha256(),nullptr)==1,"SHA init");
 array<Row,2048> data;
 size_t pos=0;
 auto flush=[&]{
  if(pos)must(EVP_DigestUpdate(ctx,data.data(),pos*sizeof(Row))==1,"sha");
  pos=0;
 };
 for(int i=0;i<g.n;++i){
  u64 a=z.a[i],b=z.b[i];
  const Wide total=c2(bank.m)-c2(bank.m-a)+b;
  must(total<=c2(bank.m),"row count");
  z.mass+=b;z.allcount+=total;
  for(auto p:{u64(ids[i]),a,b}){z.fingerprint^=p;z.fingerprint*=1099511628211ULL;}
  data[pos++]={uint32_t(ids[i]),uint32_t(g.degree(i)),a,b,u64(total)};
  if(pos==data.size())flush();
 }
 flush();array<uint8_t,32> buf;unsigned int bytes;
 must(EVP_DigestFinal_ex(ctx,buf.data(),&bytes)==1&&bytes==buf.size(),"SHA256");
 EVP_MD_CTX_free(ctx);
 string value;for(auto c:buf){value+="0123456789abcdef"[c>>4];value+="0123456789abcdef"[c&15];}
 mark.finalize=clock_s()-st;
 return value;
}

// Degree recomputation over retained vertices, independent of CSR and rollback.
vector<char> survivors(int n,const vector<Edge>& es,int k,int e=-1,int f=-1) {
 vector<char> alive(n,1);
 for(;;){
  vector<int> d(n);bool stable=true;
  for(int i=0;i<int(es.size());i++)if(i!=e&&i!=f){
   auto [u,v]=es[i];
   if(alive[u]&&alive[v]){d[u]++;d[v]++;}
  }
  for(int i=0;i<n;i++)if(alive[i]&&d[i]<k)alive[i]=0,stable=false;
  if(stable)return alive;
 }
}
void check_atlas(int nt){
 int idx,n,m;u64 cases=0,cells=0,pairs=0,graphs=0;
 while(cin>>idx>>n>>m){
  ++graphs;vector<Edge> es(m);for(auto& e:es)cin>>e.u>>e.v;
  for(int k=1;k<=max(1,n-1);++k){
   Graph g(es,n);vector<int> ids;
   compact_core(g,k,ids);
   auto survive=survivors(n,es,k);vector<int> expected,ren(n,-1);
   for(int i=0;i<n;i++)if(survive[i]){ren[i]=expected.size();expected.push_back(i);}
   must(ids==expected,"core ids");
   int pos=0;
   for(auto [x,y]:es)if(survive[x]&&survive[y]){
    auto e=g.edge.at(pos++);must(e.u==ren[x]&&e.v==ren[y],"induced edge");
   }
   must(pos==int(g.edge.size()),"m");
   for(int b:{0,max(1,pos/2)}){
    ++cases;
    Bank bank(g,b,7117);auto d=bank.explicit_rows();Clocked q;
    auto serial=reference(g,k,bank,ids);auto z=parallel_B(g,k,bank,nt,q);
    must(serial.same(z),"serial mismatch");
    must(ledger(g,bank,ids,serial,q)==ledger(g,bank,ids,z,q),"bad ledger sha");
    vector<u64> a(g.n),ex(g.n);vector<vector<char>> alone(pos);
    u64 Q=0;cells+=2*g.n;
    for(int e:d){
     alone[e]=survivors(g.n,g.edge,k,e);
     for(int v=0;v<g.n;v++)a[v]+=!alone[e][v];
     for(int f:d)if(f<e){
      ++pairs;auto both=survivors(g.n,g.edge,k,e,f);
      bool hit=false;
      for(int v=0;v<g.n;v++)if(!both[v]&&alone[e][v]&&alone[f][v]){++ex[v];hit=true;}
      Q+=hit;
     }
    }
    must(z.a==a&&z.b==ex&&z.pairs==Q,"synchronous oracle");
   }
  }
 }
 must(graphs==1253,"incomplete atlas");
 cout<<"{\"graphs\":"<<graphs<<",\"threads\":"<<nt<<",\"bank_cases\":"<<cases<<",\"pairs\":"<<pairs<<",\"vertex_counters\":"<<cells<<",\"mismatches\":0}\n";
}

int main(int argc,char** argv){
 try{
  if(argc==3&&string(argv[1])=="atlas"){check_atlas(stoi(argv[2]));return 0;}
  if(argc!=7)throw runtime_error("check|bench|pinned normalized.u32 k bank seed threads");
  string mode=argv[1];
  int k=stoi(argv[3]),bank=stoi(argv[4]),seed=stoi(argv[5]),t=stoi(argv[6]);
  must(k>=1&&bank>=0&&t>0&&(mode=="bench"||mode=="pinned"||mode=="check"),"arguments");
  pin(0);
  double start=clock_s();Clocked mark;vector<Edge> es;
  {
   ifstream f(argv[2],ios::binary|ios::ate);must(bool(f),"open graph");
   auto bytes=f.tellg();must(bytes>=0&&bytes%sizeof(Edge)==0&&bytes/8<INT32_MAX/2,"byte count");
   es.resize(size_t(bytes)/8);
   f.seekg(0);
   if(bytes)must(bool(f.read(reinterpret_cast<char*>(es.data()),bytes)),"read");
  }
  int n=0;for(auto [x,y]:es)n=max(n,1+max(x,y));
  const size_t m=es.size();
  const double read=clock_s();Graph g(move(es),n);
  const double csr=clock_s();vector<int> ids;
  if(mode=="check"&&m<=2000000) {
   vector<int> orig; Graph old=induced_core(g,k,orig);compact_core(g,k,ids);
   must(orig==ids&&old.off==g.off&&old.edge.size()==g.edge.size(),"core rows");
   if(!g.edge.empty())must(memcmp(old.edge.data(),g.edge.data(),g.edge.size()*sizeof(Edge))==0&&
     memcmp(old.arc.data(),g.arc.data(),g.arc.size()*sizeof(Arc))==0,"core adjacency bytes");
  }else compact_core(g,k,ids);
  const double cd=clock_s();
  Bank D(g,bank,seed);const double bd=clock_s();
  mark.read=read-start;mark.csr=csr-read;mark.core=cd-csr;mark.bank=bd-cd;
  if(mode=="check"){
   auto a=reference(g,k,D,ids);
   string h=ledger(g,D,ids,a,mark);
   for(int i=1;i<=t;i*=2){
    auto x=parallel_B(g,k,D,i,mark);
    string hx=ledger(g,D,ids,x,mark);
    must(a.same(x)&&h==hx,"input-specific parity");
    cout<<"{\"gate\":\"serial_vs_omp\",\"threads\":"<<i<<",\"sha256\":\""<<h<<"\",\"rows\":"<<g.n<<",\"core_edges\":"<<g.edge.size()<<",\"bank\":"<<D.m<<",\"K\":"<<x.K<<",\"Q\":"<<x.pairs<<",\"B\":"<<dec(x.mass)<<",\"fnv\":"<<x.fingerprint<<",\"mismatches\":0}\n";
   }
   return 0;
  }
  Answer a=mode=="pinned"?reference(g,k,D,ids):parallel_B(g,k,D,t,mark);
  mark.kernel=clock_s()-bd;
  const string h=ledger(g,D,ids,a,mark);
  mark.all=clock_s()-start;
  rusage ru{};getrusage(RUSAGE_SELF,&ru);
  const double other=mark.kernel-(mark.groups+mark.profile+mark.invert+mark.join+mark.dedup+mark.replay+mark.reduce);
  cout<<fixed<<setprecision(9)<<"{\"mode\":\""<<mode<<"\",\"threads\":"<<t<<",\"n\":"<<n<<",\"m\":"<<m<<",\"k\":"<<k<<",\"bank\":"<<D.m<<",\"core_n\":"<<g.n<<",\"core_m\":"<<g.edge.size()<<",\"seed\":"<<seed<<",\"K\":"<<a.K<<",\"stars\":"<<a.stars<<",\"AA_AS_raw\":"<<a.candidates<<",\"groups\":"<<a.groups<<",\"posts\":"<<a.posts<<",\"Q\":"<<a.pairs<<",\"B\":"<<dec(a.mass)<<",\"total\":"<<dec(a.allcount)<<",\"fnv\":"<<a.fingerprint<<",\"sha256\":\""<<h<<"\",\"read_s\":"<<mark.read<<",\"csr_s\":"<<mark.csr<<",\"core_s\":"<<mark.core<<",\"bank_s\":"<<mark.bank<<",\"groups_s\":"<<mark.groups<<",\"profile_s\":"<<mark.profile<<",\"invert_s\":"<<mark.invert<<",\"join_s\":"<<mark.join<<",\"dedup_s\":"<<mark.dedup<<",\"replay_s\":"<<mark.replay<<",\"reduce_s\":"<<mark.reduce<<",\"kernel_rest_s\":"<<other<<",\"kernel_s\":"<<mark.kernel<<",\"finalize_s\":"<<mark.finalize<<",\"all_s\":"<<mark.all<<",\"rss_kib\":"<<ru.ru_maxrss<<"}\n";
  return 0;
 }catch(exception& e){cerr<<e.what()<<endl;return 2;}
}

