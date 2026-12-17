#include <bits/stdc++.h>
#include <omp.h>
#include <unistd.h>
#include <sched.h>
#include "corepair_common.hpp"
#include "index.hpp"
#include "ours-csr-new/seq-csr-new.h"
#include "ours-csr-new/par-csr-new.h"
#include "journal.hpp"
using namespace std;
using namespace factors;
thread_local int cnt_Vs=0,cnt_Vp=0,cnt_S=0,cnt_tag=0,cnt_rebalance_max_tag=0,cnt_edge=0,cnt_edge2=0;
thread_local int cnt_omorder=0,cnt_ominsert=0,cnt_omdelete=0,cnt_ominsert_mid=0,cnt_omsplit=0,cnt_Q_size=0;
int optTest=0,optBufferQ=0,g_debug=0,g_wait_i=0;
unsigned int g_lock_type=CAS_LOCK;
static long ns(){return chrono::duration_cast<chrono::nanoseconds>(chrono::steady_clock::now().time_since_epoch()).count();}
static long peak(){rusage u{};getrusage(RUSAGE_SELF,&u);return u.ru_maxrss;}
static void require(bool value,string_view msg){if(!value)throw runtime_error(string(msg));}
struct Row {Id id,deg;u64 a,b,N;};
static_assert(sizeof(Row)==32);
struct Query {Id a,b;int type;};
static Graph getH(const char* path,vector<int>& ids,int k){
 ifstream f(path,ios::binary|ios::ate);auto size=f.tellg();require(size>0&&size%8==0,"input length");
 f.seekg(0);vector<Edge> es(size_t(size)/8);
 require(bool(f.read((char*)es.data(),size)),"read");
 int n=0;for(auto [u,v]:es)n=max(n,v+1);
 return induced_core(Graph(move(es),n),k,ids);
}
static vector<pair<int,int>> packed(const Graph& h){
 vector<pair<int,int>> es;es.reserve(h.edge.size());
 for(auto [u,v]:h.edge) es.emplace_back(u,v);
 return es;
}
struct State {
 GRAPH csr;vector<int> core,order;SeqCM::CoreMaint engine;
 State(vector<pair<int,int>>& edges,int n):csr(gadget::CreateOurCSRGRAPH(edges,n,edges.size())),core(n),order(n),engine(n,csr,core){
  engine.ComputeCore(core,order,true);engine.Init(order);
 }
 void erase(Edge e){engine.EdgeRemove(e.u,e.v);}
};
// Synchronous frontiers on the immutable H. Each edge is credited once at a survivor.
struct Oracle {
 const Graph& h;const int k;
 vector<int> degree,marked,fallen;int epoch=0;
 vector<int> gone;
 Oracle(const Graph& h,int k):h(h),k(k),degree(h.n),marked(h.n),fallen(h.n){}
 vector<int>& run(int e,int f=-1){
  ++epoch;gone.clear();
  auto hit=[&](int v){
   if(fallen[v]==epoch)return;
   if(marked[v]!=epoch){marked[v]=epoch;degree[v]=h.degree(v);}
   if(--degree[v]<k){gone.push_back(v);fallen[v]=epoch;}
  };
  for(int a:{e,f})if(a>=0){auto [u,v]=h.edge[a];hit(u);hit(v);}
  for(size_t b=0;b<gone.size();){
   size_t end=gone.size();
   while(b<end){int v=gone[b++];h.each(v,[&](Arc t){if(t.e!=e&&t.e!=f)hit(t.v);});}
  }
  sort(gone.begin(),gone.end());return gone;
 }
};
static vector<Query> sample(const Index& index, u64 requested, int seed, bool aa){
 vector<vector<Id>> md(index.singles.size());
 for(Id i=0;i<index.edges.size();++i){Id a=index.edges[i].group;if(!(a&quiet_tag))md.at(a).push_back(i);}
 vector<u64> end;u64 pairs=0;
 for(auto code:index.keys){
  Id a=code>>32,b=Id(code);
  pairs+=md[a].size()*((b&quiet_tag)?(aa?0:1):md[b].size());end.push_back(pairs);
 }
 if(!aa)for(Id i=0;i<index.centers.size();++i){pairs+=c2(index.members.row(i).size());end.push_back(pairs);}
 require(pairs>=requested,"insufficient pairs");
 mt19937_64 rng(seed);set<u64> selected;
 for(u64 i=pairs-requested;i<pairs;++i){
  u64 j=uniform_int_distribution<u64>(0,i)(rng);
  if(!selected.insert(j).second)selected.insert(i);
 }
 vector<Query> result;
 for(auto t:selected){
  size_t j=upper_bound(end.begin(),end.end(),t)-end.begin();
  t-=j?end[j-1]:0;
  Query q;
  if(j<index.keys.size()){
   Id a=index.keys[j]>>32,b=Id(index.keys[j]);
   if(b&quiet_tag)q={md[a][t],b&~quiet_tag,1};
   else q={md[a][t/md[b].size()],md[b][t%md[b].size()],0};
  }else{
   auto list=index.members.row(j-index.keys.size());size_t a=0;
   while(t>=list.size()-a-1){t-=list.size()-a-1;++a;}
   q={list[a],list[a+1+t],2};
  }
  if(rng()&1)swap(q.a,q.b);
  result.push_back(q);
 }
 shuffle(result.begin(),result.end(),rng);return result;
}
static void sorted_callback(const vector<int>& ids,int k,vector<Id>& ans){
 ans.clear();for(auto [v,level]:changed)if(level==k)ans.push_back(ids[v]);
 sort(ans.begin(),ans.end());
}
static void trace_digest(corepair_meta::Sha256& digest,const Query& q,const vector<Id>& ans){
 Id hdr[]={q.a,q.b,Id(ans.size())};digest.update(hdr,sizeof(hdr));digest.update(ans.data(),ans.size()*4);
}
static void make_trace(const char* input, int k,const char* directory,const char* path, int nquery,int seed){
 vector<int> ids;Graph h=getH(input,ids,k);
 Index idx(directory,k);idx.verify_integrity();
 require(h.n==int(idx.nodes.size())&&idx.edges.size()==h.edge.size(),"index sizes");
 auto edges=packed(h);State engine(edges,h.n);
 for(int v=0;v<h.n;++v)require(Id(ids[v])==idx.nodes[v]&&engine.core[v]>=k,"vertex identities");
 for(size_t e=0;e<edges.size();++e)require(idx.edges[e].u==Id(edges[e].first)&&idx.edges[e].v==Id(edges[e].second),"edge identities");
 auto qs=sample(idx,nquery,seed,false);
 Oracle oracle(h,k);vector<Id> ref,ans,tmp;corepair_meta::Sha256 check;
 ofstream file(path);file.exceptions(ios::badbit|ios::failbit);
 int n[3]={};u64 size=0;set<pair<Id,Id>> seen;
 for(auto q:qs){
  require(seen.insert(minmax(q.a,q.b)).second,"duplicate pair");
  auto sa=oracle.run(q.a);auto sb=oracle.run(q.b);auto& both=oracle.run(q.a,q.b);
  int extra=0;ref.clear();
  for(int v:both){
   ref.push_back(ids[v]);
   if(!binary_search(sa.begin(),sa.end(),v)&&!binary_search(sb.begin(),sb.end(),v))++extra;
  }
  require(extra>0&&idx.corrected(q.a,q.b),"not interacting");
  idx.decode(q.a,q.b,ans,tmp);require(ans==ref,"index mismatch");
  for(int rev=0;rev<2;++rev){
   changed.clear();engine.erase(h.edge[rev?q.b:q.a]);engine.erase(h.edge[rev?q.a:q.b]);
   sorted_callback(ids,k,ans);require(ans==ref,"callback mismatch");rewind_log(0);
  }
  file<<q.a<<' '<<q.b<<' '<<q.type<<'\n';++n[q.type];trace_digest(check,q,ref);size+=ref.size();
 }
 cout<<"{\"queries\":"<<qs.size()<<",\"aa\":"<<n[0]<<",\"as\":"<<n[1]<<",\"ss\":"<<n[2]<<",\"vertices\":"<<h.n<<",\"edges\":"<<h.edge.size()<<",\"rows\":"<<size<<",\"disk_arrays\":"<<accumulate(idx.identity.sizes->begin(),idx.identity.sizes->end(),u64(0))<<",\"errors\":0,\"both_orders\":true,\"sha256\":\""<<check.finish()<<"\"}\n";
}
static void points(const char* input,int k,const char* directory,const char* trace,int pass,bool decode){
 vector<Query> qs;ifstream f(trace);
 for(Query q;f>>q.a>>q.b>>q.type;)qs.push_back(q);
 require(!qs.empty(),"empty trace");
 vector<Id> ans,tmp;vector<int> ids;unique_ptr<Graph> h;
 unique_ptr<Index> idx;unique_ptr<State> engine;vector<pair<int,int>> edges;
 auto before=ns(),ready=before;
 if(decode)idx=make_unique<Index>(directory,k);
 else{
  h=make_unique<Graph>(getH(input,ids,k));ready=ns();
  edges=packed(*h);engine=make_unique<State>(edges,h->n);
 }
 auto start=ns();
 ans.reserve(decode?idx->nodes.size():ids.size());tmp.reserve(ans.capacity());
 struct Timing {long update,project,reset;Id count;};
 vector<Timing> t(qs.size());
 vector<int> order(qs.size());iota(order.begin(),order.end(),0);mt19937 random(7117+pass);
 // Checksum the full answer vectors after both the warm and measured pass.
 vector<vector<Id>> outputs(qs.size());string fingerprint;
 for(int lap=0;lap<2;++lap){
  shuffle(order.begin(),order.end(),random);
  for(int i:order){auto q=qs[i];long t0=ns(),t1,t2,t3;
   if(decode){idx->decode(q.a,q.b,ans,tmp);t1=t0;t2=ns();t3=t2;}
   else{
    changed.clear();engine->erase(h->edge[q.a]);engine->erase(h->edge[q.b]);t1=ns();
    sorted_callback(ids,k,ans);t2=ns();rewind_log(0);changed.clear();t3=ns();
   }
   t[i]={t1-t0,t2-t1,t3-t2,Id(ans.size())};outputs[i]=ans;
  }
  corepair_meta::Sha256 digest;for(size_t i=0;i<qs.size();++i)trace_digest(digest,qs[i],outputs[i]);
  auto d=digest.finish();if(lap)require(fingerprint==d,"order instability");fingerprint=d;
 }
 cout<<"{\"precore_ns\":"<<(ready-before)<<",\"init_ns\":"<<(start-ready)<<",\"rss_kib\":"<<peak()<<",\"sha256\":\""<<fingerprint<<"\"}\n";
 for(int i:order){auto [a,b,c,z]=t[i];cout<<i<<','<<a<<','<<b<<','<<c<<','<<z<<'\n';}
}

static void bind(int threads){
 omp_set_dynamic(0);omp_set_num_threads(threads);
 #pragma omp parallel
 {
  int id=omp_get_thread_num();cpu_set_t cpu;CPU_ZERO(&cpu);CPU_SET(id,&cpu);
  if(sched_setaffinity(0,sizeof(cpu),&cpu)||sched_getcpu()!=id||omp_get_num_threads()!=threads)abort();
 }
}
static void aggregate(string mode,const char* input,int k,int b,int seed,int threads,bool check){
 auto a=ns();vector<int> ids;Graph h=getH(input,ids,k);
 require(b<=int(h.edge.size())&&b>1,"bank size");
 vector<int> bank(h.edge.size());iota(bank.begin(),bank.end(),0);
 mt19937 r(seed);shuffle(bank.begin(),bank.end(),r);bank.resize(b);sort(bank.begin(),bank.end());
 vector<Row> rows(h.n);
 for(int i=0;i<h.n;++i)rows[i]={Id(ids[i]),Id(h.degree(i)),0,0,0};
 auto base=ns(),init=base,apply=base,done=base;
 u64 copies=0,calls=0;
 if(mode=="seq"){
  auto edges=packed(h);
  bind(threads);
  vector<unique_ptr<State>> engines(threads);vector<vector<u64>> correction(threads);
  vector<vector<int>> alone(b);
  #pragma omp parallel for schedule(static,1)
  for(int t=0;t<threads;++t){
   engines[t]=make_unique<State>(edges,h.n);correction[t].assign(h.n,0);
  }
  init=ns();
  #pragma omp parallel
  {
   const int id=omp_get_thread_num();auto& engine=*engines[id];
   #pragma omp for schedule(dynamic,8)
   for(int i=0;i<b;++i){
    changed.clear();engine.erase(h.edge[bank[i]]);
    for(auto [u,level]:changed)if(level==k)alone[i].push_back(u);
    sort(alone[i].begin(),alone[i].end());rewind_log(0);
   }
   #pragma omp for schedule(dynamic,1)
   for(int i=0;i<b-1;++i){
    changed.clear();engine.erase(h.edge[bank[i]]);auto mark=undo_log.size();
    for(int j=i+1;j<b;++j){
     changed.clear();engine.erase(h.edge[bank[j]]);
     for(auto [u,level]:changed)if(level==k&&!binary_search(alone[j].begin(),alone[j].end(),u))++correction[id][u];
     rewind_log(mark);
    }
    rewind_log(0);
   }
  }
  apply=ns();
  for(auto& v:alone)for(int u:v)++rows[u].a;
  for(auto& counts:correction)for(int v=0;v<h.n;++v)rows[v].b+=counts[v];
  for(auto& t:rows)t.N=c2(b)-c2(b-t.a)+t.b;
  copies=threads;calls=b+b-1+c2(b);done=ns();
 }else if(mode=="par"){
  bind(threads);
  copies=b+c2(b);
  require(copies*h.n<=2200000&&copies*h.edge.size()<26000000,"snapshot cap");
  vector<pair<int,int>> edges,removals;edges.reserve(copies*h.edge.size());
  int offset=0;
  auto copy_state=[&](int i,int j){
   for(auto [u,v]:h.edge)edges.emplace_back(u+offset,v+offset);
   for(int e:{i,j})if(e>=0){auto [u,v]=h.edge[bank[e]];removals.emplace_back(u+offset,v+offset);}
   offset+=h.n;
  };
  for(int i=0;i<b;++i)copy_state(i,-1);
  for(int i=0;i<b;++i)for(int j=i+1;j<b;++j)copy_state(i,j);
  auto graph=gadget::CreateOurCSRGRAPH(edges,offset,edges.size());
  vector<int> core(offset),order(offset);ParCM::CoreMaint engine(offset,graph,core);
  engine.ComputeCore(core,order,true);engine.Init(order);
  init=ns();
  engine.ParallelEdgeRemove(removals,removals.size(),0,true);
  apply=ns();
  for(int j=0;j<int(copies);++j)for(int v=0;v<h.n;++v){
   if(core[j*h.n+v]<k){
    if(j<b)++rows[v].a;else ++rows[v].N;
   }
  }
  for(auto& t:rows){auto expected=c2(b)-c2(b-t.a);require(t.N>=expected,"impossible total");t.b=t.N-expected;}
  calls=removals.size();done=ns();
 }else throw runtime_error("unknown route");
 auto digest=corepair_meta::array_digest(rows);auto stamp=ns();
 u64 A=0,B=0,N=0,Q=0;
 for(auto t:rows){A+=t.a;B+=t.b;N+=t.N;}
 if(check){
  Oracle oracle(h,k);vector<u64> na(h.n),nn(h.n);
  vector<vector<int>> singles(b);
  for(int i=0;i<b;++i){singles[i]=oracle.run(bank[i]);for(auto v:singles[i])++na[v];}
  for(int i=0;i<b;++i)for(int j=i+1;j<b;++j){
   auto& gone=oracle.run(bank[i],bank[j]);bool extra=false;
   for(auto v:gone){
    ++nn[v];if(!binary_search(singles[i].begin(),singles[i].end(),v)&&!binary_search(singles[j].begin(),singles[j].end(),v))extra=true;
   }
   Q+=extra;
  }
  for(int i=0;i<h.n;++i)require(na[i]==rows[i].a&&nn[i]==rows[i].N&&nn[i]==c2(b)-c2(b-na[i])+rows[i].b,"ledger mismatch");
 }
 cout<<setprecision(12)<<"{\"mode\":\""<<mode<<"\",\"threads\":"<<threads<<",\"iterations\":"<<calls<<",\"copies\":"<<copies<<",\"n\":"<<h.n<<",\"m\":"<<h.edge.size()<<",\"bank\":"<<b<<",\"A\":"<<A<<",\"B\":"<<B<<",\"N\":"<<N;
 if(check)cout<<",\"Q\":"<<Q<<",\"errors\":0";else cout<<",\"pre_s\":"<<(base-a)*1e-9<<",\"init_s\":"<<(init-base)*1e-9<<",\"apply_s\":"<<(apply-init)*1e-9<<",\"project_s\":"<<(done-apply)*1e-9<<",\"all_s\":"<<(stamp-a)*1e-9;
 cout<<",\"rss_kib\":"<<peak()<<",\"sha256\":\""<<digest<<"\",\"bank_sha256\":\""<<corepair_meta::array_digest(bank)<<"\"}\n";
}
int main(int argc,char** argv)try{
 require(argc==8,"mode path k dir trace count seed | route path k bank seed workers check");
 string mode=argv[1];int k=stoi(argv[3]);
 if(mode=="trace")make_trace(argv[2],k,argv[4],argv[5],stoi(argv[6]),stoi(argv[7]));
 else if(mode=="planC"||mode=="callback")points(argv[2],k,argv[4],argv[5],stoi(argv[6]),mode=="planC");
 else aggregate(mode,argv[2],k,stoi(argv[4]),stoi(argv[5]),stoi(argv[6]),stoi(argv[7]));
 return 0;
}catch(const exception& e){cerr<<e.what()<<'\n';return 2;}

